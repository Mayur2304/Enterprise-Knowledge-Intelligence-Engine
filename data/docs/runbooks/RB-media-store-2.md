---
doc_id: 'RB-media-store-2'
type: 'runbook'
title: 'media-store runbook: Bucket approaching capacity'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'media-store'
---

# media-store runbook: Bucket approaching capacity

## Symptom

The storage alarm fires at 85 percent full.

## Diagnosis

Find variants past their retention date that were never swept.

## Fix

Run the variant sweeper with a dry run first, then for real.
