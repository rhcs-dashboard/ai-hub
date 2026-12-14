#!/usr/bin/env python3
"""
Helper script for jira-task-runner skill.

Fetches issues assigned to the current Jira user from a board (Agile API),
applies optional filters, reports active sprints and detects Figma URLs.
Nothing is hardcoded: board and filters come from CLI arguments.

Usage:
  fetch_jira_tasks.py --list-boards [--project KEY] [--board-name TEXT]
  fetch_jira_tasks.py (--board ID | --board-name TEXT) [filters] [--format json|table]

Board selection (one required):
  --board ID             Board id
  --board-name TEXT      Board name search (must match exactly one board)

Optional filters (all omitted by default; default scope = my not-done issues):
  --project KEY          Restrict board search / issues to a project key
  --fix-version VER      Exact fix version name
  --sprint VALUE         'active' for open sprints, or a sprint id
  --statuses A,B,C       Status names (replaces the default "not Done" filter)
  --priorities A,B       Priority names
  --issue-types A,B      Issue type names
  --components A,B       Component names
  --labels A,B           Labels
  --jql-extra "JQL"      Extra JQL condition appended with AND
  --format json|table    Output format (default json)

Exit codes: 0 ok, 1 error, 2 more input required (see "needsInput" in output).
"""

import sys
import os
import json
import urllib.error
import urllib.request
import urllib.parse
import base64
import re
from typing import NoReturn

PAGE_SIZE = 50
HTTP_TIMEOUT = 30  # seconds

LIST_OPTS = {
    '--statuses': 'statuses',
    '--priorities': 'priorities',
    '--issue-types': 'issue_types',
    '--components': 'components',
    '--labels': 'labels',
}
VALUE_OPTS = {
    '--board': 'board_id',
    '--board-name': 'board_name',
    '--project': 'project',
    '--fix-version': 'fix_version',
    '--sprint': 'sprint',
    '--jql-extra': 'jql_extra',
    '--format': 'format',
}


def emit(payload, code) -> NoReturn:
    print(json.dumps(payload, indent=2))
    sys.exit(code)


def _usable(value):
    """True for a real value; False for empty or an unresolved ${...} placeholder."""
    return bool(value) and not value.strip().startswith('${')


# MCP config files per agent (see scripts/setup_mcp.sh): workspace first, then global.
CONFIG_CANDIDATES = [
    '.bob/mcp.json',                    # IBM Bob
    '.mcp.json',                        # Claude Code (project scope)
    '.claude/mcp.json',                 # Claude Code (setup_mcp.sh)
    '.cursor/mcp.json',                 # Cursor
    '.vscode/mcp.json',                 # VS Code / GitHub Copilot
    '~/.bob/settings/mcp.json',
    '~/.claude.json',
    '~/.cursor/mcp.json',
]


def _jira_env_from_config(path):
    """Return the 'jira' server env dict from an MCP config file, or {}."""
    with open(path, 'r') as f:
        cfg = json.load(f)
    # VS Code uses "servers"; Bob/Claude/Cursor use "mcpServers"
    servers = cfg.get('mcpServers') or cfg.get('servers') or {}
    return (servers.get('jira') or {}).get('env') or {}


def get_config():
    # 1. Environment variables (what mcp.json.example expands from .env)
    url = os.environ.get('JIRA_URL', '').rstrip('/')
    username = os.environ.get('JIRA_USERNAME') or os.environ.get('JIRA_EMAIL')
    token = os.environ.get('JIRA_API_TOKEN') or os.environ.get('JIRA_PERSONAL_ACCESS_TOKEN')
    if _usable(url) and _usable(username) and _usable(token):
        return url, username, token

    # 2. Literal values in any agent's MCP config
    for candidate in CONFIG_CANDIDATES:
        p = os.path.expanduser(candidate)
        if not os.path.exists(p):
            continue
        try:
            env = _jira_env_from_config(p)
        except (OSError, ValueError, AttributeError):
            continue
        url = env.get('JIRA_URL', '').rstrip('/')
        username = env.get('JIRA_USERNAME') or env.get('JIRA_EMAIL')
        token = env.get('JIRA_API_TOKEN') or env.get('JIRA_PERSONAL_ACCESS_TOKEN')
        if _usable(url) and _usable(username) and _usable(token):
            return url, username, token
    return None, None, None


def parse_args(argv):
    opts = {'format': 'json', 'list_boards': False}
    i = 0
    while i < len(argv):
        arg = argv[i]
        val = argv[i + 1].strip() if i + 1 < len(argv) else None
        if arg == '--list-boards':
            opts['list_boards'] = True
            i += 1
        elif arg in VALUE_OPTS and val:
            opts[VALUE_OPTS[arg]] = val
            i += 2
        elif arg in LIST_OPTS and val:
            opts[LIST_OPTS[arg]] = [s.strip() for s in val.split(',') if s.strip()]
            i += 2
        else:
            i += 1
    if opts.get('board_id') is not None:
        try:
            opts['board_id'] = int(opts['board_id'])
        except ValueError:
            emit({'error': '--board must be a numeric board id'}, 1)
    if opts['format'] not in ('json', 'table'):
        opts['format'] = 'json'
    return opts


def jql_quote(value):
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def jql_in(field, values):
    return f'{field} in ({", ".join(jql_quote(v) for v in values)})'


def build_jql(opts):
    clauses = ['assignee = currentUser()']
    if opts.get('statuses'):
        clauses.append(jql_in('status', opts['statuses']))
    else:
        clauses.append('statusCategory != Done')
    if opts.get('project'):
        clauses.append(f'project = {jql_quote(opts["project"])}')
    if opts.get('fix_version'):
        clauses.append(f'fixVersion = {jql_quote(opts["fix_version"])}')
    if opts.get('sprint'):
        if opts['sprint'].lower() == 'active':
            clauses.append('sprint in openSprints()')
        elif opts['sprint'].isdigit():
            clauses.append(f'sprint = {opts["sprint"]}')
        else:
            clauses.append(f'sprint = {jql_quote(opts["sprint"])}')
    if opts.get('priorities'):
        clauses.append(jql_in('priority', opts['priorities']))
    if opts.get('issue_types'):
        clauses.append(jql_in('issuetype', opts['issue_types']))
    if opts.get('components'):
        clauses.append(jql_in('component', opts['components']))
    if opts.get('labels'):
        clauses.append(jql_in('labels', opts['labels']))
    if opts.get('jql_extra'):
        clauses.append(f'({opts["jql_extra"]})')
    return ' AND '.join(clauses) + ' ORDER BY priority DESC, updated DESC'


def main():
    opts = parse_args(sys.argv[1:])

    url, username, token = get_config()
    if not url or not token or not username:
        emit({
            'error': 'Jira credentials not found: set JIRA_URL, JIRA_USERNAME, JIRA_API_TOKEN '
                     'in the environment (see .env.example) or in your agent\'s MCP config (e.g. .bob/mcp.json)',
            'needsInput': 'credentials',
            'required': ['JIRA_URL', 'JIRA_USERNAME', 'JIRA_API_TOKEN']
        }, 2)

    auth = base64.b64encode(f"{username}:{token}".encode()).decode()
    headers = {'Authorization': f'Basic {auth}', 'Accept': 'application/json'}

    def get(path):
        req = urllib.request.Request(f"{url}{path}", headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors='replace')[:500]
            emit({'error': f'HTTP {e.code} from Jira', 'detail': detail}, 1)

    def find_boards():
        params = {}
        if opts.get('board_name'):
            params['name'] = opts['board_name']
        if opts.get('project'):
            params['projectKeyOrId'] = opts['project']
        found, start = [], 0
        while True:
            params.update({'startAt': start, 'maxResults': 50})
            data = get('/rest/agile/1.0/board?' + urllib.parse.urlencode(params))
            values = data.get('values', [])
            found.extend({
                'id': b['id'],
                'name': b['name'],
                'type': b.get('type'),
                'project': (b.get('location') or {}).get('projectKey')
            } for b in values)
            start += len(values)
            if data.get('isLast', True) or not values:
                return found

    # 1. Identity
    user_data = get('/rest/api/3/myself')
    account_id = user_data.get('accountId')
    display_name = user_data.get('displayName')

    # 2. Board selection (required)
    if opts['list_boards']:
        emit({'user': display_name, 'boards': find_boards()}, 0)

    board_id = opts.get('board_id')
    if board_id is None:
        if not opts.get('board_name'):
            emit({
                'needsInput': 'board',
                'message': 'No board specified. Ask the user which board to use '
                           '(pass --board <id> or --board-name <text>).',
                'boards': find_boards()
            }, 2)
        boards = find_boards()
        if not boards:
            emit({'error': f"No board found matching '{opts['board_name']}'"}, 1)
        exact = [b for b in boards if b['name'].lower() == opts['board_name'].lower()]
        if len(exact) == 1:
            boards = exact
        if len(boards) > 1:
            emit({
                'needsInput': 'board',
                'message': 'Multiple boards match; ask the user to choose one (--board <id>).',
                'boards': boards
            }, 2)
        board_id = boards[0]['id']
    board_name = get(f'/rest/agile/1.0/board/{board_id}').get('name')

    # 3. Active sprints (not all board types support sprints)
    active_sprints = []
    try:
        sprints_data = get(f'/rest/agile/1.0/board/{board_id}/sprint?state=active')
        active_sprints = [s['name'] for s in sprints_data.get('values', [])]
    except SystemExit:
        pass

    # 4. Query tasks scoped to the board (paginated)
    jql = build_jql(opts)
    issues, start = [], 0
    while True:
        params = urllib.parse.urlencode({
            'jql': jql,
            'fields': 'summary,status,priority,issuetype,sprint,fixVersions,description',
            'maxResults': PAGE_SIZE,
            'startAt': start
        })
        data = get(f'/rest/agile/1.0/board/{board_id}/issue?{params}')
        batch = data.get('issues', [])
        issues.extend(batch)
        start += len(batch)
        if not batch or start >= data.get('total', 0):
            break

    figma_pattern = re.compile(r'https?://[a-zA-Z0-9\.\-\/]*figma\.com/(?:design|file)/[^\s"\'\<\>\)\\]+')

    output_issues = []
    for issue in issues:
        fields = issue['fields']
        summary_text = fields.get('summary') or ''
        desc_text = json.dumps(fields.get('description') or '')

        found_urls = figma_pattern.findall(desc_text + ' ' + summary_text)
        cleaned_urls = list(dict.fromkeys([u.rstrip('.,;') for u in found_urls]))

        sprint_info = fields.get('sprint')
        output_issues.append({
            'key': issue['key'],
            'url': f"{url}/browse/{issue['key']}",
            'summary': summary_text,
            'type': (fields.get('issuetype') or {}).get('name', 'Task'),
            'priority': (fields.get('priority') or {}).get('name', 'Normal'),
            'status': (fields.get('status') or {}).get('name', ''),
            'fixVersions': [v['name'] for v in fields.get('fixVersions') or []],
            'sprint': sprint_info.get('name') if sprint_info else 'Backlog',
            'figmaUrls': cleaned_urls
        })

    result = {
        'user': display_name,
        'accountId': account_id,
        'jiraUrl': url,
        'boardId': board_id,
        'boardName': board_name,
        'activeSprints': active_sprints,
        'jql': jql,
        'total': len(output_issues),
        'issues': output_issues
    }

    if opts['format'] == 'table':
        print(f"{display_name} @ {board_name} (board {board_id}) - {len(output_issues)} issues")
        print(f"Active sprints: {', '.join(active_sprints) or 'none'}")
        for i in output_issues:
            print('|'.join([
                i['key'], i['priority'], i['type'], i['status'],
                ','.join(i['fixVersions']), i['sprint'],
                'FIGMA' if i['figmaUrls'] else '', i['summary'][:110]
            ]))
    else:
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
