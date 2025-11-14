#!/bin/bash
# Script to set up all required AWS resources for Banking ML deployment

set -e

# Configuration
AWS_REGION=${AWS_REGION:-us-east-1}
CLUSTER_NAME=${CLUSTER_NAME:-banking-ml-cluster}
LOG_GROUP_NAME=${LOG_GROUP_NAME:-/ecs/banking-ml}
SECURITY_GROUP_NAME=${SECURITY_GROUP_NAME:-banking-ml-sg}
ECR_REPOSITORY_NAME=${ECR_REPOSITORY_NAME:-banking-ml-api}

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}=== AWS Resources Setup Script ===${NC}"

# Get AWS account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${GREEN}AWS Account ID: ${AWS_ACCOUNT_ID}${NC}"
echo -e "${GREEN}AWS Region: ${AWS_REGION}${NC}"

# 1. Create ECR Repository
echo -e "${YELLOW}Creating ECR repository...${NC}"
if aws ecr describe-repositories --repository-names ${ECR_REPOSITORY_NAME} --region ${AWS_REGION} &> /dev/null; then
    echo -e "${GREEN}ECR repository already exists.${NC}"
else
    aws ecr create-repository \
        --repository-name ${ECR_REPOSITORY_NAME} \
        --region ${AWS_REGION} \
        --image-scanning-configuration scanOnPush=true
    echo -e "${GREEN}ECR repository created.${NC}"
fi

# 2. Create ECS Cluster
echo -e "${YELLOW}Creating ECS cluster...${NC}"
if aws ecs describe-clusters --clusters ${CLUSTER_NAME} --region ${AWS_REGION} --query 'clusters[0].status' --output text 2>/dev/null | grep -q ACTIVE; then
    echo -e "${GREEN}ECS cluster already exists.${NC}"
else
    aws ecs create-cluster \
        --cluster-name ${CLUSTER_NAME} \
        --region ${AWS_REGION} \
        --capacity-providers FARGATE \
        --default-capacity-provider-strategy capacityProvider=FARGATE,weight=1
    echo -e "${GREEN}ECS cluster created.${NC}"
fi

# 3. Create CloudWatch Log Group
echo -e "${YELLOW}Creating CloudWatch log group...${NC}"
if aws logs describe-log-groups --log-group-name-prefix ${LOG_GROUP_NAME} --region ${AWS_REGION} --query "logGroups[?logGroupName=='${LOG_GROUP_NAME}']" --output text | grep -q ${LOG_GROUP_NAME}; then
    echo -e "${GREEN}Log group already exists.${NC}"
else
    aws logs create-log-group \
        --log-group-name ${LOG_GROUP_NAME} \
        --region ${AWS_REGION}
    echo -e "${GREEN}CloudWatch log group created.${NC}"
fi

# 4. Create Security Group
echo -e "${YELLOW}Creating security group...${NC}"
VPC_ID=$(aws ec2 describe-vpcs --filters "Name=isDefault,Values=true" --query 'Vpcs[0].VpcId' --output text --region ${AWS_REGION})

if [ -z "$VPC_ID" ]; then
    echo -e "${RED}No default VPC found. Please specify VPC_ID manually.${NC}"
    exit 1
fi

SG_ID=$(aws ec2 describe-security-groups \
    --filters "Name=group-name,Values=${SECURITY_GROUP_NAME}" "Name=vpc-id,Values=${VPC_ID}" \
    --query 'SecurityGroups[0].GroupId' \
    --output text \
    --region ${AWS_REGION} 2>/dev/null || echo "")

if [ -z "$SG_ID" ] || [ "$SG_ID" == "None" ]; then
    SG_ID=$(aws ec2 create-security-group \
        --group-name ${SECURITY_GROUP_NAME} \
        --description "Security group for Banking ML API" \
        --vpc-id ${VPC_ID} \
        --region ${AWS_REGION} \
        --query 'GroupId' \
        --output text)
    
    # Add ingress rules
    aws ec2 authorize-security-group-ingress \
        --group-id ${SG_ID} \
        --protocol tcp \
        --port 8000 \
        --cidr 0.0.0.0/0 \
        --region ${AWS_REGION} 2>/dev/null || true
    
    aws ec2 authorize-security-group-ingress \
        --group-id ${SG_ID} \
        --protocol tcp \
        --port 8050 \
        --cidr 0.0.0.0/0 \
        --region ${AWS_REGION} 2>/dev/null || true
    
    echo -e "${GREEN}Security group created: ${SG_ID}${NC}"
else
    echo -e "${GREEN}Security group already exists: ${SG_ID}${NC}"
fi

# 5. Get Subnets
echo -e "${YELLOW}Getting subnet information...${NC}"
SUBNETS=$(aws ec2 describe-subnets \
    --filters "Name=vpc-id,Values=${VPC_ID}" \
    --query 'Subnets[*].SubnetId' \
    --output text \
    --region ${AWS_REGION})

SUBNET_ARRAY=($SUBNETS)
SUBNET_1=${SUBNET_ARRAY[0]}
SUBNET_2=${SUBNET_ARRAY[1]:-$SUBNET_1}

echo -e "${GREEN}Using subnets: ${SUBNET_1}, ${SUBNET_2}${NC}"

# Summary
echo -e "\n${GREEN}=== Setup Complete ===${NC}"
echo -e "${GREEN}ECR Repository: ${ECR_REPOSITORY_NAME}${NC}"
echo -e "${GREEN}ECS Cluster: ${CLUSTER_NAME}${NC}"
echo -e "${GREEN}Log Group: ${LOG_GROUP_NAME}${NC}"
echo -e "${GREEN}Security Group: ${SG_ID}${NC}"
echo -e "${GREEN}VPC: ${VPC_ID}${NC}"
echo -e "${GREEN}Subnets: ${SUBNET_1}, ${SUBNET_2}${NC}"

# Save to file for use in other scripts
cat > aws-resources.env <<EOF
export AWS_REGION=${AWS_REGION}
export AWS_ACCOUNT_ID=${AWS_ACCOUNT_ID}
export ECR_REPOSITORY_NAME=${ECR_REPOSITORY_NAME}
export CLUSTER_NAME=${CLUSTER_NAME}
export LOG_GROUP_NAME=${LOG_GROUP_NAME}
export SECURITY_GROUP_ID=${SG_ID}
export VPC_ID=${VPC_ID}
export SUBNET_1=${SUBNET_1}
export SUBNET_2=${SUBNET_2}
EOF

echo -e "\n${GREEN}Configuration saved to aws-resources.env${NC}"
echo -e "${YELLOW}Source it with: source aws-resources.env${NC}"

