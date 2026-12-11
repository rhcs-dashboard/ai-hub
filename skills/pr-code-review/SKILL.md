---
name: pr-code-review
description: >
  Use when asked to review a GitHub PR, git diff, or staged changes.
  Do NOT use for writing new features from scratch.
version: 0.4
---

## Activation Check
Start your first line with: `[Skill Active: pr-code-review | v0.4]`

## AI Attribution (required)
Immediately under the `[Skill Active: ...]` line, every review MUST open with this
banner:

> **Reviewed by:** <Agent / Tool> (<Model>) | **Skill:** pr-code-review v0.4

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

> **Reviewed by:** <Agent / Tool> (<Model>) | **Skill:** pr-code-review v0.4

**Summary:** <1 sentence on what the PR changes>
**Verdict:** `Approve` | `Approve with nits` | `Request changes`

### Inline Comments

For every finding, use this exact format ordered by severity (`Blocker` → `Architecture` → `Nit`):

- **`<relative/path/to/file>:<line>`** `[Blocker | Architecture | Nit]` — <Concise explanation of the issue and why it matters.>
  - **Fix:** <Concrete 1-line fix or short fenced code suggestion.>

### Commit & Scope Checks (include ONLY if violated)
- Flag only if commit subject (`mgr/dashboard: <imperative>`), `Signed-off-by`, or PR scope (unrelated file edits) fails.

## Posting to GitHub (when `gh` is authenticated)

Use only the standard `gh` CLI. **Never create helper scripts, and never write
JSON payloads or diff files to `/tmp` or anywhere on disk.**

### 1. Authentication gate
- Run `gh auth status` before posting.
- If authenticated **and** the user did not ask for a local-only review **and**
  you are reviewing a real PR (`<num>`): post the review to GitHub after
  generating it, then also print the concise summary in chat.
- If not authenticated, or reviewing a local `git diff` with no PR, or the user
  asked for a local-only review: output the review in chat only and **skip
  posting without failing** (do not narrate the skip).

### 2. Posting method (single atomic call, stdin only)
Post the top-level comment and every inline comment in one request by piping the
JSON over **stdin** into `gh api` — no temp files:

```bash
gh api --method POST repos/<owner>/<repo>/pulls/<num>/reviews --input - <<'JSON'
{
  "event": "COMMENT",
  "body": "<top-level body — see below>",
  "comments": [ { "path": "...", "line": 42, "side": "RIGHT", "body": "..." } ]
}
JSON
```

- Always use `"event": "COMMENT"`. Never `APPROVE` or `REQUEST_CHANGES` — an AI
  review must never approve or block a PR. Put the suggested verdict in `body`.
- Get `<owner>`, `<repo>`, `<num>` from the PR context (e.g. `gh pr view <num>
  --json url,headRepositoryOwner,headRepository` or the known PR reference).

### 3. Payload & attribution rules
- **Top-level `body`** starts with the attribution banner
  `> **Reviewed by:** <Agent / Tool> (<Model>) | **Skill:** pr-code-review v0.4`,
  then the 1-sentence summary, the verdict, and any general / commit / scope /
  out-of-diff findings (each with its `file:line` reference).
- **Each `comments` entry** includes `path`, `line` (a new-file line number that
  appears in the PR diff hunk), `side: "RIGHT"`, and a concise `body` that starts
  with `_[AI Review: <Agent / Tool> / <Model>]_` followed by the severity tag
  (`[Blocker | Architecture | Nit]`) and an actionable fix.
- **Only attach inline comments to lines present in the PR diff hunk.** Any
  finding targeting a line outside the hunk is folded into the top-level `body`
  with its `file:line` reference instead.
- If GitHub rejects an inline comment with **HTTP 422**, fold that finding into
  the top-level `body` (with `file:line`) and **retry the call once** without the
  invalid inline entry.
- **Zero findings:** post only the top-level `body` with `"comments": []`.

### 4. After posting
- Print the review URL returned by `gh api` (the `html_url` field) alongside the
  concise chat summary.
