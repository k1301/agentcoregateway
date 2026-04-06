# Datadog Validation Checklist

## Goal

Confirm that a thin REST adapter behind Bedrock AgentCore Gateway is observable in Datadog.

## What to verify

1. CloudWatch metrics for AgentCore Gateway appear in Datadog after AWS integration is enabled.
2. REST adapter traces appear in Datadog APM when the adapter is started with `ddtrace-run`.
3. One end-to-end question produces a visible chain:
   - frontend request
   - agent app call
   - gateway invocation
   - REST adapter response

## Quick run commands

From `rest-adapter/`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
DD_SERVICE=customer-rest-adapter DD_ENV=dev DD_VERSION=0.1.0 ddtrace-run uvicorn app:app --host 0.0.0.0 --port 8080 --reload
```

Smoke test:

```bash
curl http://localhost:8080/ping
curl http://localhost:8080/customers/CUST-1001
curl 'http://localhost:8080/customers/CUST-1001/summary?include_orders=true&include_issues=true'
```

## Datadog notes

- AgentCore Gateway metrics are expected through CloudWatch integration, not directly from the FastAPI app.
- REST adapter traces are expected through `ddtrace`.
- LLM Observability for the overall agent flow will still require instrumentation in the future `agent-app`.
