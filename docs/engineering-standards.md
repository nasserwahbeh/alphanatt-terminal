# Engineering standards

The rules this repository is written to. Anything a tool can check, a tool checks: Prettier, ESLint (`packages/eslint`), `tsc`, Vitest and CI. The rest is for review.

## Structure

- One pnpm workspace, one lockfile, Turbo for every cross-package task. Shared versions are pinned in the `catalog:` of `pnpm-workspace.yaml`.
- `services/` holds long-running processes, `packages/` holds cross-cutting infrastructure only. Domain types never move into a package.
- A service owns its data and its contract. Others use its generated client.
- Source is TypeScript. Scripts and configuration too. JavaScript is a build output.
- Cross-directory imports use the `~/` alias, cross-package imports the package name.
- Every TypeScript project extends `tsconfig.base.json` with all strict flags on.

## Naming

- Files are `kebab-case`, values and functions `camelCase`, types and components `PascalCase`, module constants `SCREAMING_SNAKE_CASE`.
- Functions start with a verb, booleans with `is`, `has`, `can` or `should`, collections are plural.
- Name a component after what is on screen, not how it is wired.
- Banned as identifiers: `data`, `info`, `tmp`, `flag`, `obj`, `handle`, `run`, `manager`, `helper`, `utils`.
- When wrapping a library, keep its vocabulary.

## Code

- Four spaces, semicolons, braces on every branch, a blank line between logical blocks.
- Guard clauses first, the happy path unindented.
- Constants, then types, then functions, then exports. No constant below its first use.
- Build values with an expression or a fold. Mutable accumulators are for measured numeric loops.
- Narrow with a type guard instead of casting. `as unknown as` does not ship.
- Comments explain a decision the code cannot. Exported symbols that need explaining get a doc comment.
- Extract on the third repetition, not the second. One way to do a thing: no near-duplicate variants.

## Frontend

- Loaders fetch. `useEffect` never does. TanStack Query covers data that refreshes or pages on the client.
- The current page stays on screen until the next one is ready. Only the root shows navigation progress. A slow slot streams behind its own skeleton in the route that owns it.
- State that changes what a page shows lives in the URL.
- One Zod schema validates a form on both sides.
- Every route exports an `ErrorBoundary`. Every list and panel has loading, empty and error states.
- Two token tiers in `app/root.css`: primitives, then semantic tokens. Components use semantic tokens only.
- Spacing comes from the 4 px scale and from `gap`. Sections are grids, single rows of items are flex.
- Behavioural components come from Radix. Icons come from lucide.
- Text contrast is at least 4.5:1, control boundaries and focus rings 3:1. Everything works from the keyboard.
- Motion animates `transform` and `opacity`, stays under 200 ms for feedback, can be interrupted, and respects reduced motion.
- A route ships at most 200 kB of compressed JavaScript.

## Charts

- Choose the form from the question, then the colour from the job: sequential for magnitude, diverging around a neutral midpoint for polarity, fixed order for identity.
- One scale per pane.
- Everything readable by hovering is also readable without it.
- State the source, the method and the limits next to the chart. Never plot invented values.

## Backend

- HTTP is REST with OpenAPI 3.1. Errors are RFC 9457 problem details with honest status codes.
- Validate once, at the boundary: requests, environment, venue responses.
- Every external call has a timeout. Retries back off and are bounded.
- A `catch` rethrows, maps to a reply, or records the failure. It never only logs.
- No state in process memory that a second replica would need.
- SIGTERM stops intake, drains, closes the pool, exits 0.

## Data

- Parameterised queries only. No `sql.raw`.
- Migrations are forward-only, idempotent, and tracked per service.
- Pools are capped and `statement_timeout` is set in the startup packet.
- Unbounded lists use opaque cursors.

## Operations and security

- Logs are JSON with `timestamp`, `level`, `service`, `event` and `request_id`. No `console` in services.
- Every service answers `/livez`, `/readyz` and `/version`.
- Secrets live in the platform's variable store, never in the repository or an image.
- Responses carry HSTS, a nonce-based CSP, `nosniff`, a referrer policy and a deny-by-default permissions policy.
- Containers run as a non-root user and work with a read-only root and no capabilities.

## Process

- Short-lived branches off `main`, merged through a green pull request.
- Open what you changed in a browser before asking for review.
- Decisions that are expensive to reverse get a record in `docs/adrs`.
