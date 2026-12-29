---
doc_id: 'RB-config-store-1'
type: 'runbook'
title: 'config-store runbook: Lost etcd quorum'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'config-store'
---

# config-store runbook: Lost etcd quorum

## Symptom

Writes are rejected and the leader gauge reads zero.

## Diagnosis

Count healthy members; quorum needs 3 of 5.

## Fix

Restore the newest snapshot onto a fresh member and rejoin the rest one at a time.
