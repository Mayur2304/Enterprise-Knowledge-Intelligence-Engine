---
doc_id: 'RB-inventory-service-2'
type: 'runbook'
title: 'inventory-service runbook: Reservations not released'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'inventory-service'
---

# inventory-service runbook: Reservations not released

## Symptom

Available stock keeps shrinking although sales are flat.

## Diagnosis

Check that the reservation expiry worker is alive.

## Fix

Restart the expiry worker and run the release backfill.
