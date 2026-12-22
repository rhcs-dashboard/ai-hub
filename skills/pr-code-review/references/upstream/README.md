# Upstream Ceph reference snapshots (dashboard only)

Verbatim copies of the only upstream documents `pr-code-review` relies on. **Do
not edit them.** Prefer the distilled
[`../ceph-review-checklist.md`](../ceph-review-checklist.md); open these only to
confirm a rule, and read just the relevant line range.

- Source: <https://github.com/ceph/ceph> (`main`), snapshot commit `5df830de555ca64313a8d12b92934bdfa27ebd86`, 2026-12-22

| Local file | Upstream path | Use for |
| --- | --- | --- |
| `SubmittingPatches.rst` | `SubmittingPatches.rst` | DCO, commit/PR title and body, `Fixes:`, backport flag, docs duty |
| `doc_dev_developer_guide_dash-devel.rst` | `doc/dev/developer_guide/dash-devel.rst` | dashboard dev guide (index below) |
| `doc_dev_developer_guide_ai-coding-assistants.rst` | `doc/dev/developer_guide/ai-coding-assistants.rst` | AI policy: no AI `Signed-off-by`, `Assisted-by` format, human review required |
| `doc_mgr_ceph_api_index.rst` | `doc/mgr/ceph_api/index.rst` | Ceph REST API standard: HTTP/JSON/JWT, mandatory per-endpoint versioning |

## `dash-devel.rst` line index

| Lines | Section |
| --- | --- |
| 758–985 | TS style, shared components, wording, UI style guide, frontend errors |
| 986–1153 | Internationalization |
| 1154–1235 | Accessibility |
| 1363–1677 | Controllers, `RESTController` verb→method→status table |
| 1678–1730 | Access restriction (`secure=False`), UI endpoints |
| 1946–1990 | Settings (`Options`) |
| 1991–2354 | Async tasks |
| 2355–2466 | REST API docs: `@EndpointDoc`, `openapi.yaml`, `tox -e openapi-check/fix` |
| 2467–2544 | Error handling in Python (standard error body) |

## Refreshing

```bash
B=https://raw.githubusercontent.com/ceph/ceph/main
curl -sL $B/SubmittingPatches.rst -o SubmittingPatches.rst
curl -sL $B/doc/dev/developer_guide/dash-devel.rst -o doc_dev_developer_guide_dash-devel.rst
curl -sL $B/doc/dev/developer_guide/ai-coding-assistants.rst -o doc_dev_developer_guide_ai-coding-assistants.rst
curl -sL $B/doc/mgr/ceph_api/index.rst -o doc_mgr_ceph_api_index.rst
```
Then update the commit/date above and bump the skill version per `AGENTS.md`.
