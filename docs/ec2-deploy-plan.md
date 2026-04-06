# EC2 Deploy Plan

## Goal

Run both `rest-adapter` and `agent-app` on one EC2 instance first so Datadog agentless can be tested before the Gateway cutover.

## Shape

```text
Internet -> EC2
  - rest-adapter on :8080
  - agent-app on :8090
```

## Why this helps

- easiest way to run `ddtrace-run` with full control
- avoids container build friction for the first Datadog test
- keeps the direct REST and later Gateway switch in the same app code

## What the instance needs

- Amazon Linux 2023 ARM64
- instance profile: `SSM_EC2Role`
- public subnet with public IP
- security group allowing `8090/tcp` inbound for the demo
- outbound internet access for Datadog agentless

## Runtime notes

- `rest-adapter.service` starts plain Uvicorn on port `8080`
- `agent-app.service` starts with `ddtrace-run` on port `8090`
- Datadog stays disabled until `DD_API_KEY` is set in `agentcore.env`

## After launch

1. connect with SSM
2. edit `/opt/agentcore-datadog-poc/agentcore.env`
3. set:
   - `DD_API_KEY`
   - `DD_LLMOBS_ENABLED=1`
   - `DD_LLMOBS_AGENTLESS_ENABLED=1`
4. restart `agent-app.service`
5. call `http://<public-ip>:8090/ask`
