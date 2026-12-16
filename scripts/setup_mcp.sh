#!/usr/bin/env bash
#
# Setup script to configure MCP servers for supported AI agents and IDEs.
# Usage: ./scripts/setup_mcp.sh [-a|--agent <agent>] [-d|--dir <target_dir>]
#
# Supported agents: bob, claude, cursor, vscode, copilot, all
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_MCP="${REPO_ROOT}/mcp.json.example"
SOURCE_ENV="${REPO_ROOT}/.env.example"

if [[ ! -f "$SOURCE_MCP" ]]; then
  echo "Error: $SOURCE_MCP not found." >&2
  exit 1
fi

show_help() {
  cat <<EOF
Usage: $0 [-a|--agent <agent>] [-d|--dir <target_dir>]

Options:
  -a, --agent <agent>       Target agent: bob (default), claude, cursor, vscode, copilot, all
  -d, --dir, --directory    Target project directory (default: current directory)
  -h, --help                Show this help message

Examples:
  $0 -a bob                          # Configure .bob/mcp.json in current directory
  $0 -a bob -d /path/to/ceph         # Configure .bob/mcp.json in /path/to/ceph
  $0 --agent all --dir /path/to/ceph # Configure all agents in /path/to/ceph
EOF
}

AGENT="bob"
TARGET_DIR="."
POSITIONAL_AGENT=""
POSITIONAL_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -a|--agent)
      if [[ $# -lt 2 ]]; then
        echo "Error: --agent requires an argument" >&2
        exit 1
      fi
      AGENT="$2"
      shift 2
      ;;
    -d|--dir)
      if [[ $# -lt 2 ]]; then
        echo "Error: --dir requires an argument" >&2
        exit 1
      fi
      TARGET_DIR="$2"
      shift 2
      ;;
    -h|--help)
      show_help
      exit 0
      ;;
    -*)
      echo "Unknown option: $1" >&2
      show_help >&2
      exit 1
      ;;
    *)
      if [[ -z "$POSITIONAL_AGENT" ]]; then
        POSITIONAL_AGENT="$1"
        AGENT="$1"
      elif [[ -z "$POSITIONAL_DIR" ]]; then
        POSITIONAL_DIR="$1"
        TARGET_DIR="$1"
      else
        echo "Unexpected argument: $1" >&2
        show_help >&2
        exit 1
      fi
      shift
      ;;
  esac
done

# Resolve absolute path for target directory
mkdir -p "$TARGET_DIR"
TARGET_DIR="$(cd "$TARGET_DIR" && pwd)"
TARGET_ENV="${TARGET_DIR}/.env"

copy_mcp() {
  local agent_name="$1"
  local target_file="$2"
  local dest_dir
  dest_dir="$(dirname "$target_file")"

  mkdir -p "$dest_dir"
  cp "$SOURCE_MCP" "$target_file"
  echo "✓ Configured MCP for ${agent_name} -> ${target_file}"
}

case "$AGENT" in
  bob)
    copy_mcp "IBM Bob" "${TARGET_DIR}/.bob/mcp.json"
    ;;
  claude)
    copy_mcp "Claude Code" "${TARGET_DIR}/.claude/mcp.json"
    ;;
  cursor)
    copy_mcp "Cursor" "${TARGET_DIR}/.cursor/mcp.json"
    ;;
  vscode|copilot)
    copy_mcp "VS Code / GitHub Copilot" "${TARGET_DIR}/.vscode/mcp.json"
    ;;
  all)
    copy_mcp "IBM Bob" "${TARGET_DIR}/.bob/mcp.json"
    copy_mcp "Claude Code" "${TARGET_DIR}/.claude/mcp.json"
    copy_mcp "Cursor" "${TARGET_DIR}/.cursor/mcp.json"
    copy_mcp "VS Code / GitHub Copilot" "${TARGET_DIR}/.vscode/mcp.json"
    ;;
  *)
    echo "Unknown agent: $AGENT" >&2
    echo "Usage: $0 [bob|claude|cursor|vscode|copilot|all] [target_directory]" >&2
    exit 1
    ;;
esac

# Create local .env if it does not exist in target directory
if [[ -f "$SOURCE_ENV" && ! -f "$TARGET_ENV" ]]; then
  cp "$SOURCE_ENV" "$TARGET_ENV"
  echo "✓ Created .env template -> ${TARGET_ENV}"
  echo "  --> Please edit .env with your personal API tokens."
fi

echo ""
echo "Next steps:"
echo "1. Fill in your secrets in .env (or export them in your shell)."
echo "2. Restart or reload your agent/IDE to connect to the MCP servers."
