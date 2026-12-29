---
doc_id: 'SVC-event-bus'
type: 'service'
title: 'event-bus service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'event-bus'
---

# event-bus service description

## Overview

event-bus is the company-wide publish and subscribe backbone. Messages are retained for 72 hours across 5 brokers.

## Dependencies

event-bus has no runtime dependencies on other internal services.

## Technology

event-bus is written in Java. Primary datastore: Kafka.
