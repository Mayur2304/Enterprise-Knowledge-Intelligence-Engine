---
doc_id: 'RB-auth-service-1'
type: 'runbook'
title: 'auth-service runbook: Login latency spike'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'auth-service'
---

# auth-service runbook: Login latency spike

## Symptom

Sign-in takes longer than 2 seconds.

## Diagnosis

Check the password hashing thread pool and database connection waits.

## Fix

Scale out to 12 replicas and lower the pool wait to 200 milliseconds.
