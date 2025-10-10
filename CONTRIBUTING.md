# Contributing to insta2table

Thanks for your interest!

## Quick start

1. Fork the repo and clone your fork.
2. Create a virtualenv and install in editable mode:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
   pip install -e .[ocr,genai]
   ```
3. Run tests:
   ```bash
   pip install pytest
   pytest -q
   ```
4. Create a feature branch, commit changes, and open a PR.

## Releasing

We use **GitHub Releases** and **trusted publishing** to PyPI.

- Bump `__version__` in `src/insta2table/__init__.py` and update `CHANGELOG.md`.
- Commit and push to `main`.
- Create a new GitHub Release with a tag like `v0.1.1`.
- The `Publish to PyPI` workflow will build and upload.
