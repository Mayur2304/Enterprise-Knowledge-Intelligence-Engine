---
doc_id: 'SVC-audit-log'
type: 'service'
title: 'audit-log service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'audit-log'
---

# audit-log service description

## Overview

audit-log is the append-only trail of security-relevant actions. Records are immutable and retained for 400 days.

## Dependencies

audit-log calls event-bus to receive audit events asynchronously.

## Technology

audit-log is written in Java. Primary datastore: ClickHouse.
