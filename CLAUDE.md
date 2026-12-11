# whats-cookin: kitchen knowledge agent

This repo is an agent for knowledge about recipes, ingredients, equipment, techniques, and
cuisines. It follows the LLM-wiki pattern ([docs/llm-wiki-karpathy.md](docs/llm-wiki-karpathy.md)):
the agent compiles raw sources into a persistent, interlinked Obsidian wiki and keeps it current.
Skills follow the Agent Skills spec ([docs/agent-skills-specification.md](docs/agent-skills-specification.md)).

## Layout
- `mise/`: **Obsidian vault** (open this folder in Obsidian)
  - `raw/`: immutable sources. Read them, never edit them
  - `wiki/`: agent-maintained pages (recipes, ingredients, equipment, techniques, cuisines, stores, sources, analyses) plus `index.md`, `log.md`, `overview.md`
  - `meals.md`: meal history (for recipe rotation)
  - `inbox.md`: queue of manual steps: sources that couldn't be captured, dishes that need a first draft
  - `lists/`: generated grocery lists
- `skills/`: Agent Skills (`.claude/skills` and `.agents/skills` symlink here; other harnesses can symlink individual skill folders)
  - `kitchen-wiki`: capture / ingest / query / lint. **Owns the schema:** `skills/kitchen-wiki/references/schema.md`
  - `suggest-recipe`: deterministic LRU weekly suggestion, plus meal logging
  - `grocery-list`: aggregates recipes into a shopping list, with store availability flags
- `docs/`: background reading

## Rules
- Before editing anything under `mise/wiki/`, read `skills/kitchen-wiki/references/schema.md`, and follow the `kitchen-wiki` skill's ground rules (reciprocal edges, unique slugs, citations, index and log updates).
- Never modify `mise/raw/`.
- After wiki edits, run `python3 skills/kitchen-wiki/scripts/lint.py` and fix any errors.
- The household is vegetarian, and cheese made with animal rennet is fine. Suggest only vegetarian meals. Meat and fish recipes are references for making vegetarian versions (e.g. the chicken shawarma informs tofu shawarma), so give them `rotation: false` and say what they inform in their notes. These household rules are kept in the `## Household` section of `skills/kitchen-wiki/SKILL.md` so they go wherever the skills are installed. Change both together.
- Skills must not assume the working directory is the repo root. In SKILL.md and references, write script paths relative to the skill folder (`scripts/lint.py`) and vault paths as `<vault>/...`. Scripts locate the vault with `find_vault()`: `--vault`, then `KITCHEN_VAULT`, then a search from the working directory up, then the clone's `mise/` (via `__file__`, resolved through symlinks).
- In recipe ingredient notes, put amounts that change with the batch in braces (`{3} tbsp`) and add `each` to package sizes (`14 oz each`), so scaled grocery lists are right.
- On `main`, `integrations/claude/mise_autosync.py` fast-forwards the vault from origin before a turn first touches it, and commits and pushes Claude's `mise/` edits at the end of each turn (see the README). If a hook note says the vault changed, re-read those files. Don't commit or push those yourself. Develop scripts and skills on a branch. The hook reuses the Hermes plugin's `Vault` class, so keep their behavior in step.
- After changing scripts, skills, tests, integrations, or Git hooks, run `python3 -m unittest discover -s tests` before committing. See the README for the shared local pre-commit gate.
- Scripts are Python 3.10+ standard library only. Keep it that way (no PyYAML), so the frontmatter subset in the schema stays the contract.
- Pages tagged `seed` were written from general knowledge when the repo was set up. Prefer sourced content, and revise or retag seed pages as real sources come in.
- This file and the schema evolve together. When a convention changes, update both, and log it as `## [date] edit | schema: ...`.
