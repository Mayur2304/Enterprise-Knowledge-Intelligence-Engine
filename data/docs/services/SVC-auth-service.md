---
doc_id: 'SVC-auth-service'
type: 'service'
title: 'auth-service service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'auth-service'
---

# auth-service service description

## Overview

auth-service is the sign-in service that issues and validates access tokens. Access tokens live for 15 minutes and refresh tokens for 14 days.

## Dependencies

auth-service calls session-store to look up active sessions and user-directory to fetch account status and roles.

## Technology

auth-service is written in Java. Primary datastore: PostgreSQL.
