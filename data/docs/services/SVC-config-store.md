---
doc_id: 'SVC-config-store'
type: 'service'
title: 'config-store service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'config-store'
---

# config-store service description

## Overview

config-store is the versioned store for runtime configuration and feature flags. Clients keep a local snapshot that remains valid for 30 minutes without contact.

## Dependencies

config-store has no runtime dependencies on other internal services.

## Technology

config-store is written in Go. Primary datastore: etcd.
