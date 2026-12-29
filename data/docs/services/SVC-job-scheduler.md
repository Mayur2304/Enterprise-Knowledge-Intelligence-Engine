---
doc_id: 'SVC-job-scheduler'
type: 'service'
title: 'job-scheduler service description'
access: 'public'
version: 1
updated: '2025-12-16'
service: 'job-scheduler'
---

# job-scheduler service description

## Overview

job-scheduler is the cron replacement that launches batch jobs across the fleet. At most 400 jobs run concurrently and a missed run is retried once.

## Dependencies

job-scheduler calls config-store to load job definitions.

## Technology

job-scheduler is written in Go. Primary datastore: PostgreSQL.
