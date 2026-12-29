---
doc_id: 'RB-api-gateway-2'
type: 'runbook'
title: 'api-gateway runbook: Expiring TLS certificate'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'api-gateway'
---

# api-gateway runbook: Expiring TLS certificate

## Symptom

The certificate monitor warns that expiry is less than 21 days away.

## Diagnosis

Confirm the renewal job last succeeded and that the DNS challenge record exists.

## Fix

Trigger a manual renewal and reload the edge listeners; no restart is needed.
