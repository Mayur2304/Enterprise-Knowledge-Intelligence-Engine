---
doc_id: 'RB-ledger-core-1'
type: 'runbook'
title: 'ledger-core runbook: Books do not balance at close'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'ledger-core'
---

# ledger-core runbook: Books do not balance at close

## Symptom

The daily close job reports a non-zero difference.

## Diagnosis

List unmatched entries by posting batch.

## Fix

Post a reversing entry for the faulty batch and rerun the close.
