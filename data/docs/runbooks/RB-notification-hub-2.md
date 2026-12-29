---
doc_id: 'RB-notification-hub-2'
type: 'runbook'
title: 'notification-hub runbook: Repeated messages'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'notification-hub'
---

# notification-hub runbook: Repeated messages

## Symptom

Customers receive the same text several times.

## Diagnosis

Look for consumer restarts without committed offsets.

## Fix

Enable the deduplication window of 6 hours.
