---
doc_id: 'SVC-api-gateway'
type: 'service'
title: 'api-gateway service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'api-gateway'
---

# api-gateway service description

## Overview

api-gateway is the single public entry point; it terminates TLS and routes requests to internal services. It runs in three regions and sheds load once a region passes 18,000 requests per second.

## Dependencies

api-gateway calls auth-service to validate the bearer token on each request and rate-limiter to enforce per-client quotas.

## Technology

api-gateway is written in Go. Primary datastore: none (stateless).
