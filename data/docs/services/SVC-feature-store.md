---
doc_id: 'SVC-feature-store'
type: 'service'
title: 'feature-store service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'feature-store'
---

# feature-store service description

## Overview

feature-store is the online store of machine learning features. Reads are served in under 12 milliseconds at the 99th percentile.

## Dependencies

feature-store calls event-bus to compute features from behavioural events.

## Technology

feature-store is written in Python. Primary datastore: Cassandra.
