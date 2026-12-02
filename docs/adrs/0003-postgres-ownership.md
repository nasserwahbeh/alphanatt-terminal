# 3. One Postgres, one schema per service

Date: 2026-12-01. Status: accepted.

## Context

State was spread over CSV files, two SQLite databases, a spreadsheet and a hosted Postgres for accounts.

## Decision

Run one Postgres server. `services/market` owns the schema `market`, `services/web` owns `auth`. Each has its own migrations and bookkeeping table and never reads the other's tables.

Candles are stored at one hour and one day and aggregated in SQL. Model outputs are stored as versioned documents the worker recomputes. Jobs take an advisory lock, so a second worker is safe.

## Consequences

One server is cheap to operate and back up. Splitting a service onto its own server later is a connection string and a dump of one schema.
