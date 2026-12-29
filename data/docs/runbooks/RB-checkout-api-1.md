---
doc_id: 'RB-checkout-api-1'
type: 'runbook'
title: 'checkout-api runbook: Orders stuck in processing'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'checkout-api'
---

# checkout-api runbook: Orders stuck in processing

## Symptom

Orders stay in the processing state after payment succeeded.

## Diagnosis

Search for completed payments without a matching order confirmation.

## Fix

Run the order reconciler for the affected window; it is safe to run repeatedly.
