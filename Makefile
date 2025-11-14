.PHONY: help install train run-api run-dashboard docker-build docker-up docker-down docker-logs clean test

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install Python dependencies
	pip install -r requirements.txt

train: ## Train the model (requires data/raw/bank.csv)
	python train_model.py --data data/raw/bank.csv

run-api: ## Run the API server
	python main.py

run-dashboard: ## Run the dashboard
	python app/dashboard/app.py

docker-build: ## Build Docker image
	docker-compose build

docker-up: ## Start services with Docker Compose
	docker-compose up -d

docker-down: ## Stop Docker Compose services
	docker-compose down

docker-logs: ## View Docker Compose logs
	docker-compose logs -f

clean: ## Clean generated files
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage

test: ## Run tests
	pytest tests/ -v

aws-setup: ## Set up AWS resources
	chmod +x scripts/setup_aws_resources.sh
	./scripts/setup_aws_resources.sh

aws-build-push: ## Build and push to ECR
	chmod +x scripts/build_and_push.sh
	./scripts/build_and_push.sh

aws-deploy: ## Deploy to ECS
	chmod +x scripts/deploy_ecs.sh
	./scripts/deploy_ecs.sh

