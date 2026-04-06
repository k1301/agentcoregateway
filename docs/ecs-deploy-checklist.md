# ECS Deploy Checklist

## What is ready

- `rest-adapter/`: FastAPI service
- `rest-adapter/Dockerfile`: container build file
- `ecs/task-definition.json`: starter ECS task definition
- `ecs/service-definition.json`: starter ECS service definition
- `openapi/customer-service.yaml`: Gateway registration spec
- ECR repository: `654251711600.dkr.ecr.ap-northeast-2.amazonaws.com/agentcore-customer-adapter`
- ECS cluster: `agentcore-datadog-poc`
- CloudWatch log group: `/ecs/agentcore-customer-adapter`
- ALB security group: `sg-05667bcec9cdb7eea`
- REST adapter task security group: `sg-01992c69f053b237a`

## Current blocker on this machine

This machine does not currently have `docker`, `podman`, `finch`, or `nerdctl`, so the container image cannot be built locally yet.

## Fastest next options

1. Install Docker Desktop locally and build from this machine.
2. Use AWS CloudShell to build and push the image.
3. Use another CI/CD or build host that already has Docker.

## If Docker is available

From the PoC root directory:

```bash
docker build -f rest-adapter/Dockerfile -t agentcore-customer-adapter .
```

Tag and push:

```bash
aws ecr create-repository --repository-name agentcore-customer-adapter
aws ecr get-login-password --region ap-northeast-2 | docker login --username AWS --password-stdin 654251711600.dkr.ecr.ap-northeast-2.amazonaws.com
docker tag agentcore-customer-adapter:latest 654251711600.dkr.ecr.ap-northeast-2.amazonaws.com/agentcore-customer-adapter:latest
docker push 654251711600.dkr.ecr.ap-northeast-2.amazonaws.com/agentcore-customer-adapter:latest
```

## ECS settings

- cluster: `agentcore-datadog-poc`
- launch type: Fargate
- desired count: 1
- container port: 8080
- public IP: enabled for the first PoC
- subnets:
  - `subnet-09bdce5168739b302`
  - `subnet-053c354e12369f280`
  - `subnet-0c2b72bdd24721d7d`
  - `subnet-069cf10a2c971eb05`
- execution role: `arn:aws:iam::654251711600:role/ecsTaskExecutionRole`
- task security group: `sg-01992c69f053b237a`
- ALB security group: `sg-05667bcec9cdb7eea`
- ALB health check path: `/ping`
- default security group is not enough because it does not expose `8080`

## Recommended ECS commands

Create the cluster if needed:

```bash
aws ecs create-cluster --cluster-name agentcore-datadog-poc --region ap-northeast-2
```

Register the task definition:

```bash
aws ecs register-task-definition \
  --cli-input-json file://ecs/task-definition.json \
  --region ap-northeast-2
```

Create the service:

```bash
aws ecs create-service \
  --cli-input-json file://ecs/service-definition.json \
  --region ap-northeast-2
```

## After ECS is live

1. Confirm `http://<alb-dns>/ping`
2. Confirm `http://<alb-dns>/customers/CUST-1001`
3. Replace `servers.url` in `openapi/customer-service.yaml`
4. Register the OpenAPI in AgentCore Gateway
5. Verify Datadog APM and CloudWatch-backed Gateway metrics
