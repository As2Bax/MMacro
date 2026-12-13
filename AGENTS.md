# AGENTS.md

Guidance for AI coding assistants working in this repository.

## What this is

MMacro is a free, open source (GPL-3.0) Windows 10/11 macro for the Roblox game **Sol's RNG**. It is a
single-process Python desktop app: a Tk-based GUI plus a local web UI served on 127.0.0.1. It drives Roblox
by screen reading (OpenCV + OCR), synthetic mouse/keyboard input (`pynput`, `mousekey`) and Windows APIs, and
posts events to Discord webhooks. It does not inject into or modify Roblox.

## Running from source

- Python 3.11 or newer, Windows only.
- Install deps: `pip install -r requirements.txt`
- Run: `python run.py`
- F1 starts, F2 stops. Settings and `logs.txt` live in `%LOCALAPPDATA%\MMacro`, not in the repo.

There is no test suite, linter config or type checker in this repo. Do not assume one exists; verify changes
by running the app. Do not invent `npm`/`pytest`/`ruff` commands.

## Layout

- `run.py`: entry point. Dispatches subprocess modes (`--webui-window`, `--web-browser`, `--bg-admin`,
  `--bg-host`, `--bg-worker`) and enforces the single-instance mutex before importing `app`.
- `app.py`: the main `App` class, the control loop, settings persistence, logging and the Tk GUI. Large file;
  most module-level settings and UI wiring live here. It is imported as `app` or `__main__` when run as a script.
- `webui/`: the local web UI.
  - `server.py`: `ThreadingHTTPServer` on 127.0.0.1, routes and request handling, action plugin registry.
  - `window.py`: the native pywebview window process that loads the page.
  - `settings.py`: read/write bridge for every saved setting, running on the Tk thread.
  - `actions_*.py`: request handlers per page; each exposes a module-level `ACTIONS` dict.
  - `live_*.py`: per-page state pushed to the browser; each exposes a `live()` function.
  - `static/`: HTML/CSS/JS for the page. `app.js`/`app.css` are the shell; `pages/*` are per page.
- `game.py`: Roblox window finding, screen capture, clicking and the shared walk/interaction helpers.
- `labels.py`, `labels_data.py`: OCR (rapidocr) text reading and the label catalogs it matches against.
- `points.py`: point/pixel math shared across modules.
- Feature modules (`fishing.py`, `crafter.py`, `questboard.py`, `merchant.py`, `selector.py`, `chalice.py`,
  `eden.py`, `grail.py`, etc.): one gameplay feature each, following the same shape.
- `multi_*.py`: multi-account mode (ported from M.J.JARAM). Files with the AGPL header in `NOTICE` keep that
  licence attribution; do not remove their headers.
- `*_data.py`, `*.json`: static data catalogs (auras, potion and item lists, GUI points).
- `LICENSES/`, `NOTICE`, `LICENSE`: licensing. MMacro is GPL-3.0; some multi-account files are AGPL-3.0.

## Conventions

- Pure standard library plus the pinned deps in `requirements.txt`. Do not add a dependency without updating
  that file; check the import is already used elsewhere before introducing a new library.
- Do not add comments unless asked. The existing code comments explain non-obvious *why* (timings, OCR quirks,
  Windows behaviour); match that style rather than narrating what the code does.
- Module files open with a one-line docstring describing the feature, then imports, then module-level constants
  in `UPPER_SNAKE` with short trailing comments for units or meaning (for example `EVERY_S = 60 * 60`).
- Feature modules expose small functions and a run/step entry point called by `app.py`; keep new features in the
  same shape rather than reaching into `app` globals.
- Everything that touches Tk variables or the `App` must run on the Tk thread. The web server hands work over
  via `server.on_tk(app, fn)` (see `webui/server.py`); do not touch tk state from a request thread directly.
- When adding a web UI page, register both an `actions_<page>.py` module (with its `ACTIONS` dict) and a
  `live_<page>.py` module (with its `live()`), and add the page to `PLUGINS`/`PAGE_LIVES` in
  `webui/server.py` and to the settings/actions wiring.
- Screen coordinates are fractions of the Roblox window where possible, so features work at any resolution and
  Windows scale. Follow that instead of hard-coded pixels.
- Sleeps and timeouts are deliberately generous for slow PCs (the "PC speed" slider scales them). Avoid busy
  loops; the app is multithreaded and must keep the GIL free.

## Security and secrets

- Never commit `config.json`, `logs.txt`, `.ROBLOSECURITY` cookies, Discord webhook URLs or private server
  links. These are user data under `%LOCALAPPDATA%\MMacro` and are git-ignored.
- Do not log or echo secrets. Do not introduce code that transmits account credentials anywhere except to Roblox.

## Git

- Do not commit, amend or push unless explicitly asked.
- `.venv/`, `__pycache__/` and runtime output are git-ignored; keep it that way.
