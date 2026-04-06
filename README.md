# AgentCore Gateway + Datadog PoC

This workspace is a minimal proof of concept for showing that an existing internal system can be exposed to an agent app through Bedrock AgentCore Gateway without building a custom MCP server.

## Scope

The first validation target is narrow on purpose.

- thin REST adapter with mock business data
- OpenAPI spec for AgentCore Gateway
- placeholders for frontend and agent app
- Datadog validation checklist for metrics and traces

## Architecture

```text
User -> Frontend -> Agent App -> AgentCore Runtime -> AgentCore Gateway -> REST Adapter -> Mock or Internal Data
```

## Why this shape

- keeps the demo focused on business value instead of infrastructure sprawl
- shows that existing internal systems can be wrapped with a thin REST layer
- gives a clean path for Datadog validation in two layers
  - Gateway metrics through CloudWatch
  - REST traces through Datadog APM

## Folder map

- `rest-adapter/`: FastAPI adapter with customer and contract lookup endpoints
- `agent-app/`: FastAPI demo agent with Datadog workflow, agent, tool, and llm spans
- `gateway/`: AWS CLI starter payloads for creating AgentCore Gateway resources later
- `openapi/`: static OpenAPI file for Gateway registration
- `ecs/`: starter task definition for the first Fargate deploy
- `mock-data/`: demo customer records
- `frontend/`: placeholder for the customer-facing UI
- `docs/`: validation notes and run checklist

## Recommended first demo

Question:

```text
Tell me the current contract status for CUST-1001 and summarize recent issues.
```

Expected tool path:

1. agent app receives the question
2. agent app calls the Gateway tool backed by `/customers/{customerId}/summary`
3. REST adapter returns compact JSON
4. agent app turns that into a user-friendly answer
5. Datadog shows the request path and latency

## Next steps

1. Run the REST adapter locally.
2. Replace the OpenAPI server URL with the real adapter host.
3. Register the OpenAPI spec in AgentCore Gateway.
4. Connect the future `agent-app` to the Gateway tool.
5. Confirm metrics in Datadog trial.

For deployment preparation, see `docs/ecs-deploy-checklist.md`.
