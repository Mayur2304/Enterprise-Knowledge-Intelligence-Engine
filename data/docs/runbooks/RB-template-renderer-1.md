---
doc_id: 'RB-template-renderer-1'
type: 'runbook'
title: 'template-renderer runbook: Broken message layout'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'template-renderer'
---

# template-renderer runbook: Broken message layout

## Symptom

Emails arrive with raw placeholders.

## Diagnosis

Validate the template against its data contract.

## Fix

Revert the template commit and clear the compiled cache.
