---
doc_id: 'RB-media-store-1'
type: 'runbook'
title: 'media-store runbook: Slow image delivery'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'media-store'
---

# media-store runbook: Slow image delivery

## Symptom

Image latency exceeds 800 milliseconds at the edge.

## Diagnosis

Check the variant cache hit ratio, which should be above 92 percent.

## Fix

Pre-warm the variant cache from the popular items list.
