#!/usr/bin/env bash
set -euo pipefail

APP_ROOT="/opt/agentcore-datadog-poc"
VENV_PATH="$APP_ROOT/.venv"

dnf update -y
dnf install -y python3.13 python3.13-pip tar gzip

cd "$APP_ROOT"

python3.13 -m venv "$VENV_PATH"
source "$VENV_PATH/bin/activate"
pip install --upgrade pip
pip install -r rest-adapter/requirements.txt
pip install -r agent-app/requirements.txt

cp ec2/agentcore.env.example "$APP_ROOT/agentcore.env" || true
chmod +x "$APP_ROOT/ec2/start-agent-app.sh"

cat > /etc/systemd/system/rest-adapter.service <<'EOF'
[Unit]
Description=AgentCore Datadog PoC REST Adapter
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/opt/agentcore-datadog-poc
EnvironmentFile=/opt/agentcore-datadog-poc/agentcore.env
ExecStart=/opt/agentcore-datadog-poc/.venv/bin/uvicorn app:app --app-dir rest-adapter --host 0.0.0.0 --port 8080
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/systemd/system/agent-app.service <<'EOF'
[Unit]
Description=AgentCore Datadog PoC Agent App
After=network-online.target rest-adapter.service
Wants=network-online.target

[Service]
Type=simple
User=ec2-user
WorkingDirectory=/opt/agentcore-datadog-poc
EnvironmentFile=/opt/agentcore-datadog-poc/agentcore.env
ExecStart=/opt/agentcore-datadog-poc/ec2/start-agent-app.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

chown -R ec2-user:ec2-user "$APP_ROOT"
chmod 600 "$APP_ROOT/agentcore.env"

systemctl daemon-reload
systemctl enable rest-adapter.service
systemctl enable agent-app.service
systemctl restart rest-adapter.service
systemctl restart agent-app.service
