# Ceph Dashboard PR Review Checklist

Scope: PRs to `src/pybind/mgr/dashboard` only. Distilled from the four upstream
files in [`upstream/`](upstream/README.md). Check only what the diff touches;
report violations only. Code-level rules (Carbon, standalone/signals, controllers,
tests) live in `../../ceph-dashboard-standards/SKILL.md`, which wins on conflict.
`dash-devel.rst` is partly stale (still shows `@ApiController` and Bootstrap).

## 1. Commits (`SubmittingPatches.rst`, `doc_dev_developer_guide_ai-coding-assistants.rst`)

- Title `mgr/dashboard: <imperative summary>`, ≤72 chars, blank line after. Doc-only
  commits start with `doc` (e.g. `doc/mgr/dashboard: fix typo`).
  Bad: `update X`, `bug fix`, `fix issue 99999`.
- Body explains what **and** why.
- One logical change per commit (API change and its first consumer are separate).
- `Fixes: https://tracker.ceph.com/issues/NNNNN` sits directly **before**
  `Signed-off-by:`; a URL elsewhere does not update the tracker. A regression fix
  also adds `Fixes: <sha1 of culprit>`.
- Every commit has `Signed-off-by: Real Name <email>` (`git commit -s`), real name.
- **AI agents must not add `Signed-off-by`** — only the human submitter may certify
  the DCO. A bot/AI-authored `Signed-off-by` is a `Blocker`.
- AI-assisted commits carry `Assisted-by: AGENT_NAME-AGENT_VERSION[:MODEL_NAME] [TOOL ...]`
  (e.g. `Assisted-by: IBM-Bob-v2.0.1 clangd`; basic tools like git/gcc/editors are
  not listed). Missing on evidently AI-generated work → `Nit`. Transcripts are not
  required. AI review does not replace the required human review.

## 2. PR hygiene (`SubmittingPatches.rst`)

- Targets `main`, from the author's fork.
- PR title uses the same `mgr/dashboard: …` convention and describes the whole
  set; reject GitHub's auto-title on multi-commit PRs and truncated `...` titles.
- Description summarises the PR as a whole and links the tracker issue.
- Unrelated file edits or drive-by reformatting → scope violation.
- Bug fixes that need backporting are flagged on the tracker (`Backport:` field).

## 3. Documentation (`SubmittingPatches.rst`)

- User-facing change (REST API, UI behaviour, CLI, config) must update `doc/` in
  the same PR (dashboard docs: `doc/mgr/dashboard.rst`). Missing → `Blocker`.
- Docs follow the Google Developer Documentation Style Guide.

## 4. REST API (`doc_mgr_ceph_api_index.rst`, `dash-devel.rst` §Backend)

For changes under `controllers/`, endpoint-shaping `services/`, or `openapi.yaml`.

**Contract & versioning**
- Public API is under `/api`; UI-only helpers under `/ui-api`, never consumed as
  public API.
- Versioning is mandatory and per-endpoint, `major.minor`, negotiated by
  `Accept: application/vnd.ceph.api.v<major>.<minor>+json`; unsupported major →
  `415`. Major bump = backward-incompatible (removed/renamed/retyped field, new
  required input); minor = additive only. Changing a shipped version's shape in
  place is a `Blocker`.
- Endpoint-shape changes require regenerated `openapi.yaml` (`tox -e openapi-fix`;
  `openapi-check` gates `make check`) and trigger `@ceph/api` review. Controller
  diff with no matching `openapi.yaml` change is suspect.

**HTTP semantics (`RESTController`)**

| Verb | Args | Method | Status |
| --- | --- | --- | --- |
| GET | no | `list` | 200 |
| POST | no | `create` | 201 |
| PUT | no | `bulk_set` | 200 |
| DELETE | no | `bulk_delete` | 204 |
| GET | id | `get` | 200 |
| PUT | id | `set` | 200 |
| DELETE | id | `delete` | 204 |

- Use the magic methods for CRUD; extra routes via `@RESTController.Resource` /
  `.Collection` / `@Endpoint`. Override status only deliberately
  (`MethodMap(status=…)`). JSON bodies, HTTP/1.1 semantics.
- GET must not mutate state; resource paths are nouns.
- Controllers require auth by default; `secure=False` is a security finding
  needing explicit justification.

**Errors**
- Raise, never `return`, error responses.
- Standard error body: `{"detail": str, "component": str|null, "code": str}`
  (+ `task` for async tasks). `component` set for user-facing errors; generic
  500 must not leak internals.
- Validate input early; don't re-wrap clear C++/rados errors; few exception
  handlers, each with `logger.exception()` plus context. Plain
  `ValueError`/`KeyError`/`SystemError` surface as 500 — user errors use
  `DashboardException`.
- Long read-write operations use the task mechanism, not a blocking request.

**API docs**
- Every endpoint has `@EndpointDoc` (`description` 1–2 sentences; `parameters`
  with built-in types `str/int/bool/float`, `[type]` for lists, optional nested
  params flagged with defaults; `responses` keyed by status code); controllers
  have `@ControllerDoc`/`@APIDoc`.
- New settings go in `settings.py` `Options` (default, type); CLI get/set are
  generated.

## 5. Frontend UX (`dash-devel.rst` §Frontend, i18n, Accessibility)

Styling, SCSS, Carbon and Angular-style rules: see `carbon-ui-checklist.md`.

- All user-visible text, titles and `aria-label`s are translatable
  (`$localize` / `i18n`, `i18n-title`, `i18n-aria-label`); required-field message
  is exactly `This field is required.`
- Accessibility (WCAG 2.1 A): ARIA labels/roles on actionable elements, adequate
  contrast, menus/dropdowns verified open **and** closed; a11y Cypress spec for
  new pages when practical.
- Wording: generic names (Block/Filesystem/Object, not RBD/CephFS/RGW); prefer
  Create/Delete over Add/Remove unless adding to an existing set; use
  `ActionLabelsI18n`. Forms: `cd-submit-button` (title case, right) +
  `cd-back-button` ("Cancel", left); modal secondary is "Close".
- Colors via variables, icons via the `Icons` enum; frontend errors extend
  `DashboardError`.
- `package.json` and `package-lock.json` change together (`npm ci` must pass).

## 6. Severity

- `Blocker`: missing or AI-added `Signed-off-by`; shipped API shape changed in place, no
  version bump, or no `openapi.yaml`; unauthenticated endpoint without
  justification; missing required docs; no tests for new behaviour; secrets.
- `Architecture`: wrong verb/status semantics, error shape deviation or missing
  `component`, bypassing `RESTController`/`services/`.
- `Nit`: title >72 chars or non-imperative, `Fixes:` misplaced, wording/label
  conventions, PR-description gaps, undisclosed AI assistance.
