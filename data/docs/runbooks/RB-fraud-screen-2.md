---
doc_id: 'RB-fraud-screen-2'
type: 'runbook'
title: 'fraud-screen runbook: Scoring timeouts'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'fraud-screen'
---

# fraud-screen runbook: Scoring timeouts

## Symptom

Payments pass without a risk score.

## Diagnosis

Check feature read latency and the default-score counter.

## Fix

Switch to the rules-only fallback until latency recovers.
