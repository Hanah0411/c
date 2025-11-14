#!/bin/bash
# Script to deploy application to AWS ECS

set -e

# Configuration
AWS_REGION=${AWS_REGION:-us-east-1}
CLUSTER_NAME=${CLUSTER_NAME:-banking-ml-cluster}
SERVICE_NAME=${SERVICE_NAME:-banking-ml-service}
TASK_DEFINITION_NAME=${TASK_DEFINITION_NAME:-banking-ml-task}
ECR_REPOSITORY_NAME=${ECR_REPOSITORY_NAME:-banking-ml-api}
IMAGE_TAG=${IMAGE_TAG:-latest}
AWS_ACCOUNT_ID=${AWS_ACCOUNT_ID:-""}

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}=== Banking ML ECS Deployment Script ===${NC}"

# Get AWS account ID if not provided
if [ -z "$AWS_ACCOUNT_ID" ]; then
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
fi

ECR_REPOSITORY_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPOSITORY_NAME}"

# Check if cluster exists
echo -e "${YELLOW}Checking ECS cluster...${NC}"
if ! aws ecs describe-clusters --clusters ${CLUSTER_NAME} --region ${AWS_REGION} --query 'clusters[0].status' --output text 2>/dev/null | grep -q ACTIVE; then
    echo -e "${YELLOW}Cluster does not exist. Please create it first using AWS Console or CLI.${NC}"
    echo -e "${YELLOW}Example: aws ecs create-cluster --cluster-name ${CLUSTER_NAME} --region ${AWS_REGION}${NC}"
    exit 1
fi

# Register task definition (if task-definition.json exists)
if [ -f "aws-config/task-definition.json" ]; then
    echo -e "${YELLOW}Registering task definition...${NC}"
    # Update image URI in task definition
    sed "s|IMAGE_URI|${ECR_REPOSITORY_URI}:${IMAGE_TAG}|g" aws-config/task-definition.json > /tmp/task-def.json
    aws ecs register-task-definition \
        --cli-input-json file:///tmp/task-def.json \
        --region ${AWS_REGION}
    echo -e "${GREEN}Task definition registered.${NC}"
fi

# Update service
echo -e "${YELLOW}Updating ECS service...${NC}"
aws ecs update-service \
    --cluster ${CLUSTER_NAME} \
    --service ${SERVICE_NAME} \
    --force-new-deployment \
    --region ${AWS_REGION} \
    --query 'service.serviceName' \
    --output text

echo -e "${GREEN}=== Deployment Initiated ===${NC}"
echo -e "${GREEN}Service is being updated. Check AWS Console for status.${NC}"

