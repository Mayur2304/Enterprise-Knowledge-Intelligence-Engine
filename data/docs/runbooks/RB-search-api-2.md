---
doc_id: 'RB-search-api-2'
type: 'runbook'
title: 'search-api runbook: Slow queries'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'search-api'
---

# search-api runbook: Slow queries

## Symptom

Search latency passes 600 milliseconds.

## Diagnosis

Look for wildcard-heavy queries in the slow log.

## Fix

Block leading wildcards and add 2 data nodes.
