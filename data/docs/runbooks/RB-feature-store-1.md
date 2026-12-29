---
doc_id: 'RB-feature-store-1'
type: 'runbook'
title: 'feature-store runbook: Stale features'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'feature-store'
---

# feature-store runbook: Stale features

## Symptom

Models receive values that are hours old.

## Diagnosis

Check the freshness gauge of the streaming job.

## Fix

Restart the streaming job from its last checkpoint.
