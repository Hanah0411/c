# Banking ML Campaign Prediction Project

Proyecto de Machine Learning para predicción de campañas bancarias utilizando Árboles de Decisión.

## 📋 Descripción

Este proyecto implementa un modelo de Árbol de Decisión para predecir qué clientes responderán positivamente a campañas de marketing bancario. El modelo está desplegado como una API REST con FastAPI y cuenta con un dashboard de monitoreo en tiempo real.

## 🎯 Características

- **Modelo de ML**: Árbol de Decisión con validación cruzada y pruebas de hipótesis
- **API REST**: FastAPI con endpoints para predicciones individuales y por lotes
- **Dashboard**: Dashboard interactivo con Dash/Plotly para monitoreo de métricas
- **Docker**: Containerización completa con Docker Compose
- **AWS Ready**: Scripts y configuraciones para deployment en AWS (ECR, ECS)

## 🏗️ Arquitectura

```
banking-ml/
├── app/
│   ├── api/              # FastAPI application
│   ├── dashboard/        # Dash dashboard
│   ├── models/           # ML model implementation
│   └── config.py         # Configuration settings
├── data/
│   └── raw/              # Raw dataset (place CSV here)
├── models/               # Trained models
├── logs/                 # Application logs
├── scripts/              # Deployment scripts
├── aws-config/           # AWS configuration files
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 🚀 Inicio Rápido

### Prerrequisitos

- Python 3.9+
- Docker y Docker Compose
- AWS CLI (para deployment en AWS)

### Instalación Local

1. **Clonar el repositorio** (o usar este proyecto)

2. **Instalar dependencias**:
```bash
pip install -r requirements.txt
```

3. **Descargar el dataset**:
   - Descarga el dataset de Banking Marketing desde Kaggle
   - Coloca el archivo CSV en `data/raw/bank.csv`

4. **Entrenar el modelo**:
```bash
python train_model.py --data data/raw/bank.csv
```

5. **Ejecutar la API**:
```bash
python main.py
# O directamente:
uvicorn app.api.main:app --host 0.0.0.0 --port 8000
```

6. **Ejecutar el Dashboard** (en otra terminal):
```bash
python app/dashboard/app.py
```

### Uso con Docker

1. **Construir y ejecutar con Docker Compose**:
```bash
docker-compose up --build
```

Esto iniciará:
- API en `http://localhost:8000`
- Dashboard en `http://localhost:8050`

2. **Entrenar el modelo dentro del contenedor**:
```bash
docker-compose exec api python train_model.py --data data/raw/bank.csv
```

## 📡 API Endpoints

### Health Check
```bash
GET http://localhost:8000/health
```

### Predicción Individual
```bash
POST http://localhost:8000/predict
Content-Type: application/json

{
  "age": 30,
  "job": "admin",
  "marital": "married",
  "education": "university.degree",
  "default": "no",
  "housing": "yes",
  "loan": "no",
  "contact": "cellular",
  "month": "may",
  "day_of_week": "mon",
  "duration": 300,
  "campaign": 1,
  "pdays": 999,
  "previous": 0,
  "poutcome": "unknown"
}
```

### Predicción por Lotes
```bash
POST http://localhost:8000/predict/batch
Content-Type: application/json

{
  "data": [
    { /* cliente 1 */ },
    { /* cliente 2 */ }
  ]
}
```

### Métricas del Modelo
```bash
GET http://localhost:8000/metrics
```

## 🐳 Deployment en AWS

### Paso 1: Configurar AWS CLI

```bash
aws configure
```

### Paso 2: Construir y Subir Imagen a ECR

```bash
# Hacer el script ejecutable
chmod +x scripts/build_and_push.sh

# Ejecutar (configura variables de entorno si es necesario)
export AWS_REGION=us-east-1
export ECR_REPOSITORY_NAME=banking-ml-api
./scripts/build_and_push.sh
```

### Paso 3: Configurar Recursos AWS

1. **Crear VPC y Subnets** (o usar existentes)
2. **Crear Security Group** con reglas para puertos 8000 y 8050
3. **Crear ECS Cluster**:
```bash
aws ecs create-cluster --cluster-name banking-ml-cluster --region us-east-1
```
4. **Crear CloudWatch Log Group**:
```bash
aws logs create-log-group --log-group-name /ecs/banking-ml --region us-east-1
```

### Paso 4: Actualizar Configuración

Edita `aws-config/task-definition.json` y `aws-config/ecs-service.json` con tus valores:
- Subnet IDs
- Security Group ID
- Target Group ARN (si usas ALB)

### Paso 5: Desplegar en ECS

```bash
chmod +x scripts/deploy_ecs.sh
./scripts/deploy_ecs.sh
```

### Alternativa: Usar AWS Console

1. Ve a ECR y copia la URI de la imagen
2. Crea una nueva Task Definition en ECS usando `aws-config/task-definition.json`
3. Crea un Service en ECS usando la Task Definition

## 📊 Dashboard

Accede al dashboard en `http://localhost:8050` (o la URL de tu deployment en AWS).

El dashboard muestra:
- Métricas en tiempo real (Accuracy, Precision, Recall, F1-Score)
- Gráficos históricos de métricas
- Matriz de confusión
- Curvas ROC y Precision-Recall
- Importancia de características
- Distribución de predicciones

## 🧪 Entrenamiento del Modelo

### Parámetros por Defecto

```bash
python train_model.py --data data/raw/bank.csv
```

### Parámetros Personalizados

```bash
python train_model.py \
  --data data/raw/bank.csv \
  --max-depth 15 \
  --min-samples-split 30 \
  --min-samples-leaf 15 \
  --output models/my_model.pkl
```

### Métricas de Evaluación

El modelo calcula:
- **Accuracy**: Precisión general
- **Precision**: Precisión de predicciones positivas
- **Recall**: Sensibilidad
- **F1-Score**: Media armónica de precision y recall
- **AUC-ROC**: Área bajo la curva ROC
- **Validación Cruzada**: 10-fold CV
- **Prueba de Hipótesis**: Test binomial para accuracy

## 📈 Análisis Estadístico

### Hipótesis

- **H₀**: El modelo no tiene capacidad predictiva mejor que el azar (Accuracy ≤ 0.5)
- **H₁**: El modelo tiene capacidad predictiva significativamente mejor (Accuracy > 0.5)

### Criterios de Aceptación

- p-value < 0.05
- Accuracy > 0.5
- AUC-ROC > 0.7
- Intervalos de confianza no incluyen valores aleatorios

## 🔧 Configuración

Las configuraciones se pueden ajustar en `app/config.py` o mediante variables de entorno:

- `API_HOST`: Host de la API (default: 0.0.0.0)
- `API_PORT`: Puerto de la API (default: 8000)
- `DASHBOARD_HOST`: Host del dashboard (default: 0.0.0.0)
- `DASHBOARD_PORT`: Puerto del dashboard (default: 8050)
- `ENV`: Entorno (development/production)

## 📝 Estructura del Dataset

El dataset debe contener las siguientes columnas:
- `age`, `job`, `marital`, `education`, `default`, `housing`, `loan`
- `contact`, `month`, `day_of_week`, `duration`, `campaign`
- `pdays`, `previous`, `poutcome`
- `emp_var_rate`, `cons_price_idx`, `cons_conf_idx`, `euribor3m`, `nr_employed`
- `y` (target: yes/no)

## 🐛 Troubleshooting

### Error: Model not loaded
- Asegúrate de haber entrenado el modelo primero
- Verifica que el archivo del modelo existe en `models/`

### Error: Data file not found
- Verifica que el CSV está en `data/raw/bank.csv`
- Revisa el encoding del archivo (el script intenta varios)

### Error en Docker: Port already in use
- Cambia los puertos en `docker-compose.yml`
- O detén otros servicios usando esos puertos

### Error en AWS: ECR login failed
- Verifica tus credenciales de AWS
- Asegúrate de tener permisos para ECR

## 📚 Referencias

- [Banking Marketing Dataset - Kaggle](https://www.kaggle.com/datasets/janiobachmann/bank-marketing-dataset)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Dash Documentation](https://dash.plotly.com/)
- [AWS ECS Documentation](https://docs.aws.amazon.com/ecs/)

## 📄 Licencia

Este proyecto es para fines educativos y de investigación.

## 👥 Autores

Proyecto desarrollado para implementación de modelos de Machine Learning en producción.

---

**Nota**: Asegúrate de descargar el dataset de Banking Marketing desde Kaggle y colocarlo en `data/raw/bank.csv` antes de entrenar el modelo.

