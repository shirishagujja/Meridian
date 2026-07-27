# 0006: Local Fernet key as a stand-in for AWS KMS envelope encryption

## Status
Accepted

## Context
Plaid access tokens are the single most sensitive credential in the system —
whoever holds one can read a user's real bank transactions. The design calls
for AWS KMS envelope encryption in production. This repository has no AWS
account wired up yet, and provisioning one is a separate, explicit decision
(see Milestone 10 — Terraform is written but not applied).

## Decision
`app/core/encryption.py` implements the same call shape a KMS-backed service
would (`encrypt(plaintext) -> ciphertext`, `decrypt(ciphertext) -> plaintext`),
but backs it with a single static Fernet key read from `ENCRYPTION_KEY`
instead of a KMS `GenerateDataKey`/`Decrypt` call per record.

## Consequences
- Institutions' `access_token_ciphertext` column is real ciphertext, never
  plaintext, on disk today — the property that matters for the local/dev
  environment.
- The static key is a real gap versus production: one leaked `ENCRYPTION_KEY`
  decrypts every stored token, whereas KMS envelope encryption limits blast
  radius per record and gives audit-logged, revocable access.
- Swapping in real KMS later only touches `app/core/encryption.py` — callers
  (`app/institutions/service.py`) are unaffected, since they only see
  `encrypt`/`decrypt`.
