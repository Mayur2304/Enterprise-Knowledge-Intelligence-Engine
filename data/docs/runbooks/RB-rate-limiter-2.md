---
doc_id: 'RB-rate-limiter-2'
type: 'runbook'
title: 'rate-limiter runbook: Redis failover'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'rate-limiter'
---

# rate-limiter runbook: Redis failover

## Symptom

Quota checks slow down and the fail-open counter climbs.

## Diagnosis

Look for a primary election in the Redis Sentinel log.

## Fix

Wait 90 seconds for the election to finish; if it has not, promote the replica by hand.
