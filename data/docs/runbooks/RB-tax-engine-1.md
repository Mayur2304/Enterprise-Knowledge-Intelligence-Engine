---
doc_id: 'RB-tax-engine-1'
type: 'runbook'
title: 'tax-engine runbook: Wrong tax rate'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'tax-engine'
---

# tax-engine runbook: Wrong tax rate

## Symptom

A region is charged an outdated rate.

## Diagnosis

Compare the active rate table version with the published one.

## Fix

Import the correct table and recompute orders from the last 24 hours.
