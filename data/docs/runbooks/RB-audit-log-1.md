---
doc_id: 'RB-audit-log-1'
type: 'runbook'
title: 'audit-log runbook: Ingestion backlog'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'audit-log'
---

# audit-log runbook: Ingestion backlog

## Symptom

Audit entries appear more than 20 minutes late.

## Diagnosis

Check consumer lag and the size of ClickHouse insert batches.

## Fix

Raise the insert batch size to 50,000 rows and add 2 consumers.
