---
doc_id: 'RB-product-catalog-2'
type: 'runbook'
title: 'product-catalog runbook: Missing variants'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'product-catalog'
---

# product-catalog runbook: Missing variants

## Symptom

Sizes or colours vanish from product pages.

## Diagnosis

Check whether the variant collection has unindexed queries.

## Fix

Rebuild the variant index in the background; it takes about 25 minutes.
