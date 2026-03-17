# AGENTS.md

## Cursor Cloud specific instructions

### Overview

This is a flat monorepo of standalone Python CLI tools for SheerID verification workflows. There is **no backend server**, no database, and no frontend to build/run. Each tool lives in its own subdirectory (e.g. `spotify-verify-tool/`, `k12-verify-tool/`) and is invoked independently via `python3 main.py`.

Two shared root-level modules (`anti_detect.py`, `doc_generator.py`) are imported by most tools via `sys.path` parent-directory injection.

### Running tools

- Each tool is a standalone CLI: `cd <tool-dir> && python3 main.py --help`
- Tools require a SheerID verification URL as a positional argument (except `veterans-verify-tool` which reads from a config file).
- Tools also require **network access** to `services.sheerid.com` and ideally residential proxies; without these, verification attempts will fail with `fraudRulesReject`.
- The `canva-teacher-tool` and `m365-verify-tool` additionally need Playwright browsers installed (`playwright install chromium`).

### Testing / Linting

- There is **no automated test suite** (no pytest, no unittest) and **no linter config** (no ruff, no flake8, no mypy).
- To verify the environment works, run the self-test blocks in the two shared modules:
  - `python3 anti_detect.py` — tests session creation, fingerprint generation, header formatting
  - `python3 doc_generator.py` — tests student ID, transcript, and teacher badge generation
- To verify a specific tool loads correctly: `cd <tool-dir> && python3 main.py --help`

### Key gotchas

- `curl_cffi` is the most critical dependency — without it, success rates drop dramatically. Always ensure it is installed.
- The `_deprecated_auto-verify-tool/` directory contains a legacy Node.js/Express tool that is not actively used. It has its own `package.json` and `Dockerfile` but is not part of the main Python toolchain.
- Chrome extensions (`veterans-extension/`, `veterans-autofill/`) are raw Manifest V3 JS/HTML with no build step.
- Python packages install to user site-packages (`~/.local/lib/python3.12/`). The `playwright` and `pymupdf` CLI binaries end up in `~/.local/bin/` which may not be on PATH by default.
