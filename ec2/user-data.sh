#!/bin/bash
set -euxo pipefail

APP_ROOT="/opt/agentcore-datadog-poc"
ARTIFACT_S3_URI="__ARTIFACT_S3_URI__"

mkdir -p "$APP_ROOT"
cd /tmp
aws s3 cp "$ARTIFACT_S3_URI" /tmp/agentcore-datadog-poc.tar.gz
tar -xzf /tmp/agentcore-datadog-poc.tar.gz -C "$APP_ROOT"

bash "$APP_ROOT/ec2/bootstrap.sh"
