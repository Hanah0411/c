# AWS Deployment Manual for Banking ML Application

This manual provides step-by-step instructions for deploying the Banking ML application to Amazon Web Services (AWS).

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Architecture Overview](#architecture-overview)
3. [Pre-Deployment Setup](#pre-deployment-setup)
4. [ECR (Elastic Container Registry) Setup](#ecr-elastic-container-registry-setup)
5. [ECS (Elastic Container Service) Deployment](#ecs-elastic-container-service-deployment)
6. [Application Load Balancer Configuration](#application-load-balancer-configuration)
7. [Environment Variables and Secrets](#environment-variables-and-secrets)
8. [Monitoring and Logging](#monitoring-and-logging)
9. [Scaling Configuration](#scaling-configuration)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

Before deploying to AWS, ensure you have:

1. **AWS Account** with appropriate permissions
2. **AWS CLI** installed and configured
   ```bash
   aws --version
   aws configure
   ```
3. **Docker** installed locally
4. **Trained Model Files**:
   - `models/decision_tree_model.pkl`
   - `models/model_metrics.json`
5. **Data Files**:
   - `data/raw/bank.csv`

---

## Architecture Overview

The application will be deployed using:

- **Amazon ECS (Fargate)**: Container orchestration
- **Amazon ECR**: Docker image registry
- **Application Load Balancer**: Traffic distribution
- **CloudWatch**: Logging and monitoring
- **IAM Roles**: Security and permissions

```
Internet → ALB → ECS Service (API) → Model Files (EFS/S3)
                → ECS Service (Dashboard) → API Service
```

---

## Pre-Deployment Setup

### 1. Install AWS CLI and Docker

**Windows:**
```powershell
# Install AWS CLI
# Download from: https://aws.amazon.com/cli/

# Install Docker Desktop
# Download from: https://www.docker.com/products/docker-desktop
```

**Linux/Mac:**
```bash
# Install AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# Install Docker
sudo apt-get update
sudo apt-get install docker.io
```

### 2. Configure AWS Credentials

```bash
aws configure
# Enter:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region (e.g., us-east-1)
# - Default output format (json)
```

### 3. Verify AWS Access

```bash
aws sts get-caller-identity
```

---

## ECR (Elastic Container Registry) Setup

### 1. Create ECR Repository

```bash
# Create repository for the application
aws ecr create-repository \
    --repository-name banking-ml-app \
    --region us-east-1

# Note the repository URI (e.g., 123456789012.dkr.ecr.us-east-1.amazonaws.com/banking-ml-app)
```

### 2. Authenticate Docker to ECR

```bash
# Get login token
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

### 3. Build and Push Docker Image

```bash
# Navigate to project directory
cd /path/to/banking-ml-project

# Build the Docker image
docker build -t banking-ml-app .

# Tag the image
docker tag banking-ml-app:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/banking-ml-app:latest

# Push to ECR
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/banking-ml-app:latest
```

**Note:** Replace `<ACCOUNT_ID>` with your AWS account ID.

---

## ECS (Elastic Container Service) Deployment

### 1. Create ECS Cluster

```bash
aws ecs create-cluster \
    --cluster-name banking-ml-cluster \
    --capacity-providers FARGATE FARGATE_SPOT \
    --default-capacity-provider-strategy capacityProvider=FARGATE,weight=1
```

### 2. Create Task Definition

Create a file `task-definition.json`:

```json
{
  "family": "banking-ml-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [
    {
      "name": "api",
      "image": "<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/banking-ml-app:latest",
      "essential": true,
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "ENV",
          "value": "production"
        },
        {
          "name": "API_HOST",
          "value": "0.0.0.0"
        },
        {
          "name": "API_PORT",
          "value": "8000"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/banking-ml-api",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "command": ["python", "-m", "uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
    },
    {
      "name": "dashboard",
      "image": "<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/banking-ml-app:latest",
      "essential": true,
      "portMappings": [
        {
          "containerPort": 8050,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "ENV",
          "value": "production"
        },
        {
          "name": "DASHBOARD_HOST",
          "value": "0.0.0.0"
        },
        {
          "name": "DASHBOARD_PORT",
          "value": "8050"
        },
        {
          "name": "API_URL",
          "value": "http://localhost:8000"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/banking-ml-dashboard",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "command": ["python", "app/dashboard/app.py"],
      "dependsOn": [
        {
          "containerName": "api",
          "condition": "START"
        }
      ]
    }
  ]
}
```

Register the task definition:

```bash
aws ecs register-task-definition \
    --cli-input-json file://task-definition.json
```

### 3. Create CloudWatch Log Groups

```bash
# Create log group for API
aws logs create-log-group --log-group-name /ecs/banking-ml-api

# Create log group for Dashboard
aws logs create-log-group --log-group-name /ecs/banking-ml-dashboard
```

### 4. Create VPC and Networking (if not exists)

```bash
# Create VPC
aws ec2 create-vpc --cidr-block 10.0.0.0/16

# Create subnets (at least 2 in different AZs)
aws ec2 create-subnet --vpc-id <VPC_ID> --cidr-block 10.0.1.0/24 --availability-zone us-east-1a
aws ec2 create-subnet --vpc-id <VPC_ID> --cidr-block 10.0.2.0/24 --availability-zone us-east-1b

# Create Internet Gateway
aws ec2 create-internet-gateway
aws ec2 attach-internet-gateway --internet-gateway-id <IGW_ID> --vpc-id <VPC_ID>

# Create route table
aws ec2 create-route-table --vpc-id <VPC_ID>
aws ec2 create-route --route-table-id <RT_ID> --destination-cidr-block 0.0.0.0/0 --gateway-id <IGW_ID>
```

### 5. Create Security Group

```bash
# Create security group
aws ec2 create-security-group \
    --group-name banking-ml-sg \
    --description "Security group for Banking ML app" \
    --vpc-id <VPC_ID>

# Allow HTTP traffic
aws ec2 authorize-security-group-ingress \
    --group-id <SG_ID> \
    --protocol tcp \
    --port 80 \
    --cidr 0.0.0.0/0

# Allow HTTPS traffic
aws ec2 authorize-security-group-ingress \
    --group-id <SG_ID> \
    --protocol tcp \
    --port 443 \
    --cidr 0.0.0.0/0
```

### 6. Create ECS Service

```bash
aws ecs create-service \
    --cluster banking-ml-cluster \
    --service-name banking-ml-service \
    --task-definition banking-ml-task \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[<SUBNET_ID_1>,<SUBNET_ID_2>],securityGroups=[<SG_ID>],assignPublicIp=ENABLED}"
```

---

## Application Load Balancer Configuration

### 1. Create Target Groups

```bash
# Create target group for API
aws elbv2 create-target-group \
    --name banking-ml-api-tg \
    --protocol HTTP \
    --port 8000 \
    --vpc-id <VPC_ID> \
    --target-type ip \
    --health-check-path /health

# Create target group for Dashboard
aws elbv2 create-target-group \
    --name banking-ml-dashboard-tg \
    --protocol HTTP \
    --port 8050 \
    --vpc-id <VPC_ID> \
    --target-type ip \
    --health-check-path /
```

### 2. Create Load Balancer

```bash
aws elbv2 create-load-balancer \
    --name banking-ml-alb \
    --subnets <SUBNET_ID_1> <SUBNET_ID_2> \
    --security-groups <SG_ID>
```

### 3. Create Listeners

```bash
# Get Load Balancer ARN
ALB_ARN=$(aws elbv2 describe-load-balancers --names banking-ml-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)

# Get Target Group ARNs
API_TG_ARN=$(aws elbv2 describe-target-groups --names banking-ml-api-tg --query 'TargetGroups[0].TargetGroupArn' --output text)
DASHBOARD_TG_ARN=$(aws elbv2 describe-target-groups --names banking-ml-dashboard-tg --query 'TargetGroups[0].TargetGroupArn' --output text)

# Create listener for API (path-based routing)
aws elbv2 create-listener \
    --load-balancer-arn $ALB_ARN \
    --protocol HTTP \
    --port 80 \
    --default-actions Type=forward,TargetGroupArn=$API_TG_ARN

# Create rule for dashboard
aws elbv2 create-rule \
    --listener-arn <LISTENER_ARN> \
    --priority 1 \
    --conditions Field=path-pattern,Values=/dashboard/* \
    --actions Type=forward,TargetGroupArn=$DASHBOARD_TG_ARN
```

### 4. Update ECS Service to Register with Target Groups

Update the service to include target group ARNs:

```bash
aws ecs update-service \
    --cluster banking-ml-cluster \
    --service banking-ml-service \
    --load-balancers targetGroupArn=$API_TG_ARN,containerName=api,containerPort=8000 \
    --load-balancers targetGroupArn=$DASHBOARD_TG_ARN,containerName=dashboard,containerPort=8050
```

---

## Environment Variables and Secrets

### 1. Store Secrets in AWS Secrets Manager (Optional)

```bash
# Store sensitive data
aws secretsmanager create-secret \
    --name banking-ml-secrets \
    --secret-string '{"API_KEY":"your-api-key","DB_PASSWORD":"your-password"}'
```

### 2. Update Task Definition with Secrets

Add to `task-definition.json`:

```json
"secrets": [
  {
    "name": "API_KEY",
    "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:banking-ml-secrets:API_KEY::"
  }
]
```

---

## Monitoring and Logging

### 1. CloudWatch Dashboards

Create a dashboard to monitor:

- ECS service metrics (CPU, memory)
- Application logs
- ALB metrics (request count, latency)
- Error rates

```bash
aws cloudwatch put-dashboard \
    --dashboard-name BankingML-Dashboard \
    --dashboard-body file://cloudwatch-dashboard.json
```

### 2. Set Up Alarms

```bash
# CPU utilization alarm
aws cloudwatch put-metric-alarm \
    --alarm-name banking-ml-high-cpu \
    --alarm-description "Alert when CPU exceeds 80%" \
    --metric-name CPUUtilization \
    --namespace AWS/ECS \
    --statistic Average \
    --period 300 \
    --threshold 80 \
    --comparison-operator GreaterThanThreshold \
    --evaluation-periods 2
```

---

## Scaling Configuration

### 1. Auto Scaling

```bash
# Register scalable target
aws application-autoscaling register-scalable-target \
    --service-namespace ecs \
    --resource-id service/banking-ml-cluster/banking-ml-service \
    --scalable-dimension ecs:service:DesiredCount \
    --min-capacity 2 \
    --max-capacity 10

# Create scaling policy
aws application-autoscaling put-scaling-policy \
    --service-namespace ecs \
    --resource-id service/banking-ml-cluster/banking-ml-service \
    --scalable-dimension ecs:service:DesiredCount \
    --policy-name banking-ml-scaling-policy \
    --policy-type TargetTrackingScaling \
    --target-tracking-scaling-policy-configuration '{
        "TargetValue": 70.0,
        "PredefinedMetricSpecification": {
            "PredefinedMetricType": "ECSServiceAverageCPUUtilization"
        }
    }'
```

---

## Data Storage Options

### Option 1: Amazon S3 (Recommended for Model Files)

```bash
# Create S3 bucket
aws s3 mb s3://banking-ml-models-<UNIQUE_ID>

# Upload model files
aws s3 cp models/decision_tree_model.pkl s3://banking-ml-models-<UNIQUE_ID>/
aws s3 cp models/model_metrics.json s3://banking-ml-models-<UNIQUE_ID>/
aws s3 cp data/raw/bank.csv s3://banking-ml-models-<UNIQUE_ID>/

# Update application to download from S3 on startup
```

### Option 2: Amazon EFS (For shared file system)

```bash
# Create EFS file system
aws efs create-file-system \
    --creation-token banking-ml-efs \
    --performance-mode generalPurpose

# Create mount targets in each subnet
aws efs create-mount-target \
    --file-system-id <EFS_ID> \
    --subnet-id <SUBNET_ID_1> \
    --security-groups <SG_ID>
```

Update task definition to mount EFS:

```json
"mountPoints": [
  {
    "sourceVolume": "efs-storage",
    "containerPath": "/app/models",
    "readOnly": false
  }
],
"volumes": [
  {
    "name": "efs-storage",
    "efsVolumeConfiguration": {
      "fileSystemId": "<EFS_ID>",
      "rootDirectory": "/"
    }
  }
]
```

---

## Troubleshooting

### Common Issues

1. **Containers not starting**
   - Check CloudWatch logs: `aws logs tail /ecs/banking-ml-api --follow`
   - Verify task definition and image URI
   - Check security group rules

2. **Cannot connect to service**
   - Verify ALB target group health checks
   - Check security group allows traffic from ALB
   - Verify service is running: `aws ecs describe-services --cluster banking-ml-cluster --services banking-ml-service`

3. **Model file not found**
   - Ensure model files are in the Docker image or accessible via S3/EFS
   - Check file permissions and paths

4. **High memory usage**
   - Increase task memory in task definition
   - Optimize model loading

### Useful Commands

```bash
# View service status
aws ecs describe-services --cluster banking-ml-cluster --services banking-ml-service

# View task logs
aws logs tail /ecs/banking-ml-api --follow

# Update service
aws ecs update-service --cluster banking-ml-cluster --service banking-ml-service --force-new-deployment

# Scale service
aws ecs update-service --cluster banking-ml-cluster --service banking-ml-service --desired-count 3
```

---

## Cost Optimization

1. **Use Fargate Spot** for non-production workloads
2. **Right-size containers** (adjust CPU/memory based on usage)
3. **Enable auto-scaling** to scale down during low traffic
4. **Use S3 for model storage** instead of EFS for cost savings
5. **Set up CloudWatch log retention** to avoid excessive log storage costs

---

## Security Best Practices

1. **Use IAM roles** instead of access keys
2. **Enable VPC Flow Logs** for network monitoring
3. **Use HTTPS** with SSL certificates from ACM
4. **Implement WAF** (Web Application Firewall) for additional protection
5. **Regularly update** Docker images with security patches
6. **Use Secrets Manager** for sensitive data
7. **Enable CloudTrail** for API auditing

---

## Next Steps

1. Set up CI/CD pipeline using AWS CodePipeline
2. Configure custom domain with Route 53
3. Set up SSL/TLS certificates with ACM
4. Implement backup and disaster recovery
5. Set up monitoring and alerting
6. Configure cost budgets and alerts

---

## Support and Resources

- **AWS ECS Documentation**: https://docs.aws.amazon.com/ecs/
- **AWS ECR Documentation**: https://docs.aws.amazon.com/ecr/
- **AWS CloudWatch Documentation**: https://docs.aws.amazon.com/cloudwatch/
- **AWS Support**: https://aws.amazon.com/support/

---

## Notes

- Replace all placeholder values (`<ACCOUNT_ID>`, `<VPC_ID>`, etc.) with actual values
- Adjust region (`us-east-1`) to your preferred region
- Test deployment in a staging environment before production
- Keep AWS credentials secure and never commit them to version control

---

**Last Updated:** November 2024

