---
doc_id: 'SVC-user-directory'
type: 'service'
title: 'user-directory service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'user-directory'
---

# user-directory service description

## Overview

user-directory is the system of record for customer and employee profiles. Profile changes are visible to readers within 5 seconds.

## Dependencies

user-directory calls audit-log to record every profile change.

## Technology

user-directory is written in Java. Primary datastore: PostgreSQL.
