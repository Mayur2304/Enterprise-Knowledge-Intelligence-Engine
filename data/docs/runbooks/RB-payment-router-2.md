---
doc_id: 'RB-payment-router-2'
type: 'runbook'
title: 'payment-router runbook: Duplicate charges'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'payment-router'
---

# payment-router runbook: Duplicate charges

## Symptom

A customer is billed twice for one order.

## Diagnosis

Look for two submissions that share an idempotency key.

## Fix

Refund the later charge and replay the webhook in quarantine mode.
