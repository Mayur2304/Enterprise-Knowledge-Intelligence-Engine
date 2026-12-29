---
doc_id: 'RB-ranking-model-1'
type: 'runbook'
title: 'ranking-model runbook: Poor result ordering'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'ranking-model'
---

# ranking-model runbook: Poor result ordering

## Symptom

Click-through drops after a model promotion.

## Diagnosis

Compare online NDCG between the current and previous model.

## Fix

Demote the new model; the previous one stays warm for 48 hours.
