---
doc_id: 'RB-payment-router-1'
type: 'runbook'
title: 'payment-router runbook: Card processor outage'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'payment-router'
---

# payment-router runbook: Card processor outage

## Symptom

Charge failures from a single processor exceed 5 percent.

## Diagnosis

Confirm with the processor status page and the per-processor dashboard.

## Fix

Set the processor weight to zero and let traffic move to the alternatives.
