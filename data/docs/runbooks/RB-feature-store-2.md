---
doc_id: 'RB-feature-store-2'
type: 'runbook'
title: 'feature-store runbook: Read latency regression'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'feature-store'
---

# feature-store runbook: Read latency regression

## Symptom

Feature reads take longer than 40 milliseconds.

## Diagnosis

Look for large partitions and pending compactions.

## Fix

Throttle compaction to 32 megabytes per second and add a node.
