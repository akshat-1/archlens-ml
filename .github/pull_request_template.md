## What and why

<!-- One change per PR. Link the issue it fixes, if any. -->

## How it was tested

<!-- New or updated tests; for lint or count changes, the real model or fixture you checked. -->

## Checklist

- [ ] Tests added or updated, and `uv run pytest -m "not torch"` passes
- [ ] `uv run ruff check src tests` passes
- [ ] The core still imports no torch / numpy
- [ ] User-visible change recorded under `Unreleased` in `CHANGELOG.md`
