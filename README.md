# ai-hub

A portable collection of agent **skills** for working on the
[Ceph Dashboard](https://github.com/ceph/ceph) (`src/pybind/mgr/dashboard`).
Everything installs through [`npx skills`](https://www.npmjs.com/package/skills) —
no custom sync scripts, no external symlinks.

## Structure

```
skills/
├── ceph-dashboard-standards/   # The mgr/dashboard coding + review standards
│   └── SKILL.md
└── pr-code-review/             # PR / diff review workflow (loads the standards)
    └── SKILL.md
```

Each skill is a self-contained directory with a `SKILL.md` carrying YAML
frontmatter (`name`, `description`) and a `[Skill Active: <name> | v0.1]`
activation header. Any skill-specific docs live inside that skill's own
`references/` subfolder as real files — never as symlinks pointing outside the
skill directory, so `npx skills add` always copies them intact.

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
