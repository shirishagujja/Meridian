#!/bin/bash
# Runs ON THE EC2 HOST. Restores Postgres from a backup made by backup.sh.
# DESTRUCTIVE: drops and recreates the meridian database first.
#
# Usage: ./restore.sh /opt/meridian/backups/meridian-20260101-030000.sql.gz

set -euo pipefail

if [ $# -ne 1 ]; then
  echo "Usage: $0 <path-to-backup.sql.gz>" >&2
  exit 1
fi
BACKUP_FILE="$1"

cd /opt/meridian

read -r -p "This will DROP and recreate the meridian database. Continue? [y/N] " confirm
if [[ "$confirm" != "y" && "$confirm" != "Y" ]]; then
  echo "Aborted."
  exit 1
fi

echo "Stopping consumers so nothing writes during restore..."
docker compose -f deploy/docker-compose.prod.yml stop core-api enrichment-service anomaly-service notification-service market-data-service

docker compose -f deploy/docker-compose.prod.yml exec -T postgres \
  psql -U meridian -d postgres -c "DROP DATABASE IF EXISTS meridian;"
docker compose -f deploy/docker-compose.prod.yml exec -T postgres \
  psql -U meridian -d postgres -c "CREATE DATABASE meridian OWNER meridian;"

echo "Restoring from $BACKUP_FILE..."
gunzip -c "$BACKUP_FILE" | docker compose -f deploy/docker-compose.prod.yml exec -T postgres \
  psql -U meridian -d meridian

echo "Restarting the stack..."
docker compose -f deploy/docker-compose.prod.yml up -d

echo "Restore complete."
