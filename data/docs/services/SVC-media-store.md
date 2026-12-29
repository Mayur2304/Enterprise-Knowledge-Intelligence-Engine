---
doc_id: 'SVC-media-store'
type: 'service'
title: 'media-store service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'media-store'
---

# media-store service description

## Overview

media-store is the blob store for product photos, banners and message images. Originals are kept for 7 years and resized variants for 90 days.

## Dependencies

media-store has no runtime dependencies on other internal services.

## Technology

media-store is written in Go. Primary datastore: S3-compatible object storage.
