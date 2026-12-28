# anki-he-skill — notes for agents working on this repo

This repo IS the `hebrew-anki` skill (SKILL.md at the root), for Claude Code and Codex.
It holds code only; the user's collection lives in a separate DATA dir (see `config.py`,
`anki-he`). Never commit collections, `.env`, `state.json` or anything personal here — this
repo is public.

- `anki-he` — bash entry point; resolves DATA, picks python (`anki` installed, else `uv`).
- `ankisync.py` — AnkiWeb sync (pull/push/status/dump), backups, media mirror, snapshot.
- `anki_he.py` — dump/find/sound/show/dups/apply on the local collection.
- `fit_templates.py` + `templates/` — auto-fit card templates (no scrolling, Hebrew ×1.35,
  pure black on AnkiDroid). Idempotent. Mark secondary blocks (example, hint) with
  `class=ex` in a note type's template: on long cards they shrink first, the main lines stay big.
- `tools/` — helpers run as `anki-he tool NAME`.
- Settings: env vars listed in `config.py`; no hard-coded paths.
- `TODO.md` — ideas not done yet; add new ones there.
- `SETUP.md` — onboarding run by the user's agent: private data repo with `.env` (default:
  one place for laptop + Claude Code/Codex clouds, one repo per AnkiWeb account), setup script,
  AnkiWeb domain allowlist.

`make linter` before committing (also a prek pre-commit hook: `make githook`).
`make install` symlinks the checkout into ~/.claude/skills, ~/.agents/skills, ~/.codex/skills.
Schema changes in a user's collection (fields, note types, templates added/removed) force a
full sync — the code refuses them unless `push --force-upload`; keep it that way.
