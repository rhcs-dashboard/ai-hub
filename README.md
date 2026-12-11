# ai-hub

A portable collection of agent **skills** for working on the
[Ceph Dashboard](https://github.com/ceph/ceph) (`src/pybind/mgr/dashboard`).
Everything installs through [`npx skills`](https://www.npmjs.com/package/skills) —
no custom sync scripts, no external symlinks.

## Structure

Each skill is a self-contained directory with a `SKILL.md` carrying YAML
frontmatter (`name`, `description`, `version`) and a `[Skill Active: <name> | vX.Y]`
activation header. Any skill-specific docs live inside that skill's own
`references/` subfolder as real files — never as symlinks pointing outside the
skill directory, so `npx skills add` always copies them intact.

Authoring, versioning, and maintenance standards live in
[`AGENTS.md`](AGENTS.md) (the single source of truth for all agents).

## Skills catalog

| Skill | Category | Version | Purpose | Depends On |
| --- | --- | --- | --- | --- |
| [`ceph-dashboard-standards`](skills/ceph-dashboard-standards/SKILL.md) | Ceph Dashboard | v0.1 | Coding + review standards for `src/pybind/mgr/dashboard` (Python backend + Angular frontend). | — |
| [`pr-code-review`](skills/pr-code-review/SKILL.md) | Ceph Dashboard | v0.4 | Review a PR / diff against the dashboard standards, emit concise severity-ordered findings with an AI attribution banner, and post them to the PR via `gh` when authenticated. | `ceph-dashboard-standards` |

When you add, bump, rename, or remove a skill, update this table in the same
commit (see `AGENTS.md` §3).

## Validation

Every skill is checked against the conventions in [`AGENTS.md`](AGENTS.md) by a
zero-dependency, stdlib-only validator. Run it before you commit:

```bash
python3 scripts/validate_skills.py          # must report 0 errors
npx skills add . --list                     # confirm the CLI discovers all skills
```

The validator dynamically discovers every skill under `skills/` (no hardcoded
names) and enforces: kebab-case dir ↔ frontmatter `name`, a non-empty
`description` with a `Do NOT` boundary, three-way version sync (frontmatter ↔
`[Skill Active: … | vX.Y]` header ↔ this README's catalog), `npx skills`
portability (no broken or escaping symlinks, no dangling `references/` or
`../<sibling>/SKILL.md` links), hygiene/safety (no hardcoded `/home`/`/Users`
paths or leaked secrets), and the AI attribution banner on review/audit skills.

Useful flags: `--base-ref <ref>` (warn when a skill changed without a version
bump), `--github-actions` (emit `::error`/`::warning` annotations),
`--strict-warnings` (exit non-zero on warnings too).

The same checks run in CI on every pull request and push to `main` via
[`.github/workflows/validate-skills.yml`](.github/workflows/validate-skills.yml).

## Install / update

Run these from inside the target repo (e.g. your `ceph/ceph` checkout). The
`-a` flag selects the agent target — supported values include `bob` (IBM Bob),
`claude` (Claude Code), `cursor`, `copilot` (GitHub Copilot), and `codex`.

```bash
# Install (IBM Bob shown; swap -a for your agent)
npx skills add <repo-path-or-url> -a bob -y

# Update previously installed skills
npx skills update
```

`<repo-path-or-url>` can be a local path to this repo or its Git URL.

## Keep the target repo's `git status` clean

`npx skills` writes installed skills into agent-specific folders in the target
repo. Add these three lines to the target repo's `.git/info/exclude` so upstream
repos like `ceph/ceph` stay clean (this is local-only and never committed):

```
.bob/
.agents/
skills-lock.json
```
