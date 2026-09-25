# Agent guidance for metis

Canonical source of truth for AI coding agents working in this repo. [ALIASES: `CLAUDE.md` and `.github/copilot-instructions.md` are symlinks to this file.]

## Core philosophy

- Challenge ambiguous, overly complex, or risky requests; suggest a better alternative. Don't follow blindly.
- Maintainability first; KISS & YAGNI — no unrequested functionality; consistency over novelty.
- Self-documenting code, type hints everywhere, comments only for non-obvious _why_.

## Stack

- **Backend**: Django 6 + DRF, Python 3.14, uv.
- **Frontend**: Vue 3 + Quasar + Pinia + Inertia + Vite + TypeScript, yarn 4 — source in `vue/src`, tooling (`package.json`, `vite.config.ts`, `eslint.config.js`, `.prettierrc`) at repo root.
- **Jobs / DB / Storage**: huey (`metis/tasks/`) — Redis-backed in production, `immediate: True` in dev/test; MySQL in production, SQLite in dev/tests; S3 via django-storages (UGent endpoint, `metis.services.s3.S3Storage`).

## Commands

All backend commands `./run <cmd>` — loads `.env`, invokes `uv run`. Never call `uv` / `pytest` / `python manage.py` directly. Frontend commands use `yarn` directly from repo root, not `./run`.

## Commit conventions

Conventional Commits: `type(scope): description` — imperative, lowercase, no trailing period, no attribution trailers. Types: `feat` / `fix` / `docs` / `refactor` / `test` / `chore` / `perf`. Breaking: `feat!:` or `BREAKING CHANGE:` footer. Never vague (`wip`, `update`).

## Git workflow

- Branch from `main` only; `type/short-description` kebab-case.
- PR early (drafts fine); PR title becomes the squash-merge commit — conventional format. One PR per logical change.

## Specs

`openspec/specs/` is the source of truth for behaviour; spec-driven changes via OpenSpec (`openspec/changes/`).

---

# Python

- PEP 8. Type hints on all signatures.
- Docstrings required on public functions, methods, modules. reST (Sphinx); no type info (signatures carry it); `:param` / `:returns` / `:raises` end with period.

Tests: `./run pytest` (coverage on by default via `pyproject.toml` addopts).

## Testing (pytest)

- All new code needs tests. Tests in `tests/`, never inline (no `tests.py` in packages).
- Factories (factory-boy) in `tests/_factories/`, fixtures in `tests/_fixtures/` + `tests/conftest.py` — reuse, don't redefine.
- Mock/guard anything touching the filesystem or external services; never hit the production DB or live APIs.

### Test-review workflow

When asked to review / audit / add tests:

1. Read tests first; fix weak assertions before running.
2. Run adjusted suite — failure after adjustment means real bug.
3. Fix production code; never weaken test to force green.

## Ruff

Lint + format via Ruff (config in `pyproject.toml`). No inline-ignores without justification comment. `./run ruff format . && ./run ruff check metis` before commit; CI enforces clean tree.

---

# Django

- Fat models, thin views; business logic in models/managers, cross-model orchestration in `metis/services/`.
- `select_related` / `prefetch_related` against N+1; `values()` / `values_list()` when a few columns suffice.
- Raw SQL only if the ORM genuinely can't express the query; then parameterised, never string interpolation.

## Migrations

- Never edit a shipped migration — always `./run python manage.py makemigrations <app>` for a new one.
- Data migrations in their own file, reversible where possible.

## API (DRF)

- Public endpoints under `/api/v1/` (URL-prefix versioning, `NamespaceVersioning`). ISO 8601 UTC dates, ISO 3166-1 alpha-2 country codes; errors `{"detail": "..."}`.
- OpenAPI schema at `/api/openapi.yaml` (`get_schema_view`).
- Every viewset registered in `metis/api/routers.py` (custom `Router`: `NestedRouterMixin` + `DefaultRouter`) with explicit `basename`; `.register(...).register(...)` chain + `parents_query_lookups` for nested resources.
- Serializers in `metis/api/serializers/`, permissions in `metis/api/permissions/` (per-resource modules), views in `metis/api/views/` grouped by domain.

Commands: `./run server` (runserver), `./run huey` (worker), `./run python manage.py migrate`.

## Testing (Django-specific)

- Markers: `api`, `site`, `unit`. `DJANGO_SETTINGS_MODULE = metis.settings.test` (set in `pyproject.toml`).
- File suffixes: `_permissions.py` (access by role), `_api.py` (API behaviour), `_serializers.py` (serializer behaviour), `_validation.py` (business-rule validation), no suffix (model/service/mixed).

### Permission tests (inheritance pattern)

`TestForAnonymous` defines `expected_status_codes` dict + endpoint tests; `TestForAuthenticated` subclasses it, `api_client.force_authenticate(...)` in autouse fixture; role classes (`TestForOwner`, `TestForManager`, `TestForStaff`) subclass further and override status codes only.

---

# TypeScript

- TS mandatory, no plain JS. No `any` without a justification comment; `unknown` + type guards for untrusted input.
- Never relax `tsconfig.json` flags to silence an error — fix the code.
- `interface` for extensible object shapes, `type` for unions / mapped types.
- Prettier (`.prettierrc`) + ESLint flat config (`eslint.config.js`) at repo root.

## Testing (vitest)

- All new code needs tests, in `__tests__/<Name>.test.ts` next to the module. Never inline.
- Mock external APIs / HTTP / Inertia router / Quasar plugins; never hit the backend or live services from unit tests.
- Test behaviour + boundaries, not functions + mocks; public API of modules, not internals; assume libraries work as advertised — test our reaction to their success/failure; never spy on internal method calls.

---

# Vue

- `<script setup lang="ts">` mandatory; no Options API, no `defineComponent({})` unless a feature requires it.
- Block order: `<style scoped>` → `<template>` → `<script setup lang="ts">`. `PascalCase.vue` components, `useSomething.ts` composables.
- Pinia only for state. Quasar components + utility classes (`q-pa-md`, `row`, `col`) over native HTML / custom CSS.
- Inertia: Django renders the right page component and provides props.
- `shallowRef` for API responses; replace `.value` wholesale, don't mutate nested fields. Expose composable state via `readonly()`.
- Complex logic out of `<script setup>`: pure functions in `vue/src/utils/` (no Vue imports), stateful logic in `vue/src/composables/`.
- No API-calling logic in components — Pinia store or composable. No backend Python types in the frontend — TS types in `vue/src/types/`.

Commands: `corepack enable` once, then `yarn <script>` from `package.json`.

## Testing (Vue-specific)

- Components: `@vue/test-utils` + happy-dom. Composables: call directly, assert on returned refs — no mounting needed.

---

# Error monitoring (Sentry)

You have access to the Sentry MCP server. Use it to investigate errors proactively while debugging issues.

- **`regionUrl`**: https://de.sentry.io
- **`organizationSlug`**: ea06
- **`projectSlugOrId`**: metis-backend ← backend (Django) service
- **`projectSlugOrId`**: metis-frontend ← Vue/TS app

When resolving issues, prefer **`resolvedInNextRelease`** over `resolved` — the fix ships with the next deployment rather than already live.

### Bug fix workflow

A Sentry issue reveals a bug not covered by an existing test — add a regression test before / alongside the fix:

1. Reproduce first: write a failing test against the current code, confirming the root cause is isolated.
2. Fix the code: make the test pass.
3. Verify no related paths are left uncovered.

Never close a Sentry bug without a corresponding regression test.
