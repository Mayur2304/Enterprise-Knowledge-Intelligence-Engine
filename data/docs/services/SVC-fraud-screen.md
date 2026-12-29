---
doc_id: 'SVC-fraud-screen'
type: 'service'
title: 'fraud-screen service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'fraud-screen'
---

# fraud-screen service description

## Overview

fraud-screen is the real-time risk scorer for payments. Payments scoring above 0.87 are held for manual review.

## Dependencies

fraud-screen calls feature-store to read customer behaviour features.

## Technology

fraud-screen is written in Python. Primary datastore: Redis.
