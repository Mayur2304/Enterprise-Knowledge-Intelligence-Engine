---
doc_id: 'RB-config-store-2'
type: 'runbook'
title: 'config-store runbook: Bad flag rollout'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'config-store'
---

# config-store runbook: Bad flag rollout

## Symptom

Error rates jump right after a configuration push.

## Diagnosis

List revisions from the last hour and diff the most recent one.

## Fix

Roll back to the previous revision with the revert command; clients pick it up within 60 seconds.
