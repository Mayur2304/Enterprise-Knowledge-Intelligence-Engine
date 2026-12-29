---
doc_id: 'SVC-ranking-model'
type: 'service'
title: 'ranking-model service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'ranking-model'
---

# ranking-model service description

## Overview

ranking-model is the learning-to-rank model server. A new model is trained every Sunday and promoted only if offline NDCG improves.

## Dependencies

ranking-model calls feature-store to read shopper and item features.

## Technology

ranking-model is written in Python. Primary datastore: none (model artefacts on disk).
