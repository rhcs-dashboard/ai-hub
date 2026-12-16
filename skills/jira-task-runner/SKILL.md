---
name: jira-task-runner
description: >
  Use when the user wants to fetch, triage, filter (by fixVersion, sprint,
  priority, component, labels), or work on assigned Jira tickets, detect attached
  Figma designs, prioritize them, and implement fixes. Do NOT use for general code
  reviews or tasks not linked to Jira issues.
version: 0.1
metadata:
  argument-hint: "[filter: fixVersion, board, sprint, priority, labels]"
---

`[Skill Active: jira-task-runner | v0.1]`

# Jira Task Runner Skill

This skill guides the agent through querying assigned tasks from Jira using Jira MCP tools (`jira_search`, `jira_get_agile_boards`, `jira_get_sprints_from_board`, `jira_get_sprint_issues`, `jira_get_issue`), applying user-specified filters (such as `fixVersion`, `sprint`, `priority`, `component`, `labels`), detecting attached Figma design links, ranking them by priority, and systematically implementing, testing, and resolving the issues using Angular, IBM Carbon, and Figma MCP.

---

## Workflow Steps

### Step 1: Verify Jira Configuration & Identity

1. Verify that Jira MCP tools are available (`jira_search`, `jira_get_agile_boards`, `jira_get_user_profile`).
2. Validate authentication and obtain the current user's profile using `jira_get_user_profile` (`user_identifier: "me"`).
3. If credentials are not configured, guide the user to set `JIRA_URL`, `JIRA_USERNAME`, and `JIRA_API_TOKEN` in their `.env` file (see `.env.example`).

---

### Step 2: Identify the Target Board or Project

No board, project, or filter is hardcoded.

1. If the user provided a board URL, name, or ID, use `jira_get_board_issues` or `jira_get_sprints_from_board`.
2. If the user provided a project key, use `jira_search` with JQL scoped to that project.
3. If not specified, query available boards using `jira_get_agile_boards` or search recent projects using `jira_search_projects`. Prompt the user via `ask_followup_question` if multiple boards or projects are found.

---

### Step 3: Apply Filter Criteria & Query Assigned Tasks

You can query Jira either via direct Jira MCP tools (`jira_search`, `jira_get_sprint_issues`) or using the bundled CLI helper (`python3 scripts/fetch_jira_tasks.py`, relative to this skill folder; it reads `JIRA_URL`, `JIRA_USERNAME`, `JIRA_API_TOKEN` from the environment).

**Default Base JQL**:
```jql
assignee = currentUser() AND statusCategory != Done ORDER BY priority DESC, updated DESC
```

Add filters **only** when requested by the user:

| User criterion | JQL Clause |
| --- | --- |
| Fix version | `AND fixVersion = "<exact name>"` |
| Active sprint | `AND sprint in openSprints()` |
| Specific sprint | `AND sprint = "<sprint-name-or-id>"` |
| Priority | `AND priority in (<A, B>)` |
| Issue type | `AND issuetype in (<Bug, Task, Story>)` |
| Component | `AND component in (<ComponentA, ComponentB>)` |
| Labels | `AND labels in (<label1, label2>)` |
| Specific status | `AND status in (<"In Progress", "To Do">)` |
| Project | `AND project = "<KEY>"` |

**Extract Key Details for Each Ticket**:
- **Key & Link**: e.g., `[PROJ-1234](https://<domain>/browse/PROJ-1234)`
- **Summary & Type**: Bug, Task, Story
- **Fix Versions**: List of target fix releases
- **Priority**: Blocker, Critical, Major, Normal/Medium, Minor
- **Status**: Current workflow state
- **Sprint**: Active sprint name or Backlog
- **Figma Design Badge**: Detect if ticket description or custom fields contain Figma URLs (`figma.com/design/...` or `figma.com/file/...`). Tag with 🎨 **Figma Design**.

---

### Step 4: Present Prioritized Summary to User

Display the retrieved tickets grouped by priority:
- 🚨 **Blocker / Critical**
- 🔴 **Major**
- 🟡 **Normal / Medium**
- 🟢 **Minor / Trivial**

Indicate whether a Figma design is linked (e.g., `🎨 [Figma Design](<url>)`).
Prompt the user to confirm which ticket they want to work on first, or proceed with the highest-priority ticket if instructed.

---

### Step 5: Implement the Fix & Design

When working on a selected ticket:

1. **Fetch Full Details & Scan for Figma Links**:
   - Use `jira_get_issue` (with `include: "comments"`) to retrieve description, comments, and attachments.
   - Regex scan for any Figma URLs: `https?://(www\.)?figma\.com/(design|file)/[^\s"')]+`

2. **If a Figma Design Link is Found**:
   - Delegate to the sibling skill [`../figma-design-mcp/SKILL.md`](../figma-design-mcp/SKILL.md).
   - Use Figma MCP tools (`figma_navigate`, `figma_get_selection`, `figma_execute`) to inspect the target frame.
   - Extract Auto Layout, spacing, typography, tokens, and component variants.
   - Map visual elements to IBM Carbon Angular / Carbon styles (`cds--*` tokens and Carbon Angular components).
   - Check existing workspace Angular components and services to reuse before creating new code.

3. **If No Figma Design Link is Found**:
   - Inspect workspace Angular/TypeScript/SCSS code matching the issue description and acceptance criteria.
   - Plan minimal, clean code diffs adhering to project architecture.

4. **Branching**:
   - Suggest or create a feature/fix branch (e.g., `git checkout -b fix/PROJ-1234-summary`).

5. **Implement & Validate**:
   - Implement the solution using Angular, TypeScript, Reactive Forms, and Carbon design tokens.
   - Ensure WCAG 2.2 accessibility (ARIA labels, focus states, keyboard navigation).
   - Execute project linter, unit tests (`ng test` / `tox`), and build checks.

6. **Report & Jira Transition**:
   - Summarize the code changes and components created/reused.
   - Transition ticket status via `jira_transition_issue` (e.g., to `In Progress` $\rightarrow$ `In Review` / `Done`) and post a progress comment with `jira_add_comment` when requested.
