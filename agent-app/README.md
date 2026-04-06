# Agent App

This directory contains a minimal FastAPI-based agent app for the Datadog PoC.

## What it does

- accepts a user question at `POST /ask`
- creates Datadog `workflow`, `agent`, `tool`, and `llm` spans
- fetches customer summary data from a configurable tool backend
- returns a deterministic natural-language answer

## Why this shape

This app makes the LLM Observability structure visible now, and it can switch between direct REST and the real AgentCore Gateway path.

- for the first pass, point the tool backend directly to the local `rest-adapter`
- later, switch the same app to AgentCore Gateway by changing environment variables only

## Run locally

From the PoC root:

```bash
source .venv/bin/activate
pip install -r agent-app/requirements.txt
uvicorn app:app --app-dir agent-app --host 127.0.0.1 --port 8090
```

## Datadog agentless example

```bash
source .venv/bin/activate
export DD_SITE='us5.datadoghq.com'
export DD_LLMOBS_ENABLED=1
export DD_LLMOBS_AGENTLESS_ENABLED=1
export DD_LLMOBS_ML_APP='agentcore-datadog-poc'
export DD_SERVICE='customer-agent-app'
export DD_ENV='dev'
export DD_VERSION='0.1.0'
export CUSTOMER_SUMMARY_URL_TEMPLATE='http://127.0.0.1:8080/customers/{customer_id}/summary'

read -s DD_API_KEY
export DD_API_KEY

ddtrace-run uvicorn app:app --app-dir agent-app --host 127.0.0.1 --port 8090
```

## Switch to Gateway

When the AgentCore Gateway endpoint is ready, keep the app code unchanged and update:

- `TOOL_BACKEND_MODE=agentcore-gateway`
- `AGENTCORE_GATEWAY_URL=<gateway mcp endpoint>`
- `AGENTCORE_GATEWAY_TOOL_NAME=customer-summary-openapi-target-https___getCustomerSummary`
- `AGENTCORE_GATEWAY_PROTOCOL_VERSION=2025-06-18`

The app will then sign MCP requests with AWS IAM, initialize the MCP session, and call the Gateway tool instead of calling the REST adapter directly.

## Demo request

```bash
curl -X POST http://127.0.0.1:8090/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Tell me the current contract status for CUST-1001 and summarize recent issues."}'
```
