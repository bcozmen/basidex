# Building a Python Monorepo with uv

A practical guide to building a Python monorepo with modern tooling. It explains the commands to run and why each configuration matters, using native `uv` commands wherever possible instead of custom scripts.

## Table of contents

1. [Tooling overview](#1-tooling-overview)
2. [Install uv](#2-install-uv)
3. [Initialize the monorepo](#3-initialize-the-monorepo)
4. [Create the six projects](#4-create-the-six-projects)
5. [Configure the uv workspace](#5-configure-the-uv-workspace)
6. [Configure dependencies between projects](#6-configure-dependencies-between-projects)
7. [Add shared development tools](#7-add-shared-development-tools)
8. [Configure Ruff](#8-configure-ruff)
9. [Configure pytest](#9-configure-pytest)
10. [Configure mypy](#10-configure-mypy)
11. [Configure pre-commit](#11-configure-pre-commit)
12. [Configure GitHub Actions](#12-configure-github-actions)
13. [Review the final project structure](#13-review-the-final-project-structure)
14. [Install and verify everything](#14-install-and-verify-everything)
15. [Everyday command cheat sheet](#15-everyday-command-cheat-sheet)
16. [Workspace or separate environments?](#16-workspace-or-separate-environments)
17. [Recommended learning order](#17-recommended-learning-order)

## 1. Tooling overview

| Tool | Responsibility |
| --- | --- |
| `uv` | Python and dependency management |
| `pytest` | Automated testing |
| `pytest-cov` | Test coverage |
| Ruff | Linting, formatting, and import sorting |
| `mypy` | Static type checking |
| `pre-commit` | Automatic checks before commits |
| Git | Version control |
| GitHub Actions | Continuous integration |

A useful distinction:

- `uv` manages your environment and dependencies.
- `pytest` checks whether your code works.
- Ruff checks whether your code follows quality rules.
- `mypy` checks whether your type annotations are consistent.
- Git tracks your changes.
- GitHub Actions automatically verifies your project.

See the [uv documentation](https://docs.astral.sh/uv/).

## 2. Install uv

### Linux and macOS

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Windows

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Verify the installation:

```bash
uv --version
```

You should also have Git installed:

```bash
git --version
```

## 3. Initialize the monorepo

Create the root directory and initialize Git and uv:

```bash
mkdir my-monorepo
cd my-monorepo
git init
uv init --bare
```

`--bare` creates a minimal project configuration without generating a starter application.

Pin the Python version:

```bash
uv python install 3.12
uv python pin 3.12
```

Python 3.12 is a conservative choice with broad compatibility. You can move to a newer version later after checking your dependencies.

The initial structure should include:

```text
my-monorepo/
├── .python-version
└── pyproject.toml
```

## 4. Create the six projects

Create the parent directories:

```bash
mkdir packages apps
```

### Create reusable libraries

```bash
uv init --lib --package packages/toolmanager
uv init --lib --package packages/qcypher
uv init --lib --package packages/ai_api
```

- `--lib` creates a library project.
- `--package` creates an installable Python package.

For example:

```text
packages/
└── toolmanager/
    ├── pyproject.toml
    └── src/
        └── toolmanager/
            └── __init__.py
```

Repeat the same structure for the other libraries.

### Create applications

```bash
uv init --app --package apps/clerk
uv init --app --package apps/archivist
uv init --app --package apps/librarian
```

`--app` generates an application-oriented project. `--package` also makes it installable and allows it to expose Python entry points.

At this point, you have six independently configured Python projects. The next step is to tell uv that they belong to one workspace.

## 5. Configure the uv workspace

A workspace is a collection of Python projects managed together. It provides one shared virtual environment and lockfile, centralized dependency resolution, local dependencies between projects, and the ability to run individual applications from the root.

Without a workspace, the six projects would have separate lockfiles and environments.

Configure the root `pyproject.toml`:

```toml
[project]
name = "my-monorepo"
version = "0.1.0"
description = "Python monorepo"
requires-python = ">=3.12"
dependencies = []

[tool.uv]
package = false

[tool.uv.workspace]
members = [
    "packages/*",
    "apps/*",
]
```

`package = false` means the root is not an installable Python package; it acts as the workspace manager. `members` tells uv where to find the individual projects. The glob patterns discover projects in those directories, and each discovered member must have its own `pyproject.toml`.

Each workspace member has its own project metadata and dependency declarations, while the workspace shares a single dependency resolution and lockfile.

See [uv workspaces](https://docs.astral.sh/uv/concepts/projects/workspaces/).

## 6. Configure dependencies between projects

The intended dependency graph is:

```text
                  ┌──────────────┐
                  │  toolmanager │
                  └──────┬───────┘
                         │
              ┌──────────┴──────────┐
              │                     │
          ┌───▼───┐             ┌───▼────┐
          │ clerk │             │librarian│
          └───────┘             └────────┘


                  ┌──────────────┐
                  │   qcypher    │
                  └──────┬───────┘
                         │
                ┌────────┴────────┐
                │                 │
           ┌────▼────┐       ┌────▼─────┐
           │archivist│       │ librarian│
           └─────────┘       └──────────┘
```

`ai_api` is also a dependency of Clerk and Librarian.

For workspace projects, declare local dependencies explicitly in each application's `pyproject.toml`, using workspace sources. For example, Clerk's configuration should include:

```toml
[project]
dependencies = [
    "toolmanager",
    "ai-api",
]

[tool.uv.sources]
toolmanager = { workspace = true }
ai-api = { workspace = true }
```

Use the corresponding dependencies for the other applications:

- Archivist depends on `qcypher`.
- Librarian depends on `toolmanager`, `qcypher`, and `ai-api`.

The distribution name `ai-api` is imported in Python as `ai_api`:

```python
from toolmanager import ...
from ai_api import ...
```

**Architecture rule:** Libraries should not depend on applications. Applications should depend on libraries.

> **Note:** `uv add --workspace` is not the switch for selecting a workspace dependency source. For projects already registered as workspace members, declare their dependencies and `workspace = true` sources in the relevant `pyproject.toml`. This avoids accidentally resolving a similarly named package from PyPI.

## 7. Add shared development tools

To avoid installing development tools separately for all six projects, add them to the root development dependency group:

```bash
uv add --dev pytest pytest-cov ruff mypy pre-commit
```

The root `pyproject.toml` will contain something similar to:

```toml
[dependency-groups]
dev = [
    "mypy>=1.0",
    "pre-commit>=4.0",
    "pytest>=8.0",
    "pytest-cov>=6.0",
    "ruff>=0.9",
]
```

uv manages the exact version constraints.

A dependency group collects dependencies useful during development that are not necessarily needed by an application at runtime. For example:

```toml
[dependency-groups]
dev = [
    "pytest",
    "ruff",
    "mypy",
]
```

Your production application does not need `pytest` just because you use it to test the application.

## 8. Configure Ruff

Ruff combines linting, formatting, import sorting, and many common code-quality checks.

Add this to the root `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = [
    "E",      # pycodestyle errors
    "F",      # pyflakes
    "I",      # import sorting
    "UP",     # modern Python syntax
    "B",      # common bug patterns
    "SIM",    # simplification
]

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
```

| Rule | Purpose |
| --- | --- |
| `E` | Detect style errors |
| `F` | Detect programming mistakes |
| `I` | Sort imports |
| `UP` | Suggest modern Python syntax |
| `B` | Detect likely bugs |
| `SIM` | Simplify code |

For example, Ruff can organize imports. Before:

```python
import os
import json
import sys
```

After:

```python
import json
import os
import sys
```

Run linting:

```bash
uv run ruff check .
```

Automatically fix supported issues:

```bash
uv run ruff check . --fix
```

Format the code:

```bash
uv run ruff format .
```

Check formatting without modifying files:

```bash
uv run ruff format . --check
```

See the [Ruff documentation](https://docs.astral.sh/ruff/).

## 9. Configure pytest

pytest automatically discovers and runs tests. Add this to the root `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = [
    "packages",
    "apps",
    "tests",
]

python_files = ["test_*.py"]
python_functions = ["test_*"]
python_classes = ["Test*"]

addopts = [
    "-ra",
    "--strict-markers",
]

markers = [
    "unit: Unit tests",
    "integration: Integration tests",
    "slow: Slow-running tests",
]
```

- `testpaths` lists directories where pytest searches for tests.
- `python_files` sets the filenames pytest recognizes.
- `python_functions` sets the function names pytest recognizes.
- `--strict-markers` prevents accidentally using undefined test markers.

### Create a first test

For example, create `packages/toolmanager/tests/test_manager.py`:

```python
from toolmanager.manager import ToolManager


def test_register_tool() -> None:
    manager = ToolManager()

    manager.register("search")

    assert manager.get_tools() == ["search"]
```

Run the tests:

```bash
uv run pytest
```

Run tests with coverage:

```bash
uv run pytest --cov=toolmanager --cov-report=term-missing
```

Run only unit or integration tests:

```bash
uv run pytest -m unit
uv run pytest -m integration
```

### Organize tests

Keep tests close to the projects they test:

```text
packages/
└── toolmanager/
    ├── src/
    │   └── toolmanager/
    └── tests/
        ├── test_manager.py
        └── test_registry.py
```

For tests involving multiple applications or packages, use root-level integration tests:

```text
tests/
├── integration/
│   ├── test_clerk_toolmanager.py
│   └── test_librarian_qcypher.py
└── conftest.py
```

This gives each package ownership of its own tests while keeping cross-package tests at the root.

## 10. Configure mypy

Add this to the root `pyproject.toml`:

```toml
[tool.mypy]
python_version = "3.12"

warn_return_any = true
warn_unused_configs = true
warn_redundant_casts = true
warn_unused_ignores = true

disallow_untyped_defs = true
check_untyped_defs = true

no_implicit_optional = true
strict_equality = true

pretty = true
```

mypy checks whether type annotations are consistent. For example:

```python
def calculate_total(price: float, quantity: int) -> float:
    return price * quantity
```

This is properly typed. A call such as `calculate_total("hello", "world")` has incompatible argument types and can be detected by mypy.

Run type checking:

```bash
uv run mypy packages apps
```

For a large project, increase strictness gradually rather than introducing every strict rule immediately. mypy is a static checker, not a runtime safety mechanism; it does not validate external data at runtime.

## 11. Configure pre-commit

Pre-commit can run Ruff automatically when you commit, helping catch formatting issues before they enter the repository.

Create `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.15.0
    hooks:
      - id: ruff-check
        args: [--fix]

      - id: ruff-format
```

The version is an example pin; choose a current compatible release when setting this up.

Install the hooks:

```bash
uv run pre-commit install
```

Now pre-commit runs the configured checks when you execute a Git commit, for example:

```bash
git commit -m "Add tool manager"
```

Run all hooks manually:

```bash
uv run pre-commit run --all-files
```

If a hook modifies files, review the changes and commit them.

## 12. Configure GitHub Actions

Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]

  pull_request:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v6

      - name: Install Python
        run: uv python install 3.12

      - name: Install dependencies
        run: uv sync --all-packages --locked

      - name: Ruff lint
        run: uv run ruff check .

      - name: Ruff format
        run: uv run ruff format . --check

      - name: Tests
        run: uv run pytest

      - name: Type checking
        run: uv run mypy packages apps

      - name: Pre-commit
        run: uv run pre-commit run --all-files
```

This runs quality checks when you push code or open a pull request. For production, pin GitHub Actions to reviewed commit SHAs rather than relying indefinitely on mutable version tags.

## 13. Review the final project structure

After completing the setup, the structure should look approximately like this:

```text
my-monorepo/
├── apps/
│   ├── clerk/
│   │   ├── src/
│   │   │   └── clerk/
│   │   │       ├── __init__.py
│   │   │       └── main.py
│   │   ├── tests/
│   │   └── pyproject.toml
│   ├── archivist/
│   │   ├── src/
│   │   │   └── archivist/
│   │   ├── tests/
│   │   └── pyproject.toml
│   └── librarian/
│       ├── src/
│       │   └── librarian/
│       ├── tests/
│       └── pyproject.toml
├── packages/
│   ├── toolmanager/
│   │   ├── src/
│   │   │   └── toolmanager/
│   │   ├── tests/
│   │   └── pyproject.toml
│   ├── qcypher/
│   │   ├── src/
│   │   │   └── qcypher/
│   │   ├── tests/
│   │   └── pyproject.toml
│   └── ai_api/
│       ├── src/
│       │   └── ai_api/
│       ├── tests/
│       └── pyproject.toml
├── tests/
│   ├── integration/
│   └── conftest.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── .pre-commit-config.yaml
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

## 14. Install and verify everything

Once the configuration is complete, synchronize the workspace:

```bash
uv sync --all-packages
```

This creates the shared `.venv` and installs all workspace members and their dependencies.

Check the dependency tree:

```bash
uv tree
```

Run the tests, formatter, linter, and type checker:

```bash
uv run pytest
uv run ruff format . --check
uv run ruff check .
uv run mypy packages apps
```

Run an individual application:

```bash
uv run --package clerk python -m clerk.main
```

For convenient executable commands, add entry points to each app's `pyproject.toml`:

```toml
[project.scripts]
clerk = "clerk.main:main"
```

Then run the application with:

```bash
uv run --package clerk clerk
```

Repeat for Archivist and Librarian.

## 15. Everyday command cheat sheet

### uv

| Command | Purpose |
| --- | --- |
| `uv add requests` | Add a dependency |
| `uv add --dev pytest` | Add a development dependency |
| `uv remove requests` | Remove a dependency |
| `uv sync` | Synchronize the environment |
| `uv sync --all-packages` | Install all workspace members |
| `uv lock` | Update the lockfile |
| `uv tree` | Inspect dependencies |
| `uv run python` | Run Python |
| `uv run pytest` | Run tests |
| `uv run --package clerk ...` | Run a command for Clerk |
| `uv build` | Build distributions |

### pytest

```bash
uv run pytest
uv run pytest -v
uv run pytest -x
uv run pytest -k "manager"
uv run pytest --cov
```

### Ruff

```bash
uv run ruff check .
uv run ruff check . --fix
uv run ruff format .
uv run ruff format . --check
```

### mypy

```bash
uv run mypy packages apps
```

### Git

```bash
git status
git add .
git commit -m "Your message"
git push
```

## 16. Workspace or separate environments?

uv workspaces share a single dependency resolution. This is ideal when:

- Your packages are closely related.
- Your applications share a Python version.
- You want to develop everything together.
- You want local packages to be immediately available.

However, if Clerk eventually requires a dependency version incompatible with Archivist, a shared workspace may become restrictive. In that situation, independent projects with local path dependencies might be a better fit.

For now, start with a workspace. It fits this six-component architecture well. See the [uv documentation](https://docs.astral.sh/uv/concepts/projects/workspaces/).

## 17. Recommended learning order

Do not try to master everything simultaneously. Learn in this order:

1. uv — projects, workspaces, dependencies, and lockfiles.
2. Python packaging — modules, packages, imports, and `src` layout.
3. pytest — fixtures, parametrization, mocking, and integration tests.
4. Ruff — linting, formatting, and configuration.
5. Type hints and mypy — typing larger projects.
6. Git and pre-commit — consistent development workflow.
7. GitHub Actions — automated testing and deployment.

## Final recommendation

Keep the initial tooling deliberately simple:

| Concern | Tool |
| --- | --- |
| Monorepo management | uv workspace |
| Python version | uv |
| Dependencies | uv |
| Testing | pytest |
| Coverage | pytest-cov |
| Formatting | Ruff |
| Linting | Ruff |
| Type checking | mypy |
| Git hooks | pre-commit |
| CI | GitHub Actions |

Avoid adding too many tools before you have actual application code. The next important step is establishing shared engineering conventions for logging, configuration management, exception handling, and common interfaces between your six projects. Those will have a bigger impact on long-term maintainability than adding several more development tools.

### Official references

- [uv — Projects and workspaces](https://docs.astral.sh/uv/concepts/projects/)
- [uv — Workspaces](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- [pytest](https://docs.pytest.org/)
- [Ruff](https://docs.astral.sh/ruff/)
- [mypy](https://mypy.readthedocs.io/)