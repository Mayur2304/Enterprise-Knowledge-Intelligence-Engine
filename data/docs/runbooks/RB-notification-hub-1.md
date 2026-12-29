---
doc_id: 'RB-notification-hub-1'
type: 'runbook'
title: 'notification-hub runbook: Delayed order emails'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'notification-hub'
---

# notification-hub runbook: Delayed order emails

## Symptom

Confirmation emails arrive more than 10 minutes late.

## Diagnosis

Inspect the send queue depth per provider.

## Fix

Move traffic to the secondary email provider.
