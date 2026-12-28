#!/usr/bin/env bash
# On-call only: opens the production database.
exec psql "$PRODUCTION_DATABASE_URL" "$@"
