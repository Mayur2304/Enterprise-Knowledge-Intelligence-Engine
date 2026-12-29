---
doc_id: 'RB-cart-service-1'
type: 'runbook'
title: 'cart-service runbook: Baskets appear empty'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'cart-service'
---

# cart-service runbook: Baskets appear empty

## Symptom

Shoppers report that saved items have vanished.

## Diagnosis

Check whether session keys are being evicted early.

## Fix

Restore baskets from the hourly snapshot using the basket restore job.
