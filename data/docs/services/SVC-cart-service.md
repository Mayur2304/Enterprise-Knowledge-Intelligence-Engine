---
doc_id: 'SVC-cart-service'
type: 'service'
title: 'cart-service service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'cart-service'
---

# cart-service service description

## Overview

cart-service is the basket service used by web and mobile. A basket holds no more than 120 distinct items.

## Dependencies

cart-service calls session-store to persist baskets and pricing-engine to show current prices.

## Technology

cart-service is written in Kotlin. Primary datastore: none (state lives in sessions).
