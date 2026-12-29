---
doc_id: 'SVC-product-catalog'
type: 'service'
title: 'product-catalog service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'product-catalog'
---

# product-catalog service description

## Overview

product-catalog is the record of every sellable product, its attributes and its variants. A full export is published nightly at 02:30 UTC.

## Dependencies

product-catalog calls media-store to serve product photos.

## Technology

product-catalog is written in Kotlin. Primary datastore: MongoDB.
