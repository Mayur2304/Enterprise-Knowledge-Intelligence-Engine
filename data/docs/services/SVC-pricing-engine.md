---
doc_id: 'SVC-pricing-engine'
type: 'service'
title: 'pricing-engine service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'pricing-engine'
---

# pricing-engine service description

## Overview

pricing-engine is the service that computes the price a shopper sees. Price quotes are guaranteed for 10 minutes.

## Dependencies

pricing-engine calls feature-store to read demand signals and config-store to load margin guardrails.

## Technology

pricing-engine is written in Scala. Primary datastore: PostgreSQL.
