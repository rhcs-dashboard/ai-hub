---
name: pr-code-review
description: >
  Use when asked to review a GitHub PR, git diff, or staged changes.
  Do NOT use for writing new features from scratch.
version: 0.3
---

## Activation Check
Start your first line with: `[Skill Active: pr-code-review | v0.3]`

## AI Attribution (required)
Immediately under the `[Skill Active: ...]` line, every review MUST open with this
banner:

> **Reviewed by:** <Agent / Tool> (<Model>) | **Skill:** pr-code-review v0.3

For any standalone, pasted, or GitHub-posted review or inline comment (including
anything posted via `gh`), prefix it with the compact header:

`_[AI Review: <Agent / Tool> / <Model>]_`

**No guessing (strict):**
- Report only the agent/harness (e.g., IBM Bob, Claude Code, Cursor, GitHub
  Copilot, Codex) and the exact model name known from runtime/system context.
- Never fabricate or guess a model name or version. If the exact model is not
  exposed in context, write `model unavailable` (or omit the `(<Model>)`
  parenthetical) instead of guessing.

## Setup & Diff Retrieval
1. Read `../ceph-dashboard-standards/SKILL.md` first (fallback: `.bob/skills/ceph-dashboard-standards/SKILL.md` or `.agents/skills/ceph-dashboard-standards/SKILL.md`). If missing, stop and report the missing skill.
2. Fetch the patch without modifying tracked files:
   - Try `gh pr diff <num>` (and `gh pr view <num> --json commits` if needed).
   - If `gh` fails or returns 401, fetch the `.patch` URL directly to stdout:
     `curl -sL https://patch-diff.githubusercontent.com/raw/<owner>/<repo>/pull/<num>.patch`
   - **Never write files to `/tmp` or outside the workspace.** If a patch is too large for stdout, write it temporarily to `.git/.pr-review.patch`, read it from there, and delete it when done.
3. Inspect surrounding local code only when needed to verify types, shared components, or callers.

## Output Rules (Strict)
- **Exceptions only:** Do NOT list passing checks, empty categories, or "No custom CSS added" sections. Omit any section that has no findings.
- **No tool narration:** Do not mention `gh` 401s, fallback URLs, or skipped local test runs unless they prevented reviewing part of the diff.
- **Keep it tight:** Max 1-sentence summary, max 2–3 sentences per inline comment, and actionable fixes only.

## Output Format

> **Reviewed by:** <Agent / Tool> (<Model>) | **Skill:** pr-code-review v0.3

**Summary:** <1 sentence on what the PR changes>
**Verdict:** `Approve` | `Approve with nits` | `Request changes`

### Inline Comments

For every finding, use this exact format ordered by severity (`Blocker` → `Architecture` → `Nit`):

- **`<relative/path/to/file>:<line>`** `[Blocker | Architecture | Nit]` — <Concise explanation of the issue and why it matters.>
  - **Fix:** <Concrete 1-line fix or short fenced code suggestion.>

### Commit & Scope Checks (include ONLY if violated)
- Flag only if commit subject (`mgr/dashboard: <imperative>`), `Signed-off-by`, or PR scope (unrelated file edits) fails.
