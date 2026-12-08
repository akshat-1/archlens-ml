# Contributing to ArchLens

Thanks for helping. Bug reports with a real model that ArchLens gets wrong are the most valuable
contribution of all: please use the **"Wrong result on my model"** issue template.

## Development setup

You need [uv](https://docs.astral.sh/uv/), Git and Node.js 20+.

```bash
git clone https://github.com/akshat-1/archlens-ml.git
cd archlens-ml
uv sync                                                   # Python deps into .venv (no torch)
npm --prefix frontend ci && npm --prefix frontend run build   # the dashboard, into src/archlens/web_dist
uv run archlens demo                                      # run from the checkout
```

For frontend work, start the API with `uv run archlens inspect <repo> --no-browser` (port 8765), then
`npm --prefix frontend run dev` serves the dashboard with hot reload and forwards `/api` to it.

## Tests

```bash
uv run pytest -m "not torch"          # what CI runs on every OS: no torch needed
uv run ruff check src tests           # lint
```

Tests are marked by what they need:

| Marker | Needs |
|---|---|
| `notorch` | nothing; must pass where torch is not installed |
| `torch` | a Python with torch: set `ARCHLENS_TEST_WORKER_PYTHON=/path/to/python` |
| `tf` / `jax` | a TensorFlow or JAX + Flax Python: `ARCHLENS_TEST_TF_PYTHON` / `ARCHLENS_TEST_JAX_PYTHON` |
| `packaging` | builds and installs the wheel (needs uv and a built dashboard) |

Tests that need an interpreter you haven't set are skipped, not failed.

## Rules the code relies on

- **The core never imports torch or numpy.** CLI, Tier 1, the editor, exporter and server must run
  without them; `tests/tier1/test_no_torch.py` enforces it. Torch code lives only in the worker
  packages (`analyzers/tier2_meta`, `tier3_weights`, `tier4_profile`), which run in the user's
  own Python and talk to the core through JSON files.
- **Never report a wrong number.** If Tier 1 can't size something, it says so (a labelled lower
  bound or "unknown"); it never guesses.
- **Static analysis never raises.** Anything Tier 1 can't resolve becomes an unresolved value or a
  diagnostic, not an exception.
- **The IR is a frozen contract** (`src/archlens/ir/schema.py`). If you change it, bump
  `IR_VERSION` and regenerate the frontend types: `npm --prefix frontend run gen:types`.
- **Lints need evidence.** A new lint comes with a fixture that shows the bug and one that shows
  the closest correct code that must *not* be flagged (see `tests/tier1/test_lint_precision.py`).

Design background: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and
[`docs/ADR-001.md`](docs/ADR-001.md).

## Pull requests

- Keep each PR to one change, with a test.
- Add a line to the `Unreleased` section of [`CHANGELOG.md`](CHANGELOG.md) for anything a user
  would notice.
- CI must pass on Linux, macOS and Windows.
