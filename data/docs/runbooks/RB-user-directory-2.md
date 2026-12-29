---
doc_id: 'RB-user-directory-2'
type: 'runbook'
title: 'user-directory runbook: Duplicate accounts'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'user-directory'
---

# user-directory runbook: Duplicate accounts

## Symptom

One person ends up with two profiles.

## Diagnosis

Match on verified email and phone number.

## Fix

Merge with the account-merge tool, keeping the older identifier.
