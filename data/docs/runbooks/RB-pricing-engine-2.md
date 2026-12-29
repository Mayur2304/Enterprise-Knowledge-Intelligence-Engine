---
doc_id: 'RB-pricing-engine-2'
type: 'runbook'
title: 'pricing-engine runbook: Slow price quotes'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'pricing-engine'
---

# pricing-engine runbook: Slow price quotes

## Symptom

Quotes take longer than 300 milliseconds.

## Diagnosis

Profile demand signal lookups.

## Fix

Serve cached demand signals for up to 15 minutes.
