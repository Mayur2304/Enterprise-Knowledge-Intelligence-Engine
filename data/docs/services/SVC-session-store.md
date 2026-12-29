---
doc_id: 'SVC-session-store'
type: 'service'
title: 'session-store service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'session-store'
---

# session-store service description

## Overview

session-store is a low-latency key-value service holding login and basket sessions. Entries expire after 45 minutes of inactivity and are replicated to two zones.

## Dependencies

session-store has no runtime dependencies on other internal services.

## Technology

session-store is written in Rust. Primary datastore: Redis Cluster.
