# Guía de Deployment en AWS

Esta guía detalla los pasos completos para desplegar el proyecto Banking ML en AWS usando Docker, ECR y ECS.

## 📋 Tabla de Contenidos

1. [Prerrequisitos](#prerrequisitos)
2. [Preparación del Entorno](#preparación-del-entorno)
3. [Construcción y Push a ECR](#construcción-y-push-a-ecr)
4. [Configuración de ECS](#configuración-de-ecs)
5. [Configuración de Red y Seguridad](#configuración-de-red-y-seguridad)
6. [Deployment](#deployment)
7. [Verificación](#verificación)
8. [Monitoreo y Logs](#monitoreo-y-logs)
9. [Troubleshooting](#troubleshooting)

## Prerrequisitos

### 1. Herramientas Necesarias

- **AWS CLI** instalado y configurado
- **Docker** instalado y funcionando
- **Cuenta AWS** con permisos para:
  - ECR (Elastic Container Registry)
  - ECS (Elastic Container Service)
  - VPC, Security Groups
  - CloudWatch Logs
  - IAM (para roles)

### 2. Instalar AWS CLI

```bash
# Linux/Mac
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Windows
# Descargar desde: https://aws.amazon.com/cli/
```

### 3. Configurar AWS CLI

```bash
aws configure
# Ingresa:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region (ej: us-east-1)
# - Default output format (json)
```

### 4. Verificar Configuración

```bash
aws sts get-caller-identity
```

## Preparación del Entorno

### 1. Variables de Entorno

Crea un archivo `.env` o exporta variables:

```bash
export AWS_REGION=us-east-1
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export ECR_REPOSITORY_NAME=banking-ml-api
export IMAGE_TAG=latest
export CLUSTER_NAME=banking-ml-cluster
export SERVICE_NAME=banking-ml-service
```

### 2. Preparar el Proyecto

```bash
# Asegúrate de tener el modelo entrenado
python train_model.py --data data/raw/bank.csv

# Verifica que el modelo existe
ls -la models/decision_tree_model.pkl
```

## Construcción y Push a ECR

### Opción 1: Usar Script Automatizado

```bash
# Hacer ejecutable
chmod +x scripts/build_and_push.sh

# Ejecutar
./scripts/build_and_push.sh
```

### Opción 2: Manual

#### Paso 1: Crear Repositorio ECR

```bash
aws ecr create-repository \
    --repository-name banking-ml-api \
    --region us-east-1 \
    --image-scanning-configuration scanOnPush=true
```

#### Paso 2: Obtener URI del Repositorio

```bash
ECR_URI=$(aws ecr describe-repositories \
    --repository-names banking-ml-api \
    --region us-east-1 \
    --query 'repositories[0].repositoryUri' \
    --output text)

echo $ECR_URI
```

#### Paso 3: Login a ECR

```bash
aws ecr get-login-password --region us-east-1 | \
    docker login --username AWS --password-stdin $ECR_URI
```

#### Paso 4: Construir Imagen

```bash
docker build -t banking-ml-api:latest .
```

#### Paso 5: Tag de la Imagen

```bash
docker tag banking-ml-api:latest $ECR_URI:latest
```

#### Paso 6: Push a ECR

```bash
docker push $ECR_URI:latest
```

## Configuración de ECS

### 1. Crear ECS Cluster

```bash
aws ecs create-cluster \
    --cluster-name banking-ml-cluster \
    --region us-east-1 \
    --capacity-providers FARGATE \
    --default-capacity-provider-strategy capacityProvider=FARGATE,weight=1
```

### 2. Crear CloudWatch Log Group

```bash
aws logs create-log-group \
    --log-group-name /ecs/banking-ml \
    --region us-east-1
```

### 3. Crear IAM Role para ECS Task

Necesitas un rol IAM que permita a ECS:
- Escribir logs a CloudWatch
- Acceder a otros servicios AWS si es necesario

```bash
# Crear trust policy
cat > trust-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "ecs-tasks.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

# Crear rol
aws iam create-role \
    --role-name ecsTaskExecutionRole \
    --assume-role-policy-document file://trust-policy.json

# Adjuntar política de CloudWatch
aws iam attach-role-policy \
    --role-name ecsTaskExecutionRole \
    --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
```

### 4. Obtener ARN del Rol

```bash
TASK_ROLE_ARN=$(aws iam get-role \
    --role-name ecsTaskExecutionRole \
    --query 'Role.Arn' \
    --output text)

echo $TASK_ROLE_ARN
```

## Configuración de Red y Seguridad

### 1. Obtener Información de VPC

```bash
# Listar VPCs
aws ec2 describe-vpcs --query 'Vpcs[*].[VpcId,CidrBlock]' --output table

# Listar Subnets
aws ec2 describe-subnets \
    --query 'Subnets[*].[SubnetId,AvailabilityZone,CidrBlock]' \
    --output table
```

### 2. Crear Security Group

```bash
# Obtener VPC ID
VPC_ID=$(aws ec2 describe-vpcs \
    --filters "Name=isDefault,Values=true" \
    --query 'Vpcs[0].VpcId' \
    --output text)

# Crear Security Group
SG_ID=$(aws ec2 create-security-group \
    --group-name banking-ml-sg \
    --description "Security group for Banking ML API" \
    --vpc-id $VPC_ID \
    --query 'GroupId' \
    --output text)

# Agregar reglas (ajusta IPs según necesites)
# Permitir HTTP desde cualquier lugar (para ALB)
aws ec2 authorize-security-group-ingress \
    --group-id $SG_ID \
    --protocol tcp \
    --port 8000 \
    --cidr 0.0.0.0/0

aws ec2 authorize-security-group-ingress \
    --group-id $SG_ID \
    --protocol tcp \
    --port 8050 \
    --cidr 0.0.0.0/0
```

### 3. Actualizar Task Definition

Edita `aws-config/task-definition.json`:

1. Reemplaza `IMAGE_URI` con tu URI de ECR
2. Actualiza `awslogs-region` si es necesario
3. Agrega `executionRoleArn` y `taskRoleArn`:

```json
{
  "executionRoleArn": "arn:aws:iam::ACCOUNT_ID:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::ACCOUNT_ID:role/ecsTaskExecutionRole"
}
```

## Deployment

### Opción 1: Usar Script

```bash
chmod +x scripts/deploy_ecs.sh
./scripts/deploy_ecs.sh
```

### Opción 2: Manual

#### Paso 1: Registrar Task Definition

```bash
# Actualizar IMAGE_URI en el archivo
ECR_URI=$(aws ecr describe-repositories \
    --repository-names banking-ml-api \
    --region us-east-1 \
    --query 'repositories[0].repositoryUri' \
    --output text)

sed "s|IMAGE_URI|${ECR_URI}:latest|g" aws-config/task-definition.json > /tmp/task-def.json

# Registrar
aws ecs register-task-definition \
    --cli-input-json file:///tmp/task-def.json \
    --region us-east-1
```

#### Paso 2: Obtener Subnets y Security Group

```bash
# Obtener subnets (usa las de tu VPC)
SUBNET_1=$(aws ec2 describe-subnets \
    --filters "Name=vpc-id,Values=$VPC_ID" \
    --query 'Subnets[0].SubnetId' \
    --output text)

SUBNET_2=$(aws ec2 describe-subnets \
    --filters "Name=vpc-id,Values=$VPC_ID" \
    --query 'Subnets[1].SubnetId' \
    --output text)
```

#### Paso 3: Crear Service

```bash
aws ecs create-service \
    --cluster banking-ml-cluster \
    --service-name banking-ml-service \
    --task-definition banking-ml-task \
    --desired-count 1 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[$SUBNET_1,$SUBNET_2],securityGroups=[$SG_ID],assignPublicIp=ENABLED}" \
    --region us-east-1
```

## Verificación

### 1. Verificar Service

```bash
aws ecs describe-services \
    --cluster banking-ml-cluster \
    --services banking-ml-service \
    --region us-east-1 \
    --query 'services[0].[status,runningCount,desiredCount]' \
    --output table
```

### 2. Obtener IP Pública

```bash
# Obtener task ARN
TASK_ARN=$(aws ecs list-tasks \
    --cluster banking-ml-cluster \
    --service-name banking-ml-service \
    --region us-east-1 \
    --query 'taskArns[0]' \
    --output text)

# Obtener detalles del task
aws ecs describe-tasks \
    --cluster banking-ml-cluster \
    --tasks $TASK_ARN \
    --region us-east-1 \
    --query 'tasks[0].attachments[0].details[?name==`networkInterfaceId`].value' \
    --output text

# Obtener IP pública desde ENI
ENI_ID=$(aws ecs describe-tasks \
    --cluster banking-ml-cluster \
    --tasks $TASK_ARN \
    --region us-east-1 \
    --query 'tasks[0].attachments[0].details[?name==`networkInterfaceId`].value' \
    --output text)

PUBLIC_IP=$(aws ec2 describe-network-interfaces \
    --network-interface-ids $ENI_ID \
    --region us-east-1 \
    --query 'NetworkInterfaces[0].Association.PublicIp' \
    --output text)

echo "API URL: http://${PUBLIC_IP}:8000"
echo "Dashboard URL: http://${PUBLIC_IP}:8050"
```

### 3. Probar Endpoints

```bash
# Health check
curl http://${PUBLIC_IP}:8000/health

# Root
curl http://${PUBLIC_IP}:8000/
```

## Monitoreo y Logs

### 1. Ver Logs en CloudWatch

```bash
aws logs tail /ecs/banking-ml --follow --region us-east-1
```

### 2. Ver Métricas en CloudWatch

- Ve a CloudWatch Console
- Métricas → ECS → ClusterName, ServiceName

### 3. Actualizar Service

```bash
aws ecs update-service \
    --cluster banking-ml-cluster \
    --service banking-ml-service \
    --force-new-deployment \
    --region us-east-1
```

## Troubleshooting

### Service no inicia

```bash
# Ver eventos del service
aws ecs describe-services \
    --cluster banking-ml-cluster \
    --services banking-ml-service \
    --region us-east-1 \
    --query 'services[0].events[:5]' \
    --output table
```

### Task falla

```bash
# Ver detalles del task
aws ecs describe-tasks \
    --cluster banking-ml-cluster \
    --tasks $TASK_ARN \
    --region us-east-1 \
    --query 'tasks[0].stoppedReason'
```

### Ver logs de errores

```bash
aws logs filter-log-events \
    --log-group-name /ecs/banking-ml \
    --filter-pattern "ERROR" \
    --region us-east-1
```

### Problemas de conectividad

- Verifica Security Group permite tráfico en puertos 8000 y 8050
- Verifica que el task tiene IP pública (assignPublicIp=ENABLED)
- Verifica que las subnets tienen internet gateway

## Escalado

### Escalar Service

```bash
aws ecs update-service \
    --cluster banking-ml-cluster \
    --service banking-ml-service \
    --desired-count 3 \
    --region us-east-1
```

### Auto-scaling (Opcional)

Configura auto-scaling basado en CPU/memoria usando Application Auto Scaling.

---

**Nota**: Ajusta todas las configuraciones (regiones, IDs, etc.) según tu entorno AWS específico.

