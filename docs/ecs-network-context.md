# ECS Network Context

This file captures the AWS defaults discovered in `ap-northeast-2` for the PoC.

## Existing resources

- AWS account: `654251711600`
- region: `ap-northeast-2`
- existing ECS cluster in the account: `semantic-cache`
- ECS task execution role: `arn:aws:iam::654251711600:role/ecsTaskExecutionRole`

## Recommended cluster choice for this PoC

Use a separate ECS cluster named `agentcore-datadog-poc`.

That keeps this work clearly separate from the older `semantic-cache` resources and makes the Datadog demo easier to explain.

## Created PoC resources

- ECS cluster: `agentcore-datadog-poc`
- ECR repository: `654251711600.dkr.ecr.ap-northeast-2.amazonaws.com/agentcore-customer-adapter`
- CloudWatch log group: `/ecs/agentcore-customer-adapter`
- ALB security group: `sg-05667bcec9cdb7eea`
- REST adapter task security group: `sg-01992c69f053b237a`

## Default VPC

- VPC ID: `vpc-0ac7c7c45462005da`
- CIDR: `172.31.0.0/16`

## Default subnets

- `subnet-09bdce5168739b302` in `ap-northeast-2a`
- `subnet-053c354e12369f280` in `ap-northeast-2b`
- `subnet-0c2b72bdd24721d7d` in `ap-northeast-2c`
- `subnet-069cf10a2c971eb05` in `ap-northeast-2d`

All of these default subnets currently have `MapPublicIpOnLaunch=true`, which is acceptable for a first Fargate PoC.

## Default security group warning

Default security group ID: `sg-0394db53d77770ad1`

Current inbound rules on the default security group are only:

- `tcp/80`
- `tcp/443`
- `tcp/3306`

It does **not** allow `tcp/8080`, so the REST adapter task should use a dedicated security group instead of the default one.

## Recommended PoC security group

Created security groups and current rules:

- `sg-05667bcec9cdb7eea` for the future ALB
  - inbound `tcp/80` from `0.0.0.0/0`
- `sg-01992c69f053b237a` for the ECS REST adapter task
  - inbound `tcp/8080` only from `sg-05667bcec9cdb7eea`

For a more production-like setup:

- put an ALB in front of the service
- allow inbound to the task only from the ALB security group
