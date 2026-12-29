---
doc_id: 'RB-auth-service-2'
type: 'runbook'
title: 'auth-service runbook: Emergency signing key rotation'
access: 'restricted'
version: 1
updated: '2025-12-16'
service: 'auth-service'
---

# auth-service runbook: Emergency signing key rotation

## Symptom

A token signing key is suspected to be compromised.

## Diagnosis

Confirm the key identifier in the key vault under the path vault/auth/signing.

## Fix

Two security officers must jointly publish the replacement key, then revoke the old one after 16 minutes.
