---
doc_id: 'RB-cart-service-2'
type: 'runbook'
title: 'cart-service runbook: Stale prices in the basket'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'cart-service'
---

# cart-service runbook: Stale prices in the basket

## Symptom

The basket total differs from the product page.

## Diagnosis

Compare the price quote timestamp with the current time.

## Fix

Flush the quote cache for the affected currency.
