---
doc_id: 'RB-job-scheduler-1'
type: 'runbook'
title: 'job-scheduler runbook: Stuck batch queue'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'job-scheduler'
---

# job-scheduler runbook: Stuck batch queue

## Symptom

Jobs stay in the pending state for more than 10 minutes.

## Diagnosis

Look for a stale leader lease in the scheduler table.

## Fix

Delete the stale lease row; another node takes over within 30 seconds.
