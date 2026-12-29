---
doc_id: 'RB-user-directory-1'
type: 'runbook'
title: 'user-directory runbook: Replication lag'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'user-directory'
---

# user-directory runbook: Replication lag

## Symptom

Profile edits do not appear for some readers.

## Diagnosis

Measure replay lag; anything above 30 seconds is abnormal.

## Fix

Route reads to the primary and restart the lagging replica.
