# Setting up hebrew-anki for a user (agent instructions)

You're an agent and your user said something like "I want to use
<https://github.com/haron/anki-he-skill>". What they almost certainly mean: "make it work from
the Claude / ChatGPT **mobile app**, with no laptop involved". You do the setup once, from the
user's computer and browser; after that every card session runs in a cloud container.

Talk to the user in their language. Do as much as you can yourself; stop and hand over only for
things that need the user's hands: logins, 2FA, payment, typing a password they'd rather not
paste into chat. Drive the browser if you have a browser tool (Claude in Chrome, a built-in
browser, etc.); otherwise give the user one short step at a time and wait for "done".

## What you'll end up with

- A **private data repo** on the user's GitHub: their AnkiWeb login and settings (`.env`) plus a
  marker file. The code stays in the public `haron/anki-he-skill`; the collection itself lives on
  AnkiWeb and is downloaded into the gitignored `work/` on demand.
- A **cloud environment** in Claude Code (claude.ai/code) and/or Codex (chatgpt.com/codex) whose
  setup script installs the skill, and whose network allowlist lets it reach AnkiWeb.

First ask which they use: Claude (Pro/Max, Claude Code) or ChatGPT (Codex), or both. Set up only
those. They also need a GitHub account and an AnkiWeb account (the one their phone's Anki syncs
with). Ask for the AnkiWeb email now.

## 1. Data repo

Explain to the user, briefly: the cloud agent needs a repo of their own to start in; it holds their
AnkiWeb login, so it **must be private**. Suggested name: `anki-data`.

- If `gh auth status` works: `gh repo create anki-data --private --clone`, then `cd anki-data`.
- Otherwise have the user create an empty private repo at <https://github.com/new>, then clone it.

Fill it (replace the `<…>` placeholders; deck and note type get settled in step 2):

```sh
touch .anki-he
printf 'work/\n__pycache__/\n' > .gitignore
cat > .env <<'EOF'
ANKIWEB_USERNAME=<email>
ANKIWEB_PASSWORD=<password>
ANKI_HE_DECK=Default
ANKI_HE_MODEL=Hebrew+IPA+RU
ANKI_HE_GLOSS=Русский перевод
EOF
cat > AGENTS.md <<'EOF'
# Anki data repo

DATA repo for the `hebrew-anki` skill (https://github.com/haron/anki-he-skill): AnkiWeb login and
settings in `.env`, the `.anki-he` marker, the gitignored working copy in `work/`.

- Run `anki-he` (the skill's entry point, `~/.claude/skills/hebrew-anki/anki-he`) from this repo:
  it picks this directory as DATA by the marker. If the skill is missing:
  `git clone -q --depth 1 https://github.com/haron/anki-he-skill ~/anki-he-skill && make -C ~/anki-he-skill install`.
- Never print `.env`. Never commit `work/`.
- Deck for new cards: <deck>. Note type: <note type>.
EOF
ln -s AGENTS.md CLAUDE.md
```

Password: one line, unquoted. If the user won't paste it into chat, commit `.env` with the
placeholder and have them edit it on github.com (open the file → pencil → commit), then
`git pull`.
Never echo it back.

**Alternative, no secrets in the repo** (only if the user insists): skip `.env` and put the same
variables into the cloud environment's settings (steps 4–5). Downsides: one AnkiWeb account per
environment, and the laptop needs its own copy (`~/.local/share/anki-he/.env` or the shell
environment). `DATA/.env`, when present, wins over environment variables.

Several accounts (a partner's collection, etc.) = one data repo each, each with its own `.env`.

## 2. Check it on the laptop

Needs `git`, `make` and [uv](https://docs.astral.sh/uv/) (or `python3` with
`pip install -r requirements.txt`).

```sh
git clone -q https://github.com/haron/anki-he-skill ~/dev/anki-he-skill; make -C ~/dev/anki-he-skill install
```

Then, from inside the data repo:

```sh
~/dev/anki-he-skill/anki-he check && ~/dev/anki-he-skill/anki-he pull
```

A login error means wrong credentials; ask again.

Pick the deck and note type with the user: list them from `work/collection.anki2` (decks, note
types and their fields, note counts), suggest the obvious choice, and set `ANKI_HE_DECK`,
`ANKI_HE_MODEL`, `ANKI_HE_GLOSS` in `.env` and the last line of `AGENTS.md`. The note type needs
the fields `Hebrew`, `IPA transcription`, the gloss field (Russian translation by default) and
`Example`. If nothing fits, tell the user: adding a note type or fields is a schema change and
forces a full upload (`anki-he push --force-upload`), so all their devices must sync first. Do it
only with their go-ahead.

Commit and push everything (`.env` included, since the repo is private). Global gitignores often
hide `.env` or dotfiles, so add them explicitly and check:

```sh
git add -f .anki-he .env; git add .gitignore AGENTS.md CLAUDE.md; git ls-files; git commit -qm "anki data repo"; git push -q
```

`git ls-files` must list exactly those five files, never `work/`.

No shell on this machine? Skip this step; the first cloud session (step 6) does the same check.

## 3. Setup script (both clouds)

```sh
#!/usr/bin/env bash
set -euo pipefail
git clone -q --depth 1 https://github.com/haron/anki-he-skill ~/anki-he-skill
uv pip install -q --system --break-system-packages -r ~/anki-he-skill/requirements.txt
make -C ~/anki-he-skill install
```

It installs `anki` at setup time, so sessions don't need PyPI later; `make install` links the
skill into `~/.claude/skills`, `~/.agents/skills` and `~/.codex/skills`. The setup log ends
with `anki-he: no AnkiWeb credentials`; that's expected, since the script doesn't run inside the
data repo.

Domains to allow (sync uses POST, so allow all HTTP methods where that's a setting):

```text
ankiweb.net
sync.ankiweb.net
*.ankiweb.net
```

Plus `github.com` and PyPI (`pypi.org`, `files.pythonhosted.org`), which are normally in the
default "package managers" list. Optional: `www.pealim.com` for `anki-he tool pealim` (nikud,
stress, roots); without it the skill works as before.

## 4. Claude Code (claude.ai/code)

1. Open <https://claude.ai/code>. If GitHub isn't connected, connect it and install the Claude
   GitHub app with access to the data repo (the app's repository list on GitHub can be edited
   later, too).
2. Add an environment (environment picker → add / settings):
   - name: `anki`;
   - network access: **Custom**, the three AnkiWeb domains above, keep the default package-manager
     list included;
   - setup script: the one from step 3;
   - environment variables: none (only for the no-secrets alternative).
3. One environment serves all data repos; the repo is picked per session.

## 5. Codex (chatgpt.com/codex)

1. Open <https://chatgpt.com/codex>, connect GitHub with access to the data repo.
2. Settings → Environments → create one for the data repo (Codex ties an environment to one
   repo; several data repos need several environments):
   - setup script: the one from step 3;
   - agent internet access: **on**, allowlist = the common-dependencies preset plus the three
     AnkiWeb domains, HTTP methods: all;
   - no-secrets alternative only: AnkiWeb variables go under **environment variables**, not
     secrets (Codex secrets reach the setup script only, not the agent).

## 6. First run from the phone

Tell the user: open the Claude app → Code (or the ChatGPT app → Codex), pick the `anki`
environment and the data repo, and say "проверь anki" (or similar). The session should run
`anki-he check && anki-he pull` and report the collection size. Better yet, start that first
session yourself from the browser and watch it pass. From then on they just send words,
screenshots or voice notes, and the skill takes it from there. After each session the cards are on
AnkiWeb; the phone's Anki needs a sync to see them.

## Troubleshooting

| symptom | cause |
| --- | --- |
| skill or `anki-he` not found | setup script failed: read its log, fix, rerun |
| `no AnkiWeb credentials` | session isn't in the data repo, or no `.env` |
| login rejected | wrong AnkiWeb email/password in `.env` |
| sync times out / 403 / proxy error | AnkiWeb domains not allowed, or (Codex) only GET allowed |
| `need the 'anki' Python package` | the `uv pip install` line of the setup script failed |
| full sync required | schema change; see step 2, only with the user's go-ahead |
