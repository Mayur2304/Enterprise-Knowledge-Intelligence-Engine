---
doc_id: 'RB-product-catalog-1'
type: 'runbook'
title: 'product-catalog runbook: Failed nightly export'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'product-catalog'
---

# product-catalog runbook: Failed nightly export

## Symptom

Downstream teams report that the product file is missing.

## Diagnosis

Read the export job log for schema validation errors.

## Fix

Fix or quarantine the invalid product, then rerun the export with the resume flag.
