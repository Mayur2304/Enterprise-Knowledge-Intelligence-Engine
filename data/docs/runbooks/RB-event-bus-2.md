---
doc_id: 'RB-event-bus-2'
type: 'runbook'
title: 'event-bus runbook: Broker disk full'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'event-bus'
---

# event-bus runbook: Broker disk full

## Symptom

A broker stops accepting writes.

## Diagnosis

Find the topic with the fastest growth.

## Fix

Shorten retention on that topic to 24 hours and expand the volume.
