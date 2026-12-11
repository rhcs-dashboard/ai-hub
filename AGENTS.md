# AGENTS.md — ai-hub authoring standards

Single source of truth for authoring, versioning, and maintaining the skills in
this hub. Applies to every agent (IBM Bob, Claude Code, Cursor, GitHub Copilot,
Codex). This repo ships only agent **skills** installed via `npx skills` — these
rules govern skill content and portability, and are enforceable in PR review.

## 1. Scope & portability (`npx skills` compatibility)

- Every skill lives at `skills/<kebab-case-name>/SKILL.md`. One skill per folder.
- YAML frontmatter `name:` MUST exactly match the directory name (kebab-case).
- `description:` MUST state **Use when …** and **Do NOT use when …** boundaries,
  so the skill does not false-trigger and waste tokens.
- Supporting docs (file maps, schemas, long examples) go in that skill's own
  `skills/<name>/references/` as real files. Never symlink outside the skill dir.
- Cross-skill references use the relative sibling path
  `../<skill-name>/SKILL.md`, with fallbacks to
  `.bob/skills/<skill-name>/SKILL.md` and `.agents/skills/<skill-name>/SKILL.md`.
  If a required dependency cannot be loaded, **stop and report** — never proceed
  degraded.
- Never commit secrets, API tokens, or machine-specific absolute paths.
- Never write temporary files outside the workspace (no `/tmp`). If a temp file is
  unavoidable, keep it under `.git/` and delete it when done.

## 2. Versioning rules (strict)

- Scheme: `vX.Y`.
  - Bump **minor** (`v0.1 → v0.2`) for rule/behavior tweaks and fixes.
  - Bump **major** (`v0.2 → v1.0`) for breaking workflow or output-format changes.
- Every skill tracks its version in **two synced places**:
  1. In `SKILL.md`: the frontmatter `version:` field AND the top activation line
     `[Skill Active: <name> | vX.Y]`. Both MUST match.
  2. In `README.md`: the skills catalog table `Version` column.
- Any substantive edit to a skill or its `references/` MUST bump the version and
  update all three locations. Pure typo fixes that do not change behavior do not
  require a bump.

## 3. README.md maintenance

- Adding, modifying (version bump), renaming, or removing a skill MUST update
  `README.md` in the **same commit/PR**.
- Keep the catalog as a Markdown table with exactly these columns:
  `Skill | Category | Version | Purpose | Depends On`.
  - `Category` is one of: `Generic`, `Ceph Dashboard`, `Ceph Service`.
  - `Depends On` lists sibling skills, or `—` if none.
- Keep install/update instructions (`npx skills add …`, `npx skills update`) and
  the `.git/info/exclude` tips accurate whenever the repo layout changes.

## 4. Skill quality & token discipline

- Keep `SKILL.md` focused and lean. Offload large file maps, schemas, and long
  examples into `references/`; link to them instead of inlining.
- Prefer deterministic checks (linters, formatters, `tox`/`npm` gates) over
  verbose prose rules.
- Skills should report **exceptions only** — omit passing checks and empty
  sections — and must not narrate routine tool calls.
- Be specific and imperative; state the **why** only when non-obvious. No filler.
- **AI attribution:** every review or audit skill MUST open its output — and any
  posted PR comment — with a banner naming the agent/tool, model, and skill
  version (`> **Reviewed by:** <Agent / Tool> (<Model>) | **Skill:** <name> vX.Y`).
  Report only the agent and exact model known from runtime context; never guess a
  model — use `model unavailable` if it is not exposed.

## 5. Commit & PR hygiene

- Use scoped conventional commits, e.g.:
  - `feat(pr-code-review): add inline diff format (v0.2)`
  - `docs(readme): sync skills catalog`
  - `chore(ceph-rgw): add multisite edge case`
- Verification checklist before finishing any change to this repo:
  - [ ] Frontmatter valid; `name` matches the directory.
  - [ ] Version bumped and synced across frontmatter `version`, the
        `[Skill Active: …]` header, and the `README.md` catalog.
  - [ ] No symlinks pointing outside a skill's own directory.
  - [ ] `README.md` catalog, install, and exclude tips are current.
  - [ ] `python3 scripts/validate_skills.py` passes with 0 errors
        (name/version sync, portability, hygiene, attribution).
  - [ ] Skill is installable: `npx skills add . --list`.
