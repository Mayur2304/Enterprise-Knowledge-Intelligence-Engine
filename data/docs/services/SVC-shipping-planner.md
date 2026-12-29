---
doc_id: 'SVC-shipping-planner'
type: 'service'
title: 'shipping-planner service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'shipping-planner'
---

# shipping-planner service description

## Overview

shipping-planner is the planner that chooses a carrier and quotes a delivery date. It compares 9 carriers and re-plans parcels every two hours.

## Dependencies

shipping-planner calls inventory-service to find which warehouse holds the goods and address-verifier to check the destination.

## Technology

shipping-planner is written in Go. Primary datastore: PostgreSQL.
