#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_DIR="$ROOT_DIR/build"
ARCHIVE_PATH="$BUILD_DIR/agentcore-datadog-poc-ec2.tar.gz"

mkdir -p "$BUILD_DIR"
rm -f "$ARCHIVE_PATH"

export COPYFILE_DISABLE=1
cd "$ROOT_DIR"
tar -czf "$ARCHIVE_PATH" \
  agent-app \
  rest-adapter \
  mock-data \
  ec2 \
  README.md

echo "$ARCHIVE_PATH"
