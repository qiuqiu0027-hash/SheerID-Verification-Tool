# AGENTS.md

## Cursor Cloud specific instructions

### Project overview

This is a collection of standalone Python CLI tools (not a web app). There are no servers, databases, or docker services to run. Each tool in its subdirectory (`spotify-verify-tool/`, `youtube-verify-tool/`, etc.) is an independent script that calls the external SheerID API. Shared modules live at the repo root: `anti_detect.py` and `doc_generator.py`.

### Running tools

Each tool is run via `python main.py` from its subdirectory. Tools require a SheerID verification URL as input (either via CLI argument or interactive prompt). Without a real URL, tools will show a validation error — this is expected behavior.

The `m365-verify-tool` and `canva-teacher-tool` also require Playwright + Chromium (installed via `playwright install --with-deps chromium`).

### Testing

There is no test framework, no linter, and no build system in this project. To verify the dev environment works:

1. Check imports: `python3 -c "import httpx, PIL, curl_cffi, cloudscraper, requests, fitz, colorama, numpy; print('OK')"`
2. Check shared modules: `python3 -c "import sys; sys.path.insert(0, '.'); from anti_detect import get_headers, create_session; from doc_generator import generate_student_id; print('OK')"`
3. Run a tool to verify it starts: `echo 'test' | python3 spotify-verify-tool/main.py` (expect "Invalid URL" error — this is correct)

### Non-obvious caveats

- `curl_cffi` is the most critical dependency — without it, the tools fall back to standard HTTP libraries which have detectable TLS fingerprints.
- The `anti_detect.create_session()` function returns a **tuple** (session, impersonate_version), not just a session object.
- `get_fingerprint()` returns a hex string hash, not a dict.
- `~/.local/bin` must be on `PATH` for `playwright` CLI to work (pip installs scripts there when not using a venv).
- Playwright Chromium must be installed separately after `pip install playwright` via: `playwright install --with-deps chromium`.
