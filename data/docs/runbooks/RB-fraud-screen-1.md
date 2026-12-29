---
doc_id: 'RB-fraud-screen-1'
type: 'runbook'
title: 'fraud-screen runbook: Too many payments held'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'fraud-screen'
---

# fraud-screen runbook: Too many payments held

## Symptom

The manual review queue exceeds 500 items.

## Diagnosis

Check for drift in the score distribution since the last model release.

## Fix

Roll back to the previous model and release holds older than 4 hours.
