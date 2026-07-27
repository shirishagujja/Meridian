# 0010: Terraform and Helm are written and validated, not applied

## Status
Accepted

## Context
Everything else in this repo — every service, the Kafka pipeline, the
observability stack — has been run and verified against the real running
system (see the ADRs and commit history for specifics). The infrastructure
code in `infra/` is different: running `terraform apply` against the module
in `infra/terraform/envs/dev` provisions a real VPC, EKS cluster, RDS
instance, and ElastiCache replication group in AWS, which costs real money
and requires AWS credentials this project was never given.

## Decision
`infra/terraform/` and `infra/helm/` are real, complete, reviewable
infrastructure code — not placeholders — but they've only been checked with
`terraform validate`, `terraform fmt`, `helm lint`, and `helm template`,
never `terraform apply` or a real `helm install` against a cluster. That
distinction is stated here explicitly rather than left to be discovered.

What "validated but not applied" actually rules out finding:
- Whether the AWS account's service quotas, IAM permissions, or region
  actually allow every resource here to be created.
- Runtime behavior — whether the IRSA role's policy is sufficient for
  core-api to actually read its secrets, whether the security group rules
  correctly permit the traffic they're meant to, whether the EKS node
  group can actually pull images from ECR.
- Cost. Nothing here has been through a `terraform plan` cost estimate.

## Consequences
- Provisioning this for real is a deliberate next step, not an accident
  waiting to happen — it needs an AWS account, a decision about who pays
  for it, and explicit sign-off before `terraform apply` runs against
  anything.
- The honest claim for this portion of the project is "I can design and
  write infrastructure as code that passes static validation," not "I've
  operated this in production." Both are worth something in an interview;
  only one of them is true here, and this ADR is what keeps that from
  being overstated.
