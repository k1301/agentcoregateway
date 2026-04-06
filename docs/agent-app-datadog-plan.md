# Agent App Datadog Plan

## Goal

Use the agent app as the primary Datadog LLM Observability entry point, while keeping the tool backend swappable between direct REST and AgentCore Gateway.

## What appears in Datadog

- `workflow` span: the end-to-end request
- `agent` span: the decision-making layer
- `tool` span: the external lookup call
- `llm` span: the final answer synthesis step

## First mode

Use direct REST first:

- `TOOL_BACKEND_MODE=direct-rest`
- `CUSTOMER_SUMMARY_URL_TEMPLATE=http://127.0.0.1:8080/customers/{customer_id}/summary`

This lets us verify the Datadog span structure without waiting for the Gateway to be live.

## Gateway cutover mode

Switch later:

- `TOOL_BACKEND_MODE=agentcore-gateway`
- `CUSTOMER_SUMMARY_URL_TEMPLATE=<gateway-backed endpoint>`

The tool span name changes from `direct_rest_customer_summary` to `agentcore_gateway_customer_summary`, so the Datadog trace view remains easy to explain during training.
