---
doc_id: 'SVC-notification-hub'
type: 'service'
title: 'notification-hub service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'notification-hub'
---

# notification-hub service description

## Overview

notification-hub is the dispatcher for customer email, SMS and push. Marketing sends pause between 21:00 and 08:00 in the recipient's local time.

## Dependencies

notification-hub calls template-renderer to build message bodies, event-bus to react to order events and user-directory to look up contact details.

## Technology

notification-hub is written in Node.js. Primary datastore: PostgreSQL.
