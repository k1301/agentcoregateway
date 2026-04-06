# Gateway Cutover

## Why this file exists

The agent app already works against the direct REST adapter. This document captures the shortest path for switching the tool backend to AgentCore Gateway once the REST adapter is publicly reachable through ALB.

## What must exist first

- REST adapter running on a public endpoint
- `openapi/customer-service.yaml` updated with that live URL
- IAM role for Bedrock AgentCore Gateway
- API key protection enabled on the REST adapter
- Matching AgentCore API key credential provider created

## Create the gateway

Fill placeholders in `gateway/create-gateway.json`, then run:

```bash
aws bedrock-agentcore-control create-gateway \
  --cli-input-json file://gateway/create-gateway.json \
  --region ap-northeast-2
```

## Create the gateway target

Convert `openapi/customer-service.yaml` to a single-line payload or upload it to S3, then update `gateway/create-gateway-target.json`.

For an OpenAPI target, use an `API_KEY` credential provider configuration. In this PoC, the gateway sends `x-api-key` in the request header.

Run:

```bash
aws bedrock-agentcore-control create-gateway-target \
  --cli-input-json file://gateway/create-gateway-target.json \
  --region ap-northeast-2
```

## Switch the agent app

Keep the code unchanged and update only environment variables:

- `TOOL_BACKEND_MODE=agentcore-gateway`
- `CUSTOMER_SUMMARY_URL_TEMPLATE=<gateway-backed summary endpoint>`
- `TOOL_AUTH_HEADER_NAME=` and `TOOL_AUTH_HEADER_VALUE=` should be left empty after the cutover, because the gateway authenticates to the REST adapter on behalf of the app.

The Datadog `tool` span will then be named `agentcore_gateway_customer_summary` instead of `direct_rest_customer_summary`.
