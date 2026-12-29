---
doc_id: 'RB-event-bus-1'
type: 'runbook'
title: 'event-bus runbook: Consumer lag'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'event-bus'
---

# event-bus runbook: Consumer lag

## Symptom

Subscribers fall minutes behind publishers.

## Diagnosis

Identify partitions with a single hot key.

## Fix

Add partitions and rebalance; never delete the consumer group.
