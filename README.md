# Basidex workspace cheat sheet

Basidex is a Python monorepo managed by [uv](https://docs.astral.sh/uv/). It currently contains three command-line apps and two reusable libraries. The projects are scaffolds: their current behavior is deliberately minimal.

## 1. Workspace map

```text
basidex/
├── apps/
│   ├── clerk/       # CLI app: `clerk`
│   ├── archivist/   # CLI app: `archivist`
│   └── librarian/   # CLI app: `librarian`
├── packages/
│   ├── models/      # reusable library
│   └── qcypher/     # reusable library
├── tests/           # workspace-wide tests
├── pyproject.toml   # workspace and shared tool configuration
├── uv.lock          # exact dependency resolution; commit this
└── .python-version  # local default Python: 3.12
```

The root is a **workspace manager**, not an installable Python package. Each app and library is its own installable project with its own `pyproject.toml`. The root workspace globs register projects under `apps/` and `packages/` automatically.

Apps may depend on libraries; libraries should not depend on apps. Currently, none of the five members has a runtime dependency on another workspace member.

## 2. First-time setup

Run these commands from the repository root:

```sh
uv python install 3.12
uv sync --all-packages --locked
```

`uv sync` creates `.venv`, installs the root development tools, and installs all five workspace members. The `--locked` flag makes it fail rather than silently changing `uv.lock`.

Check the environment and resolved dependencies:

```sh
uv run python --version
uv tree
```

## 3. Everyday commands

Run an app using its declared console command:

```sh
uv run --package clerk clerk
uv run --package archivist archivist
uv run --package librarian librarian
```

Run the test suite and quality tools:

```sh
uv run pytest
uv run ruff check .
uv run ruff format . --check
uv run mypy packages apps
```

Format files and apply safe Ruff lint fixes when you intend to change code:

```sh
uv run ruff format .
uv run ruff check . --fix
```

Build source distributions and wheels for every member:

```sh
uv build --all-packages
```

## 4. Dependencies: where they go

There are two kinds of dependencies:

- **Runtime dependency:** required by an app or library when it runs. Declare it in that member's `[project].dependencies`.
- **Development dependency:** used for tests, linting, formatting, or type checking. Shared tools belong in the root `[dependency-groups].dev` in [pyproject.toml](pyproject.toml).

### Add a third-party runtime dependency

Use `--package` to select the workspace member whose `pyproject.toml` should be changed. For example, to add HTTPX to Clerk:

```sh
uv add --package clerk httpx
```

To add it to a library instead:

```sh
uv add --package qcypher httpx
```

uv updates that member's `pyproject.toml` and the shared `uv.lock`. Review and commit both files. Then other developers and CI install the same resolution with `uv sync --all-packages --locked`.

Remove a dependency from a member or upgrade one package in the lockfile with:

```sh
uv remove --package clerk httpx
uv lock --upgrade-package httpx
```

### Add a shared development tool

From the repository root, add tools to the root development group:

```sh
uv add --dev pytest-xdist
```

Do not add test or lint tools to an app's runtime dependency list unless the app actually needs them at runtime.

### Make an app depend on a workspace library

Declare the library as a dependency **and** tell uv to use the local workspace project. For example, to make Archivist use `qcypher`, change the existing `dependencies = []` in [apps/archivist/pyproject.toml](apps/archivist/pyproject.toml) to:

```toml
dependencies = ["qcypher"]
```

Then add this table to that same file:

```toml
[tool.uv.sources]
qcypher = { workspace = true }
```

The dependency string is the distribution name from the library's `pyproject.toml`. Its Python import name may differ. After editing project metadata, refresh and check the lockfile:

```sh
uv lock
uv sync --all-packages --locked
```

Import from the library's Python package in the app's code, for example:

```python
from qcypher import hello
```

### Add a new library or app

From the workspace root, create a packaged member:

```sh
uv init --lib --package packages/new_library
uv init --app --package apps/new_app
```

Use the command appropriate to the project you are creating—not both for the same project. Because the root workspace includes `packages/*` and `apps/*`, a new project with a `pyproject.toml` in one of those directories is discovered as a member. Set its description and Python requirement, then run:

```sh
uv lock
uv sync --all-packages --locked
```

For a new app, define a console entry point in its `pyproject.toml`. The existing pattern is:

```toml
[project.scripts]
new_app = "new_app:main"
```

That entry point must point to a real callable, such as `main()` in `src/new_app/__init__.py`. Run it with `uv run --package new_app new_app`.

## 5. Add and run tests

pytest discovers files named `test_*.py` and functions named `test_*`. The shared settings search under `packages/`, `apps/`, and `tests/`. Tests can live beside a member or in the root `tests/` directory; workspace packages are installed by the setup command, so their imports are available to tests.

Example test:

```python
from qcypher import hello


def test_hello() -> None:
    assert hello() == "Hello from qcypher!"
```

Useful pytest options:

```sh
uv run pytest -v                       # verbose results
uv run pytest tests/test_scaffold.py   # one test file
uv run pytest -k hello                 # names containing “hello”
uv run pytest --cov=qcypher            # coverage for a package
```

The root configuration declares `unit`, `integration`, and `slow` markers. Mark a test with `@pytest.mark.unit` (for example) before selecting it with `uv run pytest -m unit`.

The current tests in [tests/test_scaffold.py](tests/test_scaffold.py) are smoke tests: they check that app functions print their expected greeting and library functions return theirs. As real behavior is added, add tests for its normal cases, edge cases, and failures.

## 6. Python versions and CI

The workspace and all members require Python 3.12 or newer. `.python-version` selects 3.12 for ordinary local work. [GitHub Actions](.github/workflows/ci.yml) tests Python 3.12, 3.13, and 3.14 on Linux. The CI job sets `UV_PYTHON` to the matrix version so `uv run` does not fall back to the repository's 3.12 default.

To try a different supported version locally, set it for both sync and commands:

```sh
UV_PYTHON=3.13 uv sync --python 3.13 --all-packages --locked
UV_PYTHON=3.13 uv run pytest
```

CI runs, for each version:

1. Syncs all workspace projects from the committed lockfile.
2. Checks Ruff lint and formatting.
3. Runs pytest and mypy.
4. Builds every package.

The workflow runs on pushes to `main` and pull requests targeting `main`.

## 7. Pre-commit and configuration notes

Install the local Git hooks once:

```sh
uv run pre-commit install
```

Run them manually across the repository:

```sh
uv run pre-commit run --all-files
```

Ruff is used directly in CI; the pre-commit hooks are for local feedback. The hook pins Ruff separately from the root uv dependency, so keep those versions aligned when upgrading tooling.

Key configuration lives in:

- [pyproject.toml](pyproject.toml): workspace members, shared dev tools, Ruff, pytest, and mypy.
- [uv.lock](uv.lock): exact dependency versions and hashes. Do not edit by hand.
- [.python-version](.python-version): local default Python version.
- [.github/workflows/ci.yml](.github/workflows/ci.yml): automated checks and supported CI Python versions.
- [.pre-commit-config.yaml](.pre-commit-config.yaml): local commit hooks.

### When to use common uv commands

| Command | Use it when… |
| --- | --- |
| `uv add --package NAME DEP` | Adding a runtime dependency to one member |
| `uv add --dev DEP` | Adding a root development tool |
| `uv lock` | Updating the lock after metadata changes |
| `uv lock --check` | Checking that metadata and lockfile agree |
| `uv sync --all-packages --locked` | Installing the exact workspace environment |
| `uv tree` | Inspecting resolved dependencies |
| `uv run COMMAND` | Running a tool inside the managed environment |
| `uv build --all-packages` | Building all workspace distributions |
