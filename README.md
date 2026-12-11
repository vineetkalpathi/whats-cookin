# whats-cookin

A personal kitchen knowledge base that an LLM agent maintains: recipes, ingredients, equipment,
techniques, and cuisines (with spice profiles), stored as an interlinked Obsidian wiki. The agent
also has skills for weekly recipe suggestions and grocery lists.

## Quick start
1. Open `mise/` as a vault in Obsidian (*Open folder as vault*). The graph view is color-coded by
   page type.
2. Start Claude Code (or another agent that reads `AGENTS.md`) in this repo, and try:
   - *"Ingest this recipe: <url or pasted text>"*, or drop a file in `mise/raw/` and say *"ingest raw/<file>"*
   - *"What can I substitute for asafoetida?"* / *"What defines Mexican spice profiles?"*
   - *"What should I cook this week?"*, then *"We made it, log it"*
   - *"Make a grocery list for chana masala and tacos, Trader Joe's"*
   - *"Lint the wiki"*

## Graph model
Nodes: **recipes, ingredients, equipment, techniques, cuisines**, plus stores, sources, and analyses.
Edges (stored in frontmatter, with back-references on both ends):
ingredient→recipe, equipment→recipe, technique→recipe, recipe→cuisine, ingredient→cuisine,
equipment↔technique, ingredient→substitute, store→ingredient availability.
Full spec: [`skills/kitchen-wiki/references/schema.md`](skills/kitchen-wiki/references/schema.md).

## Skills
| Skill | What it does | Script |
|---|---|---|
| `kitchen-wiki` | capture links/PDFs/videos, ingest sources, answer queries, lint | `scripts/capture.py`, `scripts/lint.py` |
| `suggest-recipe` | least-recently-eaten cuisine → least-recently-eaten recipe, deterministic weekly tie-break | `scripts/suggest.py`, `scripts/log_meal.py` |
| `grocery-list` | sums quantities across recipes, groups by store section, flags store availability | `scripts/grocery_list.py` |

All scripts use only the Python 3.10+ standard library. Optional: `yt-dlp` for YouTube transcripts (`brew install yt-dlp`).

**Other harnesses (e.g. Hermes on a server):** clone the repo and symlink each skill folder
into the harness's skills directory, pointing at `skills/<name>` in the clone:
```sh
for s in kitchen-wiki suggest-recipe grocery-list; do
  ln -s ~/whats-cookin/skills/$s ~/.hermes/skills/$s
done
```
Set `KITCHEN_VAULT=~/whats-cookin/mise` in the harness's environment. Without it, the scripts
still find the clone's `mise/` through the symlinks. The household rules are in
`skills/kitchen-wiki/SKILL.md`, so they apply even where `AGENTS.md` isn't loaded.

**Web Clipper (optional):** for paywalled or logged-in sites, import the templates in `skills/kitchen-wiki/assets/web-clipper-*.json` into Obsidian Web Clipper. Setup is in [`references/capture.md`](skills/kitchen-wiki/references/capture.md).

## Local commit checks

Enable the tracked Git hook once per clone (check `git config --show-origin --get core.hooksPath`
first if you already use hooks, so you don't replace them unintentionally):

```sh
git config --local core.hooksPath .githooks
```

The hook runs Mise lint for changes under `mise/` and the full `unittest` suite for changes under
`skills/`, `scripts/`, `integrations/`, `tests/`, or `.githooks/`. It runs both for mixed commits,
checks the proposed commit rather than unstaged edits, and blocks the commit on failure. Lint
findings that don't cause a nonzero exit are advisory. This applies to manual commits and any
harness using Git in the configured clone, including the Hermes Mise autosync plugin.

This local hook does not run on push or on a retry of an already-created commit. New clones need
their own setup; this hook does not replace required CI checks.

## Claude Code autosync of `mise/`

`.claude/settings.json` turns on hooks (`integrations/claude/mise_autosync.py`) that pull the
vault before a turn first uses it, and commit and push the `mise/` edits Claude makes at the end
of each turn, so Claude and the Hermes server see each other's changes. This is the local
counterpart of the Hermes plugin, and it uses the same Git safety rules (`Vault.pull()` and
`Vault.sync()`).

- **Pull on first touch:** before the first tool call in a turn that touches `mise/` or the
  kitchen skills (Read/Edit/Write/Grep/Glob on those paths, a Bash command that mentions them,
  or loading a kitchen skill), the hook fast-forwards local `main` from origin, at most once per
  turn (tracked by the prompt id, cleared at Stop, expiring after 10 minutes). Turns that never
  touch the vault run no Git. Fetches are throttled to one a minute. Claude is told which
  `mise/` files changed so it re-reads them. If the pull can't fast-forward (diverged, local
  edits would be overwritten, fetch failed, not on `main`), nothing changes and Claude gets a
  one-line note that the vault may be stale. The pull never blocks the tool call. A Grep or
  Glob with no path searches the repo root, which counts as a touch.

- **What gets committed:** only files Claude wrote under `mise/`, with Write/Edit, or by running
  `capture.py`, `log_meal.py` or `grocery_list.py` as `python3 /full/path/script.py ...`. A file
  is skipped if it changed again after Claude wrote it. Edits from Obsidian or other apps,
  files outside `mise/`, and anything you staged yourself are never committed.
- **When:** only on local `main`, and not during a merge, rebase, cherry-pick or bisect. Records
  are kept per session in `.git/claude-mise-autosync/`, so edits made on another branch are
  retried once you're back on `main`.
- **Checks:** the commit goes through the pre-commit gate (enable it as above). If lint fails,
  Claude is asked once to fix it before finishing the turn.
- **Push:** fast-forward only, to the pinned GitHub remote. It never forces, rebases or merges.
  If local `main` has commits of your own that aren't pushed, or `origin/main` has moved on, it
  doesn't push and shows a notice. A failed push leaves the commit in place, and it's pushed with
  the next synced edit, or by you.
- **Turn it off:** `MISE_AUTOSYNC=0` disables both the pull and the commit/push. Set it in your shell, or under `env` in
  `.claude/settings.local.json` (hook settings from different files are merged, so you can't
  remove these hooks by overriding them).

## Roadmap
- Pantry and fridge inventory from photos, receipts, and user input, so grocery lists skip items on hand
- Search tooling (e.g. `qmd`) once the wiki outgrows `index.md`
