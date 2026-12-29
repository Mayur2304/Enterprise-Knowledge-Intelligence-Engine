---
doc_id: 'RB-inventory-service-1'
type: 'runbook'
title: 'inventory-service runbook: Oversold items'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'inventory-service'
---

# inventory-service runbook: Oversold items

## Symptom

More units are sold than the warehouse holds.

## Diagnosis

Look for stock movements that arrived out of order.

## Fix

Freeze the item, run a stock recount and cancel the excess orders.
