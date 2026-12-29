---
doc_id: 'SVC-rate-limiter'
type: 'service'
title: 'rate-limiter service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'rate-limiter'
---

# rate-limiter service description

## Overview

rate-limiter is a token-bucket quota service that decides whether a client may proceed. Buckets refill every 250 milliseconds and the service fails open when Redis is unreachable.

## Dependencies

rate-limiter calls config-store to read quota definitions.

## Technology

rate-limiter is written in Rust. Primary datastore: Redis.
