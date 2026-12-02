# 1. One TypeScript monorepo

Date: 2026-12-01. Status: accepted.

## Context

The terminal was a Python API, a Next.js site and Python crons that committed CSV files and a 36 MB SQLite database to the repository. Three copies of the same constants and clients drifted apart, types stopped at the HTTP boundary, and every data refresh redeployed the site.

## Decision

Rebuild as one pnpm and Turbo monorepo in TypeScript. React Router 7 in framework mode renders the site. Hono serves the market API. Postgres holds all state.

## Consequences

A change to the API contract fails the site's type check in the same commit. The numerical code gives up NumPy; the models are small enough that typed arrays compute them in milliseconds. The history of the old stack stays in Git.
