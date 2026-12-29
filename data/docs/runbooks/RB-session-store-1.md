---
doc_id: 'RB-session-store-1'
type: 'runbook'
title: 'session-store runbook: Memory pressure'
access: 'public'
version: 2
updated: '2025-12-16'
service: 'session-store'
---

# session-store runbook: Memory pressure

## Symptom

Evictions rise and users are signed out unexpectedly.

## Diagnosis

Compare the memory fragmentation ratio with the 1.5 threshold.

## Fix

Enable active defragmentation, then add one shard if evictions continue.
