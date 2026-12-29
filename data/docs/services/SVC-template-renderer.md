---
doc_id: 'SVC-template-renderer'
type: 'service'
title: 'template-renderer service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'template-renderer'
---

# template-renderer service description

## Overview

template-renderer is the renderer that merges data into message layouts. Rendering is capped at 2 megabytes per message.

## Dependencies

template-renderer calls media-store to embed images.

## Technology

template-renderer is written in Node.js. Primary datastore: Git-backed templates.
