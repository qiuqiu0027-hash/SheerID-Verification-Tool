# AGENTS.md

## Cursor Cloud specific instructions

### Overview

This is a monorepo of standalone Python CLI tools that automate SheerID verification workflows. There is no central server, database, or build system. Each subdirectory (e.g. `spotify-verify-tool/`, `youtube-verify-tool/`) contains an independent `main.py` script.

### Key architecture notes

- **Shared modules** at the repo root: `anti_detect.py` (TLS spoofing, headers, sessions) and `doc_generator.py` (Student ID, Transcript, Teacher Badge image generation).
- Each tool imports shared modules via `sys.path.insert(0, parent_dir)`.
- **No test suite, no linter config, no build system** — the project is purely standalone scripts.
- Dependencies are listed in the root `requirements.txt`. There is also a `canva-teacher-tool/requirements.txt` (subset of the root one).

### Running tools

Each tool is invoked as `python main.py "SHEERID_URL"` from its directory. Most accept `--proxy` for residential proxy support. Tools require live network access to `services.sheerid.com` and will fail without a valid SheerID verification URL.

See the root `README.md` for full Quick Start and Troubleshooting documentation.

### Environment notes

- `~/.local/bin` must be on `PATH` for `playwright` CLI and other pip-installed scripts.
- Playwright Chromium must be installed (`playwright install --with-deps chromium`) for `m365-verify-tool` and `canva-teacher-tool`.
- `curl_cffi` is the most critical dependency — without it, TLS fingerprint detection causes most requests to fail.
- There are no automated tests to run. Validation is done by verifying imports and running document generation from `doc_generator.py`.
