# Changelog

All notable changes to ArchLens are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). Until 1.0.0, minor versions may change behaviour.

## [Unreleased]

### Added
- `CONTRIBUTING.md`, `SECURITY.md`, issue and pull-request templates.
- Static report sites (`archlens view --static`) carry link-preview (Open Graph) tags.

### Security
- The local dashboard only answers requests addressed to this machine (blocks DNS rebinding), and
  only accepts changes (edits, jobs, project opening) from the dashboard itself (blocks cross-site
  requests). `--host 0.0.0.0` prints a warning. See `SECURITY.md`.

### Changed
- README leads with the one-line PyPI install; building from source moved to a contributors section.
- Development milestones (M1–M6) are no longer labelled like version numbers.

## [0.1.0] - 2026-12-03

First public release, published on PyPI as `archlens-ml`.

### Added
- **Tier 1 (static, no torch):** reads PyTorch, Keras and Flax source and draws the architecture
  as an interactive graph with click-to-source; parameter counts (exact, or a labelled lower
  bound); training-recipe extraction; ML lints.
- **Tier 2:** exact shapes, parameters and FLOPs by tracing on the meta device (PyTorch),
  `jax.eval_shape` (Flax) or symbolic inputs (Keras), in a separate worker process.
- **Tier 3:** checkpoint weight health, key remapping and drift.
- **Tier 4:** GPU profiling and a short training benchmark.
- Visual editor with a five-stage verification gate; from-scratch model builder; Paper Studio
  figure export (SVG, PDF, PNG, LaTeX).
- Report bundles (`.archlens`), static report websites, and `archlens ci-diff` for pull requests.
- Validation against PyTorch, torchinfo and fvcore on 12 models (`docs/VALIDATION.md`).

[Unreleased]: https://github.com/akshat-1/archlens-ml/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/akshat-1/archlens-ml/releases/tag/v0.1.0
