#!/bin/bash
set -euxo pipefail

APP_ROOT="/opt/agentcore-datadog-poc"
ARTIFACT_S3_URI="s3://654251711600-agentcore-datadog-poc-artifacts/bundles/agentcore-datadog-poc-ec2.tar.gz"

mkdir -p "$APP_ROOT"
cd /tmp
aws s3 cp "$ARTIFACT_S3_URI" /tmp/agentcore-datadog-poc.tar.gz
tar -xzf /tmp/agentcore-datadog-poc.tar.gz -C "$APP_ROOT"

bash "$APP_ROOT/ec2/bootstrap.sh"
