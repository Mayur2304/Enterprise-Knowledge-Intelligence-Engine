---
doc_id: 'RB-rate-limiter-1'
type: 'runbook'
title: 'rate-limiter runbook: Legitimate clients throttled'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'rate-limiter'
---

# rate-limiter runbook: Legitimate clients throttled

## Symptom

A partner reports 429 responses although they are under quota.

## Diagnosis

Compare the bucket key with the partner's client identifier; shared proxies collapse many users into one key.

## Fix

Add a dedicated bucket for the partner and raise its burst to 200.
