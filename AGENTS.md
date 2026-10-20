# Agent guidance for metis

Canonical source of truth for AI coding agents in this repo. `CLAUDE.md` and `.github/copilot-instructions.md` are symlinks to this file.

## Core philosophy

- Challenge ambiguous, complex, or risky requests; suggest better alternative. Don't follow blindly.
- Maintainability first; KISS & YAGNI; consistency over novelty; self-documenting code, type hints everywhere, comments only for non-obvious _why_.

## Stack

- **Backend**: Django 6 + DRF, Python 3.14, managed with `uv`.
- **Frontend**: Vue 3 + Quasar + Pinia + Inertia.js + Vite + TypeScript, yarn 4 — source in `vue/src`, package.json / tooling at repo root.
- **Jobs**: huey (`metis/tasks/`) — Redis-backed in production, `immediate: True` in dev/test.
- **DB**: MySQL in production, SQLite in dev/tests.
- **Storage**: S3 via django-storages (`metis.services.s3.S3Storage`, UGent endpoint).
- **Observability**: Sentry (backend + frontend).

## Commands

All backend commands via `./run` (loads `.env`, invokes `uv run`). Never call `uv` / `pytest` / `python manage.py` directly. Frontend via `yarn` directly from repo root (`corepack enable` once), never through `./run`.

## Commit conventions

Conventional Commits: `type(scope): description` — imperative, lowercase, no trailing period, one line, no attribution trailers. Types: `feat` / `fix` / `docs` / `refactor` / `test` / `chore` / `perf`. Breaking: `feat!:` / `BREAKING CHANGE:` footer. Never vague (`wip`, `update`).

## Git workflow

- Branch + PR for sensitive areas — auth / login / sessions, permissions / access control, serializers / API schemas, payments / billing, security settings / secrets handling, CI workflows (`.github/workflows/`) — or when in doubt. Decide before the first commit; a direct-to-`main` change that grows into a sensitive area moves to a branch before committing.
- Everything else (copy, styling, docs, tests, isolated bug fixes, dependency bumps) may go straight to `main`.
- Branch `type/short-description` from `main`; PR title in Conventional Commits form (becomes the squash commit); one PR per logical change. Never merge your own PR; leave it for review.
- This decides _where_ commits go, not _whether_: commit / push / open PRs only when asked.

## Specs

Shared OpenSpec store `metis-specs` (`openspec context` for path): specs + changes live there, not in this repo. Never copy findings, `B<n>` ids or violation markers from the store into commits, PR text, issues or code comments.

## Python

- PEP 8; type hints on all signatures.
- Docstrings (public functions/methods/modules): reST, Sphinx-compatible, no type info; `:param` / `:returns` / `:raises` end with period.
- `./run ruff format . && ./run ruff check metis` clean before commit (CI enforces); config in `pyproject.toml`; no inline ignores without justification comment.
- All new code needs tests. Tests in `tests/`, never inline; factories (factory-boy) in `tests/_factories/`, fixtures in `tests/_fixtures/` + `tests/conftest.py` — reuse. Suite: `./run pytest` (coverage on by default).
- Markers: `api`, `site`, `unit`. Settings `metis.settings.test`.
- Mock/guard filesystem + external services; never production DB or live APIs.

### Test-review workflow

1. Read tests first; fix weak assertions before running.
2. Run adjusted suite — failure after adjustment = real bug.
3. Fix production code; never weaken a test to force green.

## Django

- Fat models, thin views; business logic in models/managers, cross-model orchestration in `metis/services/`. `select_related` / `prefetch_related` against N+1; `values()` for few columns. Raw SQL only if ORM can't; then parameterised, never string interpolation.
- Never edit shipped migration — new one via `./run python manage.py makemigrations metis`; data migrations in own file, reversible where possible. Drift check: `makemigrations --check metis`.

### API (DRF)

- Public endpoints under `/api/v1/` (URL-prefix versioning). OpenAPI schema at `/api/openapi.yaml` — update on endpoint changes.
- Router `metis/api/routers.py` (custom nested router); every viewset registered there, explicit `basename`; nested resources via `.register(...).register(...)` chain + `parents_query_lookups`. Serializers / permissions / views in `metis/api/serializers/` / `permissions/` / `views/`.
- JSON, ISO 8601 UTC, ISO 3166-1 alpha-2 country codes; errors `{"detail": "..."}`.

### Test patterns

- Suffixes: `_permissions.py` (roles), `_api.py` (API behaviour), `_serializers.py` (serializers), `_validation.py` (business rules); no suffix = model/service.
- Permission tests via inheritance: `TestForAnonymous` defines full `expected_status_codes` + endpoint tests; `TestForAuthenticated` subclasses it, `api_client.force_authenticate(...)` in autouse fixture; role classes (`TestForOwner`, `TestForManager`, `TestForStaff`) override status codes only.
- Naming: `TestJobCreate` behaviour, `TestJobSerializer` serializers.

## TypeScript

- TS mandatory, no plain JS; no `any` without justification comment; `unknown` + type guards for untrusted input; `strict`; never relax flags — fix code.
- Prettier + ESLint flat config (`.prettierrc`, `eslint.config.js`); editor defaults `.editorconfig`.
- All new code needs tests, in `__tests__/<Name>.test.ts` next to module (matches vitest `include`); mock external APIs / HTTP / Inertia router / Quasar plugins, never hit backend. Test behaviour + boundaries, public API not internals. Coverage `@vitest/coverage-v8`; config `vite.config.ts`.

## Vue

- `<script setup lang="ts">` mandatory; no Options API, no `defineComponent({})` unless feature requires it.
- Block order: `<style scoped>` → `<template>` → `<script setup lang="ts">`. `PascalCase.vue` components, `useSomething.ts` composables.
- Pinia only for state. Quasar components + utility classes (`q-pa-md`, `row`, `col`) over native HTML / custom CSS.
- Server glue: Inertia.js (`inertia-django`) — Django renders the page component and provides props. Vite entries auto-discovered from `vue/src/apps/*/main.ts`.
- `shallowRef` for API data, replace `.value` wholesale; `readonly()` for composable output. Complex logic out of `<script setup>`: pure functions `vue/src/utils/` (no Vue imports), stateful `vue/src/composables/`.
- No API-calling logic in components — Pinia store or composable. No backend Python types — TS types in `vue/src/types/`.
- Components: `@vue/test-utils` + happy-dom. Composables: call directly, assert returned refs.

## Error monitoring (Sentry)

Use the Sentry MCP server to investigate errors proactively when debugging.

- **`regionUrl`**: `https://de.sentry.io`
- **`organizationSlug`**: `ea06`
- **`projectSlugOrId`**: `metis-backend` (backend service), `metis-frontend` (Vue app)

Prefer **`resolvedInNextRelease`** over `resolved` — fix ships with next deployment.

### Bug fix workflow

Sentry issue reveals a bug not covered by an existing test — add regression test before/alongside the fix:

1. Reproduce first: failing test against current code, confirming root cause.
2. Fix code to pass.
3. Verify no related paths left uncovered.

Never close a Sentry bug without a corresponding regression test.
