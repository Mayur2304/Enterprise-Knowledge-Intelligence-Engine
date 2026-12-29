---
doc_id: 'RB-api-gateway-1'
type: 'runbook'
title: 'api-gateway runbook: Elevated 502 responses'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'api-gateway'
---

# api-gateway runbook: Elevated 502 responses

## Symptom

Clients see 502 errors in one region while others look normal.

## Diagnosis

Check whether upstream connection pools are exhausted on the regional dashboard.

## Fix

Drain the region with the traffic-shift tool, recycle the pods in batches of 10, then restore traffic over 15 minutes.
