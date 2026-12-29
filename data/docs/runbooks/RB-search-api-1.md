---
doc_id: 'RB-search-api-1'
type: 'runbook'
title: 'search-api runbook: Zero results for common words'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'search-api'
---

# search-api runbook: Zero results for common words

## Symptom

Popular searches return nothing.

## Diagnosis

Compare the live index alias with the most recent build.

## Fix

Point the alias back at the previous index build.
