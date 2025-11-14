# AWS Configuration Files

This directory contains configuration files for deploying the Banking ML application to AWS.

## Files

- `task-definition.json`: ECS task definition template
- `ecs-service.json`: ECS service configuration template

## Setup Instructions

### 1. Update Configuration Files

Before deploying, update the following in the configuration files:

**task-definition.json:**
- Replace `IMAGE_URI` with your actual ECR image URI (done automatically by deploy script)
- Update `awslogs-group` if you want a custom log group name
- Adjust `cpu` and `memory` based on your needs

**ecs-service.json:**
- Replace subnet IDs with your VPC subnets
- Replace security group ID with your security group
- Update target group ARN if using Application Load Balancer
- Replace `ACCOUNT_ID` with your AWS account ID

### 2. Create Required AWS Resources

Before deploying, ensure you have:

1. **VPC and Subnets**: Create or identify your VPC and subnets
2. **Security Group**: Create a security group allowing:
   - Port 8000 (API) from your IP or ALB
   - Port 8050 (Dashboard) from your IP or ALB
3. **Application Load Balancer** (optional but recommended):
   - Create target group for port 8000
   - Configure health checks to `/health`
4. **CloudWatch Log Group**: 
   ```bash
   aws logs create-log-group --log-group-name /ecs/banking-ml --region us-east-1
   ```
5. **ECS Cluster**:
   ```bash
   aws ecs create-cluster --cluster-name banking-ml-cluster --region us-east-1
   ```

### 3. Deploy

Use the deployment scripts in the `scripts/` directory:

```bash
# Build and push to ECR
./scripts/build_and_push.sh

# Deploy to ECS
./scripts/deploy_ecs.sh
```

