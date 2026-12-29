---
doc_id: 'POL-release-approval'
type: 'policy'
title: 'Release approval policy'
access: 'public'
version: 1
updated: '2025-12-16'
---

# Release approval policy

## Normal releases

A release needs approval from the release approver of the team that owns the service being released.

## Releases with an affected dependency

If a direct dependency of the service has an open incident of severity 1 or 2, the release also needs approval from the release approver of the team that owns the affected dependency. The approval is recorded in the change ticket.

## Freeze periods

No releases are allowed from 20 December to 2 January except for security fixes.
