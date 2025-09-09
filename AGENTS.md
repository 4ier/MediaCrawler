# Repository Guidelines

## Project Structure & Module Organization
- Entry point: `main.py`.
- Crawlers: `media_platform/*` (one module per platform) implement `base/base_crawler`.
- Config: `config/base_config.py` (runtime flags), plus per‑platform configs.
- Core libs/models: `libs/`, `model/`, `base/`, helpers in `tools/`.
- Data/output: `store/`, `csv/`, `cache/`, `browser_data/`.
- Tests: `test/` (unittest). Docs: `docs/` (VitePress).

## Build, Test, and Development Commands
- Setup Python env: `uv sync`
- Install browsers: `uv run playwright install`
- Run locally (example): `uv run main.py --platform xhs --lt qrcode --type search`
- CLI help: `uv run main.py --help`
- Run tests: `uv run python -m unittest -v`
- Docs (VitePress): `npm run docs:dev` | `npm run docs:build`

## Coding Style & Naming Conventions
- Python ≥3.9, PEP 8, 4‑space indentation.
- Names: files/modules `snake_case.py`; classes `PascalCase`; functions/vars `snake_case`; constants `UPPER_SNAKE`.
- Use type hints for new/modified code; prefer small, cohesive modules.
- Keep side effects out of imports. Update `config/*` only when necessary and document flag changes.

## Testing Guidelines
- Framework: `unittest`.
- Location/pattern: files under `test/` named `test_*.py`; test methods start with `test_`.
- Keep tests deterministic; mock network/IO where possible. Example: `uv run python -m unittest test/test_utils.py -v`.

## Commit & Pull Request Guidelines
- Use Conventional Commits: `feat:`, `fix:`, `refactor:`, `docs:` (see git history).
- Keep subjects concise (<72 chars); include scope when helpful.
- PRs must include: clear description, rationale, reproduction steps, and `Closes #ID` when applicable. Add tests for changes to `media_platform/*`, caching, or proxy logic.
- If flags/CLI change, update README/docs and examples.

## Security & Configuration Tips
- Do not commit real cookies, tokens, or API keys. Prefer `.env` (supported via `python-dotenv`) and document required keys.
- Respect robots.txt and platform ToS; throttle per `config/base_config.py`.
- Redact sensitive values in logs. Avoid committing data in `store/`, `browser_data/`, or `csv/`.

## Agent‑Specific Instructions
- Make minimal, focused diffs aligned with this layout.
- Mirror existing patterns when adding a platform module.
- Keep unrelated formatting changes out of PRs; update docs/tests alongside code.
