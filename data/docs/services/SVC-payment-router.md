---
doc_id: 'SVC-payment-router'
type: 'service'
title: 'payment-router service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'payment-router'
---

# payment-router service description

## Overview

payment-router is the service that picks a card processor and submits the charge. It switches processor after 3 consecutive declines caused by timeouts.

## Dependencies

payment-router calls ledger-core to book each charge and fraud-screen to score a payment before submitting it.

## Technology

payment-router is written in Java. Primary datastore: PostgreSQL.
