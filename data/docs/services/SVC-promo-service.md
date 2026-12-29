---
doc_id: 'SVC-promo-service'
type: 'service'
title: 'promo-service service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'promo-service'
---

# promo-service service description

## Overview

promo-service is the coupon and campaign manager. A single order can combine at most 2 coupons.

## Dependencies

promo-service calls pricing-engine to apply discounts and notification-hub to announce campaigns.

## Technology

promo-service is written in Python. Primary datastore: PostgreSQL.
