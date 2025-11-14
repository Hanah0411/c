# Local Testing Guide

This guide explains how to test the Banking ML application locally using Docker.

## Prerequisites

1. **Docker Desktop** installed and running
   - Windows: Download from https://www.docker.com/products/docker-desktop
   - Mac: Download from https://www.docker.com/products/docker-desktop
   - Linux: Install via package manager

2. **Trained Model Files**
   - Ensure `models/decision_tree_model.pkl` exists
   - Ensure `models/model_metrics.json` exists
   - Ensure `data/raw/bank.csv` exists

## Quick Start

### 1. Train the Model (if not already done)

```bash
python train_model.py --data data/raw/bank.csv
```

This will:
- Train the decision tree model
- Save the model to `models/decision_tree_model.pkl`
- Save metrics to `models/model_metrics.json`

### 2. Build Docker Image

```bash
docker build -t banking-ml-app .
```

### 3. Run with Docker Compose

```bash
docker-compose up --build
```

This will start:
- **API Service** on http://localhost:8000
- **Dashboard** on http://localhost:8050

### 4. Access the Services

- **API Documentation**: http://localhost:8000/docs
- **API Health Check**: http://localhost:8000/health
- **Dashboard**: http://localhost:8050

## Manual Docker Commands

### Run API Container

```bash
docker run -d \
  --name banking-ml-api \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  -e ENV=production \
  -e API_HOST=0.0.0.0 \
  -e API_PORT=8000 \
  banking-ml-app \
  python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000
```

### Run Dashboard Container

```bash
docker run -d \
  --name banking-ml-dashboard \
  -p 8050:8050 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  -e ENV=production \
  -e DASHBOARD_HOST=0.0.0.0 \
  -e DASHBOARD_PORT=8050 \
  -e API_URL=http://localhost:8000 \
  banking-ml-app \
  python app/dashboard/app.py
```

**Note for Windows PowerShell:**
Replace `$(pwd)` with `${PWD}` or use full paths like `C:\path\to\project\models:/app/models`

## Testing the API

### Health Check

```bash
curl http://localhost:8000/health
```

### Make a Prediction

```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "age": 45,
    "job": "admin.",
    "marital": "married",
    "education": "secondary",
    "default": "no",
    "housing": "yes",
    "loan": "no",
    "contact": "unknown",
    "month": "may",
    "duration": 1000,
    "campaign": 1,
    "pdays": -1,
    "previous": 0,
    "poutcome": "unknown"
  }'
```

### Get Model Metrics

```bash
curl http://localhost:8000/metrics
```

## Testing the Dashboard

1. Open browser and navigate to http://localhost:8050
2. The dashboard should display:
   - Model metrics (Accuracy, Precision, Recall, F1-Score)
   - Data distribution charts
   - Confusion matrix
   - ROC curve
   - Feature importance
   - Age and job distributions
   - Prediction distributions

## Viewing Logs

### Docker Compose Logs

```bash
# View all logs
docker-compose logs

# View API logs only
docker-compose logs api

# View Dashboard logs only
docker-compose logs dashboard

# Follow logs in real-time
docker-compose logs -f
```

### Individual Container Logs

```bash
# API logs
docker logs banking-ml-api

# Dashboard logs
docker logs banking-ml-dashboard

# Follow logs
docker logs -f banking-ml-api
```

## Stopping Services

### Stop Docker Compose

```bash
docker-compose down
```

### Stop Individual Containers

```bash
docker stop banking-ml-api banking-ml-dashboard
docker rm banking-ml-api banking-ml-dashboard
```

## Troubleshooting

### Port Already in Use

If ports 8000 or 8050 are already in use:

1. Find the process using the port:
   ```bash
   # Windows
   netstat -ano | findstr :8000
   
   # Linux/Mac
   lsof -i :8000
   ```

2. Kill the process or change ports in `docker-compose.yml`

### Model File Not Found

Ensure the model file exists:
```bash
ls -la models/decision_tree_model.pkl
```

If missing, train the model:
```bash
python train_model.py --data data/raw/bank.csv
```

### Container Won't Start

1. Check Docker is running:
   ```bash
   docker ps
   ```

2. Check container logs:
   ```bash
   docker logs <container-name>
   ```

3. Verify volumes are mounted correctly

### Dashboard Can't Connect to API

1. Ensure API container is running:
   ```bash
   docker ps | grep api
   ```

2. Check API health:
   ```bash
   curl http://localhost:8000/health
   ```

3. Verify `API_URL` environment variable in dashboard container

## Development Mode

For development with hot-reload:

1. Install dependencies locally:
   ```bash
   pip install -r requirements.txt
   ```

2. Run API directly:
   ```bash
   python -m uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

3. Run Dashboard directly:
   ```bash
   python app/dashboard/app.py
   ```

## Performance Testing

### Load Testing with Apache Bench

```bash
# Install Apache Bench
# Windows: Download from Apache website
# Linux: sudo apt-get install apache2-utils
# Mac: brew install httpd

# Test API
ab -n 1000 -c 10 http://localhost:8000/health
```

### Monitor Resource Usage

```bash
# View container stats
docker stats

# View specific container
docker stats banking-ml-api
```

## Next Steps

After successful local testing:

1. Review the [AWS Deployment Manual](AWS_DEPLOYMENT_MANUAL.md)
2. Set up AWS account and configure credentials
3. Deploy to AWS ECS following the deployment guide

---

**Note:** This application is configured for local testing. For production deployment, refer to the AWS Deployment Manual.

