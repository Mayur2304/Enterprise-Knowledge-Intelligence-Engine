---
doc_id: 'SVC-checkout-api'
type: 'service'
title: 'checkout-api service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'checkout-api'
---

# checkout-api service description

## Overview

checkout-api is the orchestrator that turns a basket into a paid order. An order attempt is abandoned if it does not complete within 8 seconds.

## Dependencies

checkout-api calls cart-service to load the basket, payment-router to take payment, inventory-service to reserve stock and tax-engine to work out sales tax.

## Technology

checkout-api is written in Kotlin. Primary datastore: PostgreSQL.
