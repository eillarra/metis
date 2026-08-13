# METIS

[![github-tests-py-badge]][github-tests-py]
[![github-tests-ts-badge]][github-tests-ts]
[![codecov-badge]][codecov]
[![license-badge]](LICENSE)

## Backend

The Metis api/website uses [Django][django] and the [Django REST Framework][drf].

### Install the dependencies

The application uses [uv][uv] to manage application dependencies.

```bash
uv sync --upgrade --group dev
```

### Run the app in development mode

```bash
./run python manage.py runserver
```

### Run Huey worker

```bash
./run python manage.py run_huey
```

### Run the tests

```bash
./run pytest --cov=metis --cov-report=term
```

### Style guide

Tab size is 4 spaces. Max line length is 120. You should run `ruff` before committing any change.

```bash
./run ruff format . && ./run ruff check metis
```

## Frontend

Some parts of the website are developed as one page applications with [Vue][vue] (`vue` folder).
When working on these, it is necessary to start a node server in parallel, so Django can access the
modules via [Inertia][inertia].

```bash
corepack enable
yarn
yarn dev
```

[codecov]: https://app.codecov.io/gh/eillarra/metis
[codecov-badge]: https://codecov.io/gh/eillarra/metis/graph/badge.svg?token=I9HWWSKL3D
[django]: https://www.djangoproject.com/
[drf]: https://www.django-rest-framework.org/
[github-tests-py]: https://github.com/eillarra/metis/actions/workflows/tests_py.yml
[github-tests-py-badge]: https://github.com/eillarra/metis/actions/workflows/tests_py.yml/badge.svg?branch=main
[github-tests-ts]: https://github.com/eillarra/metis/actions/workflows/tests_ts.yml
[github-tests-ts-badge]: https://github.com/eillarra/metis/actions/workflows/tests_ts.yml/badge.svg?branch=main
[inertia]: https://inertiajs.com/
[license-badge]: https://img.shields.io/badge/license-MIT-blue.svg
[uv]: https://docs.astral.sh/uv/
[vue]: https://vuejs.org/
