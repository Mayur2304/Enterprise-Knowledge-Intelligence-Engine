---
doc_id: 'RB-session-store-2'
type: 'runbook'
title: 'session-store runbook: Split-brain between zones'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'session-store'
---

# session-store runbook: Split-brain between zones

## Symptom

Two nodes both claim to be primary for a slot range.

## Diagnosis

Compare the configuration epoch of both nodes.

## Fix

Force the node with the lower epoch to become a replica.
