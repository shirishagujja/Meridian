#!/bin/bash
# Runs ON THE EC2 HOST. Dumps Postgres to a timestamped, compressed file
# under /opt/meridian/backups and prunes anything older than 14 days.
#
# This is the *logical* backup (survives a bad migration, a bad query, an
# accidental delete). The EBS snapshot (see deploy/README.md) is the
# *physical* backup (survives losing the whole volume) — you want both,
# they protect against different failure modes.
#
# Install as a daily cron job:
#   crontab -e
#   0 3 * * * /opt/meridian/deploy/scripts/backup.sh >> /var/log/meridian-backup.log 2>&1

set -euo pipefail

BACKUP_DIR=/opt/meridian/backups
STAMP=$(date +%Y%m%d-%H%M%S)
RETENTION_DAYS=14

mkdir -p "$BACKUP_DIR"

cd /opt/meridian
docker compose -f deploy/docker-compose.prod.yml exec -T postgres \
  pg_dump -U meridian meridian | gzip > "$BACKUP_DIR/meridian-$STAMP.sql.gz"

echo "Backup written: $BACKUP_DIR/meridian-$STAMP.sql.gz ($(du -h "$BACKUP_DIR/meridian-$STAMP.sql.gz" | cut -f1))"

find "$BACKUP_DIR" -name 'meridian-*.sql.gz' -mtime "+$RETENTION_DAYS" -delete
