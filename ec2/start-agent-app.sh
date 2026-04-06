#!/usr/bin/env bash
set -euo pipefail

cd /opt/agentcore-datadog-poc
source .venv/bin/activate
exec ddtrace-run python -m uvicorn app:app --app-dir agent-app --host 0.0.0.0 --port 8090
