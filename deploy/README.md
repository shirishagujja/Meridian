# Single-EC2 production deployment

One box running the whole stack via Docker Compose — Postgres, Redis,
Redpanda, all six app services, and the observability stack — behind
nginx. See `docs/adr/0011-single-ec2-instance-sizing.md` for why `t3.large`,
and the note at the top of `docker-compose.prod.yml` for the differences
from local dev.

**This is a single-host portfolio deployment, not a highly-available
one.** If the instance or its EBS volume is lost, you're restoring from
backup (below), not failing over. That's an accepted tradeoff for what
this is — see `docs/adr/0010-terraform-written-not-applied.md` for the
same kind of honest scoping applied to the bigger EKS design.

## First-time deployment

Everything below happens **on the EC2 host**, over an SSM Session Manager
session (`terraform output connect_command` gives you the exact command
once the instance exists — no SSH key, no port 22).

```bash
sudo su - ubuntu
cd /opt/meridian
git clone https://github.com/shirisha456/Meridian.git .

cp deploy/secrets.env.example /opt/meridian/secrets.env
# Edit /opt/meridian/secrets.env with real values — see the comments in
# secrets.env.example for how to generate each one. Then:
chmod 600 /opt/meridian/secrets.env

docker compose -f deploy/docker-compose.prod.yml up -d --build
docker compose -f deploy/docker-compose.prod.yml ps   # everything should be Up (healthy) within ~60s
```

At this point the app is live at `http://<elastic-ip>` (check
`terraform output url`). No browser-trusted padlock yet — see HTTPS below.

## HTTPS

**If you have a domain:** point an A record at the Elastic IP, wait for it
to propagate (`dig +short yourdomain.com` should return the IP), then:

```bash
./deploy/scripts/enable-https.sh yourdomain.com you@example.com
```

**If you don't have a domain yet:** the app is reachable over plain HTTP
at the Elastic IP. Browsers will show a "not secure" warning — there is no
way to get a *browser-trusted* certificate for a bare IP address; that's
inherent to how the CA/Browser Forum's trust model works, not a
limitation of this setup. A domain (even a cheap one, or a free subdomain
from a provider like DuckDNS) is required for real HTTPS. Until then,
this is fine for a private portfolio demo, not for entering real
financial-account credentials.

## Rollback

```bash
cd /opt/meridian
git log --oneline -5        # find the commit to roll back to
git checkout <previous-sha>
docker compose -f deploy/docker-compose.prod.yml up -d --build
```

Database migrations are the one thing that don't automatically roll back —
`alembic downgrade -1` (run inside the core-api container) if the previous
commit's schema requires it. For a portfolio project's usage pattern this
is rarely necessary; check `apps/core-api/alembic/versions/` for whether
the migration you're rolling back past is additive (safe either way) or not.

## Backups

- **Logical (Postgres data):** `deploy/scripts/backup.sh`, cron'd nightly
  (see the comment at the top of that file for the crontab line). Restore
  with `deploy/scripts/restore.sh <file>`.
- **Physical (the whole disk — Postgres + Redpanda data + everything
  else):** an EBS snapshot. Not automated by Terraform in this minimal
  config (see the resource list in the deployment plan) — set up either:
  - A **Data Lifecycle Manager (DLM) policy** tagging the volume for
    automatic daily snapshots (recommended, ~2 minutes in the console:
    EC2 → Lifecycle Manager → Create snapshot lifecycle policy), or
  - A manual snapshot before any risky change:
    `aws ec2 create-snapshot --volume-id <id> --profile meridian --description "pre-change snapshot"`
- **Redpanda data** is retained on its own named volume (`redpanda_data`)
  with a 3-day internal retention window (`redpanda.log_retention_ms`) —
  it's an event log, not a source of truth the way Postgres is; losing it
  means losing replay-ability of recent events, not losing account data
  (every event's effect is already durably written to Postgres by the
  time a consumer processes it).

### Restoring after total loss (new instance)

1. `terraform apply` provisions a fresh instance (same EIP, since it's
   managed by Terraform independent of the instance).
2. Attach the most recent EBS snapshot as a new volume, or start clean and
   restore Postgres from the latest `backup.sh` output (stored wherever
   you're shipping backups off-box — see the note below).
3. Re-create `/opt/meridian/secrets.env` (it was never in the snapshot's
   git history and shouldn't be reconstructed from memory if avoidable —
   keep a copy in a password manager, not just on the box).

**Note:** `backup.sh` as written stores dumps on the same EBS volume it's
backing up — fine as a first line of defense, but if the volume itself is
lost, those backups go with it. For real protection, add an off-box copy
(`aws s3 cp` to a bucket, which does mean adding S3 + an IAM permission
for it — a deliberate scope decision to leave out of the minimal resource
list in the deployment plan; add it if you want this covered).

## Full cleanup / destroy

```bash
cd infra/terraform/envs/single-ec2
terraform destroy
```

Destroys the EC2 instance, its root EBS volume (not the DLM snapshots, if
you set those up — those are billed separately until you delete them),
the Elastic IP, the security group, the IAM role, the budget, and the
Route 53 zone/record if one was created. Nothing else in your AWS account
is touched.

To also remove any DLM snapshot policy and its accumulated snapshots
(these are **not** deleted by `terraform destroy`):

```bash
aws dlm get-lifecycle-policies --profile meridian
aws dlm delete-lifecycle-policy --policy-id <id> --profile meridian
aws ec2 describe-snapshots --owner-ids self --profile meridian
aws ec2 delete-snapshot --snapshot-id <id> --profile meridian   # repeat per snapshot
```
