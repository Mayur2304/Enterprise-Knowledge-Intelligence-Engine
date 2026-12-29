---
doc_id: 'SVC-inventory-service'
type: 'service'
title: 'inventory-service service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'inventory-service'
---

# inventory-service service description

## Overview

inventory-service is the count of sellable stock in every warehouse. A stock reservation is released automatically after 20 minutes.

## Dependencies

inventory-service calls event-bus to receive warehouse stock movements.

## Technology

inventory-service is written in Go. Primary datastore: PostgreSQL.
