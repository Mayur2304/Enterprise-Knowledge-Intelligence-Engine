---
doc_id: 'SVC-search-api'
type: 'service'
title: 'search-api service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'search-api'
---

# search-api service description

## Overview

search-api is the text search endpoint behind the storefront search box. The search index is rebuilt every 6 hours and patched continuously in between.

## Dependencies

search-api calls product-catalog to index products and ranking-model to order results by relevance.

## Technology

search-api is written in Python. Primary datastore: OpenSearch.
