# Agent guidance for metis

This file is the canonical source of truth for AI coding agents working in this repo.
[Aliases: `CLAUDE.md` and `.github/copilot-instructions.md` are symlinks to this file.]

## Core philosophy

- **Proactive collaboration**: do not blindly follow instructions. If a request is ambiguous, overly complex, or risky, challenge it and suggest a better alternative.
- **Maintainability first**: prioritise code that is easy to read, understand, and modify.
- **Simplicity (KISS & YAGNI)**: favour the most straightforward solution. Do not add functionality that has not been explicitly requested.
- **Consistency over novelty**: follow existing codebase conventions. Only introduce new patterns when clearly justified.

## Code generation style

- **Self-documenting code**: clear, unabbreviated names. Decompose into single-purpose functions. Use type hints.
- **Strategic commenting**: avoid comments explaining _what_ code does. Only comment _why_ when not obvious.
- **Testability**: write code that is easy to test. Prefer pure functions and clear interfaces.

## Stack

- **Backend**: Django 6 + DRF, Python 3.14, managed with `uv`.
- **Frontend**: Vue 3 + Quasar + Inertia.js + Vite + TypeScript, managed with yarn 4 (see `vue/`).
- **Background jobs**: huey (`metis/tasks/`), Redis-backed in production, `immediate: True` in dev/test.
- **DB**: MySQL in production, SQLite (`dev.db`) in dev/tests (`DJANGO_SETTINGS_MODULE = metis.settings.test`).
- **Storage**: S3 via django-storages + boto3 (UGent S3 endpoint, `metis.services.s3.S3Storage`).
- **Observability**: Sentry SDK (`@sentry/vue` on the frontend).

## Commands

A `./run` wrapper exists at the repo root — it loads `.env` and invokes `uv run`. **All backend commands must be prefixed with `./run`.** Do not call `uv` / `pytest` / `python manage.py` directly.

Frontend commands run via `yarn` directly (the frontend is not run through `./run`). See the Vue section for the command list.

## Commit conventions

Conventional Commits. Short form: `feat: ...`, `fix: ...`, `docs: ...`, `refactor: ...`, `test: ...`, `chore: ...`, `perf: ...`.
Optional scope: `type(scope): description` (e.g. `fix(api): handle missing race id`).
Imperative mood, lowercase, no trailing period.
Breaking change: `feat!: ...` or a `BREAKING CHANGE:` footer.
Never use vague messages like `wip` or `update`.

## Git workflow

- Always branch from `main`. Never branch from another feature branch.
- Branch naming: `type/short-description` in kebab-case (`feat/results-import`, `fix/ranking-tiebreak`, `chore/update-deps`).
- Open a PR as soon as the branch has meaningful work — draft PRs are fine.
- The PR title becomes the squash-merge commit, so write it as a conventional commit.
- One PR per logical change — do not bundle unrelated fixes.

## Testing

Testing conventions are language-specific — see "Testing (pytest)" in the Python section and "Testing (vitest)" in the TypeScript section. Framework-specific patterns (Django markers / permission-inheritance, Vue composables) live in the framework sections.

## Error monitoring (Sentry)

See the Sentry section at the end of this file.

---

# Python

## General

- All code must be PEP 8 compliant.
- All function signatures must use type hints.

## Docstring format (reStructuredText)

- All public functions, methods, and modules **must** have a docstring.
- Format must be reStructuredText (reST) to be compatible with Sphinx.
- Provide clear descriptions for parameters, return values, and any exceptions raised.
- Do not include type information — it is already in the function signature.
- All `:param`, `:returns`, and `:raises` descriptions must end with a period (`.`) for consistency.

```python
def get_user_by_id(user_id: int, is_active: bool = True) -> User | None:
    """Fetch a user from the database by their primary key.

    :param user_id: The primary key of the user to retrieve.
    :param is_active: If True, only search for active users.
    :returns: The User object or None if not found.
    :raises User.DoesNotExist: If no user with the given ID is found.
    """
    # ... function implementation ...
```

## Commands

```
./run pytest --cov=metis --cov-report=term      # full test suite with coverage
./run ruff format .                              # format
./run ruff check metis                           # lint (must be clean before commit)
```

## Testing (pytest)

We test **behaviour**, not functions. We test **boundaries**, not external libraries.

- All new code requires tests.
- Tests live in `tests/`, never inline next to source (no `tests.py` inside package modules).
- Structure tests using the Arrange-Act-Assert (AAA) pattern.
- Use `@pytest.fixture` for setup and `@pytest.mark.parametrize` for testing multiple inputs.
- Fixtures and factories: `tests/_factories/` (factory-boy), `tests/_fixtures/`, `tests/conftest.py`. Reuse them; do not redefine model factories per test.
- Anything touching the filesystem or external services must be guarded/mocked. Never hit the production DB or live APIs in tests.
- Coverage config lives in `pyproject.toml` (`[tool.coverage.*]`).

### Test-review workflow

When asked to review, audit, or add tests to existing code, apply this sequence:

1. **Read the tests first.** Critically evaluate each test: does the assertion actually verify the claimed behaviour, or is it trivially true? Are edge cases and failure paths covered? Are there implicit assumptions that could make the test fragile?
2. **Adjust the tests** to fix any identified weaknesses before running them.
3. **Run the adjusted suite.** A failing test after adjustment is valuable — it reveals a real bug in production code.
4. **Fix the production code** to make failing tests pass — never weaken a test to force it green.

## Ruff

- Ruff handles both linting and formatting. Config lives in `pyproject.toml` (`[tool.ruff]`).
- Selected rule sets (`E`, `F`, `UP`, `B`, `SIM`, `I`, `DJ`), `target-version`, `line-length` (120), and ignores are declared there — do not inline-ignore without a justification comment.
- Run `./run ruff format . && ./run ruff check metis` before committing. CI enforces a clean tree.

---

# Django

## General

- Follow the "Fat Models, Thin Views" principle. Business logic belongs in models or managers; views stay thin. This repo also pushes logic into a `metis/services/` layer — stay consistent with the surrounding code and prefer the `services/` layer for orchestration that spans multiple models or external calls.
- Prefer Class-Based Views / ViewSets over function-based views.
- Use the ORM efficiently. Prevent N+1 with `select_related` (FK / one-to-one) and `prefetch_related` (M2M / reverse). Prefer `values()` / `values_list()` when you only need a few columns.
- Avoid raw SQL unless the ORM genuinely cannot express the query efficiently — and even then, prefer `Manager.raw()` or parameterised queries over string-interpolated SQL.

## Migrations

- Never edit a shipped migration. Always `./run python manage.py makemigrations <app>` to create a new one.
- Data migrations go in their own migration file; keep them reversible where possible.

## API

### Common

- All public endpoints live under `/api/v1/` (current: `v1`). Versioning is by URL prefix (DRF `NamespaceVersioning`), not header.
- Response format: JSON, ISO 8601 UTC dates, ISO 3166-1 alpha-2 country codes. Errors use `{"detail": "..."}`.
- The OpenAPI schema is served at `/api/openapi.yaml` (`get_schema_view`).

### DRF variant

- The custom nested `Router` (subclass of `DefaultRouter`, with `NestedRouterMixin`) is defined in `metis/api/routers.py`; every viewset must be registered there with an explicit `basename`. Use its `.register(...).register(...)` chain for nested resources, passing `parents_query_lookups`.
- Serializers in `metis/api/serializers/`, permissions in `metis/api/permissions/` (per-resource modules: `educations.py`, `places.py`, `projects.py`, `students.py`, plus `base.py`).
- Views/ViewSets in `metis/api/views/`, grouped by domain.

## Commands (Django-specific)

```
./run server                                      # Django dev server (runserver via .env)
./run huey                                        # huey worker
./run python manage.py makemigrations <app>       # new migration
./run python manage.py migrate                    # apply migrations
```

## Testing (Django-specific patterns)

- Backend settings module: `DJANGO_SETTINGS_MODULE = "metis.settings.test"` (already set in `pyproject.toml`).
- Markers (declared in `pyproject.toml`): `@pytest.mark.api`, `@pytest.mark.site`, `@pytest.mark.unit`.

### Test file naming suffixes

Test files are named to indicate what aspect they test:

| Suffix | Purpose | Example |
| --- | --- | --- |
| `_permissions.py` | Permission / access-control tests by user role | `test_jobs_permissions.py` |
| `_api.py` | API behaviour tests (CRUD, response format) | `test_jobs_api.py` |
| `_serializers.py` | Serializer field validation, read/write behaviour | `test_registration_serializers.py` |
| `_validation.py` | Input validation and business-rule tests | `test_coupon_validation.py` |
| (no suffix) | Model tests, service tests, or mixed tests | `test_jobs.py`, `test_payments.py` |

### Permission tests (inheritance pattern)

For HTTP API endpoints, use an inheritance pattern to cover permission levels consistently:

```python
@pytest.mark.api
class TestForAnonymous:
    """Tests for anonymous users."""

    expected_status_codes: dict[str, status] = {
        "list": status.OK,
        "create": status.FORBIDDEN,
        "retrieve": status.OK,
        "update": status.FORBIDDEN,
        "delete": status.FORBIDDEN,
    }

    def test_list(self, api_client, resource):
        response = api_client.get(url)
        assert response.status_code == self.expected_status_codes["list"]


class TestForAuthenticated(TestForAnonymous):
    """Tests for authenticated users (no special permissions)."""

    @pytest.fixture(autouse=True)
    def setup(self, api_client, t_user):
        api_client.force_authenticate(user=t_user)


class TestForOwner(TestForAuthenticated):
    """Tests for resource owners."""

    expected_status_codes = {
        "list": status.OK,
        "create": status.CREATED,
        "retrieve": status.OK,
        "update": status.OK,
        "delete": status.NO_CONTENT,
    }
```

### Test class naming

- **Permission tests**: `TestForAnonymous`, `TestForAuthenticated`, `TestForOwner`, `TestForManager`, `TestForStaff`.
- **Behaviour tests**: `TestJobCreate`, `TestJobUpdate`, `TestCouponValidation`.
- **Serializer tests**: `TestJobSerializer`, `TestRegistrationSerializer`.

---

# TypeScript

## General

- TypeScript is mandatory; no plain JS source.
- All function signatures use explicit types; no `any` without a justification comment explaining why a narrower type is impossible. Prefer `unknown` over `any` when accepting untrusted input; narrow it with type guards.
- Enable `strict` in `tsconfig.json`; do not relax compiler flags to silence a single error — fix the code.
- Prefer `interface` for object shapes that may be extended, `type` for unions and mapped types.

## Style

- Prettier + ESLint: config in `package.json` / `eslint.config.js`.
- **Package manager:** yarn 4 (Berry; `corepack enable` then `yarn`). Run all frontend commands via `yarn` directly — the frontend is not run through `./run`.

## Testing (vitest)

We test **behaviour**, not functions. We test **boundaries**, not external libraries.

- All new code requires tests.
- Tests live in `__tests__/` directories next to the code under test (per the `vite.config.ts` include pattern `**/__tests__/**/*.{test,spec}.ts`). Never inline next to source.
- Structure tests using Arrange-Act-Assert.
- Mock external APIs / HTTP calls — never hit the backend or live services from unit tests.
- Coverage via `@vitest/coverage-v8`; reports to `.coverage_ts/` (config in `vite.config.ts`).

### The "black box" rule

Test the public API of your modules. Do not test private methods or internal implementation details. If you refactor internal code but the output stays the same, tests should not break.

### The "not our code" rule

Assume external libraries work as advertised. Do not write tests to verify library behaviour.

- ❌ Testing the library: asserting that `date-fns(date).format()` returns a string tests `date-fns`, not us.
- ❌ Testing the mock: mocking a function and asserting it returns what you told it to return.
- ✅ Testing integration: asserting that _our_ code handles the library's success/failure correctly.

### Functionality over implementation

Test _what_ the result is, not _how_ we got it. Do not spy on internal method calls.

```typescript
// ❌ BAD: Brittle, tied to implementation
it('should call validateInput then calculateTax', () => {
  const spy1 = vi.spyOn(service, 'validateInput');
  service.processOrder(100);
  expect(spy1).toHaveBeenCalled();
});

// ✅ GOOD: Robust, tests behaviour
it('should return the total price including 20% tax', () => {
  const result = service.processOrder(100);
  expect(result.total).toBe(120);
});
```

### Boundary testing

When using external libraries, mock the **boundary**, not the logic. Test _our reaction_ to external success/failure.

```typescript
// ❌ BAD: Testing if our mock works
it('axios should return data', async () => {
  mockAxios.get.mockResolvedValue({ data: 'foo' });
  const result = await axios.get('/url');
  expect(result.data).toBe('foo');
});

// ✅ GOOD: Testing our error handling
it('should throw CustomLibError when the network fails', async () => {
  mockAxios.get.mockRejectedValue(new Error('Network Error'));
  await expect(myLibrary.fetchData()).rejects.toThrow(CustomLibError);
});
```

## Things to avoid (TypeScript-specific)

- Do not commit `dist/`, `node_modules/`, build artifacts (see `.gitignore`).

---

# Vue

## Stack

- **Vue 3** with the Composition API — `<script setup lang="ts">` is mandatory. No Options API.
- **State management:** Pinia is the only state management library.
- **Component library:** Quasar. Prefer Quasar components (`<q-btn>`) over native HTML; use Quasar utility classes (`q-pa-md`, `row`) instead of custom CSS.
- **Build / dev server:** Vite (entries discovered from `vue/src/apps/*/main.ts`).
- **Server-rendered glue:** Inertia.js — Django renders the right page component and provides props; the Vue frontend follows TypeScript + Vue rules independently.
- **Sentry:** `@sentry/vue` (see the Sentry section below).
- Package manager: yarn 4.

## Reactivity best practices

### Choosing the right ref type

| Type | Use for | Example |
| :--- | :--- | :--- |
| `ref` | Primitives, small objects where deep reactivity is needed | `ref(0)`, `ref({ name: '' })` |
| `shallowRef` | Large arrays, objects from API responses | `shallowRef<User[]>([])` |
| `readonly` | Exposing state that should not be mutated | `readonly(state)` in composables |

### Guidelines

- **API responses:** always use `shallowRef` for data fetched from APIs to avoid the performance cost of deep reactivity.
- **Updating `shallowRef`:** always replace the `.value` entirely — do not mutate nested fields.
- Expose read-only state from composables via `readonly()`; keep the writable ref internal.

## Component structure

- **File order:** `<style scoped>` → `<template>` → `<script setup>` — follow this order to stay consistent with existing components.
- **Naming:** `PascalCase.vue` for components, `useSomething.ts` for composables.
- **Quasar:** prefer Quasar components (`<q-btn>`, `<q-input>`, …) over native HTML. Use Quasar utility classes (`q-pa-md`, `row`, `col`) instead of custom CSS wherever possible.
- **`<script setup lang="ts">`** is mandatory — no Options API, no `defineComponent({})` unless a specific feature requires it.

## Code organisation for testability

- **Pure functions** (`vue/src/utils/`): stateless, no Vue imports. Testable in isolation.
- **Composables** (`vue/src/composables/`): stateful, use Vue reactivity. Tested by calling the composable and asserting on returned refs.
- Do not write complex transformation logic inside `<script setup>`. Extract it to a pure function (utils) or a composable so it can be tested in isolation.

## Commands (Vue-specific)

```
corepack enable        # one-time, enables yarn 4
yarn                   # install deps
yarn dev               # vite dev server (Inertia hot reload)
yarn build             # production build
yarn lint              # eslint
yarn format            # prettier --write
yarn test:unit         # vitest
```

## Testing (Vue-specific)

- Use `@vue/test-utils` for component mounting; `happy-dom` for the DOM environment.
- Mock axios / Inertia router / Quasar plugins as needed — never hit the backend from unit tests.
- **Composables** usually do not need to be mounted in a component — call the composable directly and assert on the returned refs.

```typescript
describe('usePagination', () => {
  it('navigates to the next page', () => {
    const { page, nextPage } = usePagination({ total: 100 });

    nextPage();

    expect(page.value).toBe(2);
  });
});
```

## Things to avoid (Vue-specific)

- Do not put API-calling business logic in components — push it into a Pinia store or composable.
- Do not import backend Python types into the frontend; maintain TS types in `vue/src/types/`.

---

# Error monitoring (Sentry)

You have access to the Sentry MCP server. Use it to investigate errors proactively while debugging issues.

- **`regionUrl`**: `https://de.sentry.io`
- **`organizationSlug`**: `ea06`
- **`projectSlugOrId`**: `metis-backend` ← Django backend
- **`projectSlugOrId`**: `metis-frontend` ← Vue/TS app

When resolving issues, prefer **`resolvedInNextRelease`** over `resolved` — this signals the fix is in the next deployment rather than already live.

### Bug fix workflow

When a Sentry issue reveals a bug that is not covered by an existing test, always add a regression test before (or alongside) the fix:

1. **Reproduce first**: write a test that fails against the current code, confirming you have isolated the root cause.
2. **Fix the code**: make the test pass.
3. **Verify no new gaps**: confirm no related paths are left uncovered.

Never close a Sentry bug without a corresponding regression test. The fix lives in the code; the test ensures it stays fixed.