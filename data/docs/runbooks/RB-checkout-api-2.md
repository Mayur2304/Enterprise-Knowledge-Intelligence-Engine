---
doc_id: 'RB-checkout-api-2'
type: 'runbook'
title: 'checkout-api runbook: Checkout timeout storm'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'checkout-api'
---

# checkout-api runbook: Checkout timeout storm

## Symptom

Abandonment climbs as order attempts hit the time limit.

## Diagnosis

Break the latency down by downstream call to find the slow one.

## Fix

Open the circuit breaker for the slow call and enable degraded mode.
