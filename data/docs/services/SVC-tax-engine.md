---
doc_id: 'SVC-tax-engine'
type: 'service'
title: 'tax-engine service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'tax-engine'
---

# tax-engine service description

## Overview

tax-engine is the calculator for sales tax and VAT across 41 jurisdictions. Rate tables are refreshed on the first day of each month.

## Dependencies

tax-engine calls config-store to load jurisdiction rules.

## Technology

tax-engine is written in Scala. Primary datastore: PostgreSQL.
