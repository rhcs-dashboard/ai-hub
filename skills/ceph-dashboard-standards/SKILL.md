---
name: ceph-dashboard-standards
description: >
  Use when writing, refactoring, or reviewing code in `src/pybind/mgr/dashboard`
  (the Ceph Dashboard Python backend + Angular frontend). Do NOT use for other
  Ceph modules, repo-wide concerns, or unrelated repositories.
version: 0.1
---

`[Skill Active: ceph-dashboard-standards | v0.1]`

# mgr/dashboard Standards

AI-agent and reviewer guide for the Ceph Dashboard. Prefer **current** patterns in recent
code over legacy remnants, even where legacy still outnumbers modern.

## Scope & Authority

- Applies **only** to `src/pybind/mgr/dashboard` (Python backend + Angular `frontend/`).
- For everything repo-wide, defer to `.github/copilot-instructions.md` and the `.rst` docs it
  cites — do not restate them here. That covers: commit titles (`mgr/dashboard: <imperative>`,
  ≤72 chars, body = what+why, optional `Fixes: https://tracker.ceph.com/issues/XXXXX`),
  mandatory `Signed-off-by` via `git commit -s` (DCO), C++ style, PR/backport/licensing rules,
  and the "docs must accompany user-facing changes" policy.
- Full dev-setup lives in `doc/dev/developer_guide/dash-devel.rst` (`HACKING.rst` is a stub).

## Commands

Backend — run from `src/pybind/mgr/dashboard/`:
- Unit tests: `tox -e py3` (pass pytest args: `tox -e py3 -- <args>`)
- Lint bundle (flake8 + isort + pylint + rstcheck): `tox -e lint`
- Auto-fix (autopep8 + isort): `tox -e fix`
- OpenAPI spec check / regenerate: `tox -e openapi-check` / `tox -e openapi-fix`
  (regenerate and commit `openapi.yaml` whenever you change an endpoint's shape)
- Integration/API tests (needs a built tree): `./run-backend-api-tests.sh [tasks.mgr.dashboard...]`
- Note: there is **no mypy config in this module** — do not invent a `tox -e mypy` here.
  (mgr-wide mypy runs from `src/pybind/mgr/tox.ini`; keep new code type-clean regardless.)

Frontend — run from `src/pybind/mgr/dashboard/frontend/` (Node pinned in `.nvmrc` = v24.19.0):
- Prod build: `npm run build` (localized: `npm run build:localize`)
- Jest, one-shot + coverage: `npm run test:ci` (watch: `npm test`)
- Lint all (ESLint TS/HTML, Prettier, `tsc --noEmit`, Stylelint): `npm run lint`; auto-fix: `npm run fix`
- Type-check only: `npm run lint:tsc`
- Cypress e2e: `npm run e2e:ci` (interactive: `npm run e2e`)
- i18n extract: `npm run i18n`

## Backend Standards (Python / CherryPy)

- Import framework pieces from the `controllers` aggregator (`from . import APIRouter, …`), not
  private `_*` modules. Why: `_*` names are internal and reshuffled.
- Decorate every controller with `@APIRouter('/path', Scope.X)` (public `/api/…`) or `@UIRouter`
  (UI-only) **plus** a class-level `@APIDoc`. Reject `@Controller`/bare `@Router` (legacy, zero left).
- Subclass `RESTController` + magic methods (`list`/`create`/`get`/`set`/`delete`/`bulk_*`) for CRUD;
  add extra routes only via `@RESTController.Resource`/`.Collection`/`@Endpoint`. Why: auto verb+status.
- Annotate permissions **only** on custom `@Endpoint`/`Resource`/`Collection` methods
  (`@ReadPermission` etc.); magic CRUD methods derive theirs from the verb. New scopes go in `security.py`.
- Any response-shape change to an existing endpoint must bump `version=APIVersion(n,0)` on its
  decorator; never alter a shipped version's shape in place. Use `APIVersion.EXPERIMENTAL` for unstable.
- Controllers call `services/` (e.g. `CephService.send_command(...)`); no direct `mgr`/rados calls in a
  controller. Why: testability and reuse.
- User-facing errors raise `DashboardException(..., component='<subsys>', http_status_code=…)` with
  `component` always set (frontend keys on it); wrap low-level calls in `services/exception.py` context
  managers. Don't add new exception classes for one-off handled errors.
- Document each endpoint with `@EndpointDoc` (module-level `*_SCHEMA` dicts); return typed DTOs from
  `dashboard/model/`, not inline dicts. Standard CRUD screens use `@CRUDEndpoint` (see `controllers/ceph_users.py`).
- Annotate handler/service signatures and returns with inline type hints (no mypy runs here, so this is
  a review check); no legacy `# type:` comments or `try/except ImportError` typing shims.
- Tests subclass `ControllerTestCase`, register via `cls.setup_controllers([...])`, drive with
  `self._get/_post/...(version=…)` / `self._task_*`, and mock the cluster with `patch_orch` +
  `KVStoreMockMixin`/`CLICommandTestMixin`.
- Modern reference files: `controllers/smb.py`, `controllers/cephfs.py`, `controllers/nfs.py`,
  `controllers/ceph_users.py` (CRUD).

## Frontend Standards (Angular / Carbon)

Angular 21, TypeScript 5.9. The app is mid-migration **ng-bootstrap → IBM Carbon**
(`carbon-components-angular`). **Carbon is the target for all UI; Bootstrap/ng-bootstrap is legacy
and being removed.** All new or touched UI uses Carbon — even in a file that is still mostly
Bootstrap. `ngx-bootstrap` is fully gone — never reintroduce it. New code follows **latest Angular
practices** (standalone, signals, `OnPush`, async pipe), even where older files differ.

- New components are `standalone` with `changeDetection: OnPush` and a `cd-`-prefixed selector; model
  them on `ceph/overview/*`. Don't add `standalone: false` NgModule components (dominant today but legacy).
- Use Carbon for all widgets/layout (`cdsButton`, `cds-*`, Carbon grid, tearsheets); no Bootstrap
  classes (`btn-primary`, `row`, `col-md-*`) and no `ngb*`/`NgbModal`.
- Modals via `ModalCdsService`, not `ModalService`/`NgbModal`. Toasts via
  `NotificationService.show(...)`, never hand-rolled.
- Render tabular data with `<cd-table>` (`shared/datatable/table/`), not a raw `<table>` or bare
  Carbon `cdsTable`.
- Reuse existing `shared/` building blocks instead of new ones: components (`side-panel`, `tearsheet`,
  `wizard`, `form-modal`, `confirmation-modal`, `empty-state`, `loading-panel`, `submit-button`,
  `select`, `usage-bar`, `copy2clipboard-button`, `grafana`, cards/charts) and datatable
  (`crud-table`, `table-actions`, `table-filter`, `table-key-value`).
- Build forms with `CdFormBuilder`/`CdFormGroup` + `CdValidators` (`shared/forms/`); no raw
  `FormBuilder` or template-driven forms.
- Do HTTP through a `*.service.ts` in `shared/api/` (one per domain); don't inject `HttpClient` into a
  component.
- Consume observables with the async pipe and hold local state in signals; avoid manual `.subscribe()`
  (if unavoidable, tear down in `ngOnDestroy`). Cross-component state lives in a
  `*-resource-state.service.ts` (signals or `BehaviorSubject`), not NgRx/Redux.
- User-facing text uses `$localize\`…\`` in TS and the `i18n` attribute in templates; no bare string
  literals (ngx-translate is not used).
- SCSS uses Carbon tokens / `@use '@carbon/...'` and `cds--*` utilities, not hardcoded px/hex or
  Bootstrap utilities; keep styles scoped (global styles live in `frontend/src/styles*`).
- Reference files for Carbon/forms/i18n patterns **only** — they predate the standalone/signals switch,
  so don't copy their NgModule/manual-subscribe wiring: `ceph/rgw/rgw-bucket-resource-page/*`,
  `ceph/rgw/rgw-rate-limit/*`.

## Testing & Verification

- Backend: a controller/service change includes a `tests/` update in the same commit; an
  endpoint-shape change also updates `openapi.yaml` (`tox -e openapi-fix`). Gate: `tox -e py3` + `tox -e lint`.
- Frontend: a component change updates its co-located `.spec.ts` in the same commit; mock
  `shared/api` services (`jest.fn().mockReturnValue(of(...))`), don't make real HTTP calls.
  Gate: `npm run test:ci` + `npm run lint`.
- E2E selectors live in a `*.po.ts` page object under `cypress/e2e/**` extending `PageHelper`, not
  inline in the spec.

## Common Pitfalls & Anti-Patterns

- Writing custom CSS/px/hex or Bootstrap classes instead of Carbon tokens/components.
- Reimplementing an existing `shared/` component or `shared/api` service (table, modal, form,
  select, notifications) instead of reusing it.
- Copying legacy code: `@Controller`, raw-dict responses, `# type:` comment typing, `NgbModal`,
  `ngx-bootstrap`, template-driven forms, new `standalone: false` NgModule components.
- Injecting `HttpClient` into a component, or calling `mgr`/rados directly from a controller.
- Raising a plain exception or omitting `component=` on `DashboardException`.
- Changing a response shape without bumping `APIVersion` and regenerating `openapi.yaml`.
- Hardcoded user-facing strings (missing `$localize`/`i18n`).
- Leaking subscriptions (no `ngOnDestroy` teardown).
- Forgetting `git commit -s` (DCO) or the `mgr/dashboard:` title prefix.
