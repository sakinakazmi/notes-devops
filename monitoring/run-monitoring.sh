#!/bin/bash
# Runs the monitoring containers on the master machine. Usage: sudo ./run-monitoring.sh <public-ip>
set -euo pipefail
PUBLIC_IP="$1"
MASTER_IP="$(hostname -I | awk '{print $1}')"
CONF=/opt/monitoring

docker rm -f blackbox alertmanager prometheus grafana >/dev/null 2>&1 || true

docker run -d --name blackbox --restart unless-stopped \
  -p "$MASTER_IP:9115:9115" \
  prom/blackbox-exporter:v0.30.0

docker run -d --name alertmanager --restart unless-stopped \
  -p "$MASTER_IP:9093:9093" \
  -v "$CONF/alertmanager:/etc/alertmanager:ro" \
  -v alertmanager-data:/alertmanager \
  prom/alertmanager:v0.35.1 \
  --config.file=/etc/alertmanager/alertmanager.yml \
  --storage.path=/alertmanager

docker run -d --name prometheus --restart unless-stopped \
  -p 9090:9090 \
  -v "$CONF/prometheus:/etc/prometheus:ro" \
  -v prometheus-data:/prometheus \
  prom/prometheus:v3.17.0 \
  --config.file=/etc/prometheus/prometheus.yml \
  --storage.tsdb.path=/prometheus \
  --storage.tsdb.retention.time=30d \
  --web.external-url="http://$PUBLIC_IP:9090/"

docker run -d --name grafana --restart unless-stopped \
  -p 3000:3000 \
  -v "$CONF/grafana/provisioning:/etc/grafana/provisioning:ro" \
  -v "$CONF/grafana/dashboards:/etc/grafana/dashboards:ro" \
  -v "$CONF/grafana/admin_password:/run/secrets/admin_password:ro" \
  -v grafana-data:/var/lib/grafana \
  -e GF_SECURITY_ADMIN_PASSWORD__FILE=/run/secrets/admin_password \
  grafana/grafana:13.4.1
