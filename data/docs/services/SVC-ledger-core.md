---
doc_id: 'SVC-ledger-core'
type: 'service'
title: 'ledger-core service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'ledger-core'
---

# ledger-core service description

## Overview

ledger-core is the double-entry bookkeeping system for all money movement. Books are closed daily at 23:00 UTC and entries can never be edited, only reversed.

## Dependencies

ledger-core calls event-bus to publish posted entries.

## Technology

ledger-core is written in Java. Primary datastore: CockroachDB.
