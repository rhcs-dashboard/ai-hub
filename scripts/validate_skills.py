#!/usr/bin/env python3
"""Validate the ai-hub skills repository.

Zero third-party dependencies (Python 3 stdlib only). Dynamically discovers
every skill under skills/ and enforces this repo's conventions (see AGENTS.md):
frontmatter schema, kebab-case names, three-way version sync, npx-skills
portability, hygiene/safety, and review/audit attribution.

Usage:
    python3 scripts/validate_skills.py [--base-ref <ref>]
                                       [--github-actions] [--strict-warnings]

Exit code 0 when there are no errors, 1 otherwise.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(REPO_ROOT, "skills")
README = os.path.join(REPO_ROOT, "readme")  # case-fixed below

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
VERSION_RE = re.compile(r"^v?(\d+\.\d+)$")
ACTIVATION_RE = re.compile(r"\[Skill Active:\s*([a-z0-9-]+)\s*\|\s*v(\d+\.\d+)\]")
KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):\s?(.*)$")
BLOCK_SCALAR = {">", "|", ">-", "|-", ">+", "|+", ""}

USER_PATH_RE = re.compile(r"(?:/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+)/")
SECRET_RES = [
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("GitHub fine-grained PAT", re.compile(r"github_pat_[A-Za-z0-9_]{22,}")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]
REF_SIBLING_RE = re.compile(r"\.\./([a-z0-9-]+)/SKILL\.md")
REF_LOCAL_RE = re.compile(r"(?<![\w./])references/[A-Za-z0-9._/-]+")
REVIEW_NAME_RE = re.compile(r"review|audit")
BANNER_RE = re.compile(r">\s*\*\*Reviewed by:\*\*.*\*\*Skill:\*\*", re.DOTALL)
MAX_DESC = 1024
MAX_LINES = 500


class Report:
    def __init__(self, github_actions: bool):
        self.errors: list[tuple[str, str]] = []
        self.warnings: list[tuple[str, str]] = []
        self.gha = github_actions

    def error(self, path: str, msg: str) -> None:
        self.errors.append((path, msg))

    def warn(self, path: str, msg: str) -> None:
        self.warnings.append((path, msg))

    def _rel(self, path: str) -> str:
        try:
            return os.path.relpath(path, REPO_ROOT)
        except ValueError:
            return path

    def emit(self) -> None:
        for path, msg in self.errors:
            rel = self._rel(path)
            if self.gha:
                print(f"::error file={rel}::{msg}")
            print(f"ERROR  {rel}: {msg}", file=sys.stderr)
        for path, msg in self.warnings:
            rel = self._rel(path)
            if self.gha:
                print(f"::warning file={rel}::{msg}")
            print(f"WARN   {rel}: {msg}", file=sys.stderr)


def find_readme() -> str:
    for name in ("README.md", "readme.md"):
        p = os.path.join(REPO_ROOT, name)
        if os.path.exists(p):
            return p
    return os.path.join(REPO_ROOT, "README.md")


def parse_frontmatter(text: str) -> dict | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None
    fm = lines[1:end]
    data: dict[str, str] = {}
    i = 0
    while i < len(fm):
        m = KEY_RE.match(fm[i])
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2)
        if val.strip() in BLOCK_SCALAR:
            block: list[str] = []
            i += 1
            while i < len(fm):
                nxt = fm[i]
                if nxt.strip() == "":
                    i += 1
                    continue
                if nxt[:1].isspace():
                    block.append(nxt.strip())
                    i += 1
                else:
                    break
            data[key] = " ".join(block).strip()
        else:
            data[key] = val.strip()
            i += 1
    return data


def norm_version(raw: str) -> str | None:
    if raw is None:
        return None
    m = VERSION_RE.match(raw.strip())
    return m.group(1) if m else None


def parse_readme_catalog(path: str, rep: Report) -> dict[str, str]:
    """Return {skill_name: version} from the README catalog table."""
    catalog: dict[str, str] = {}
    if not os.path.exists(path):
        rep.error(path, "README not found")
        return catalog
    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()
    header_idx = None
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("|") and "Skill" in line and "Version" in line:
            header_idx = idx
            break
    if header_idx is None:
        rep.error(path, "no skills catalog table (| Skill | ... | Version | ...) found")
        return catalog
    for line in lines[header_idx + 2:]:  # skip header + separator row
        if not line.lstrip().startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        name_m = re.search(r"`([a-z0-9-]+)`", cells[0])
        ver_m = re.search(r"v(\d+\.\d+)", cells[2])
        if not name_m:
            continue
        name = name_m.group(1)
        catalog[name] = ver_m.group(1) if ver_m else ""
    return catalog


def git_show(ref: str, rel_path: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", REPO_ROOT, "show", f"{ref}:{rel_path}"],
            capture_output=True, text=True, check=False,
        )
        return out.stdout if out.returncode == 0 else None
    except OSError:
        return None


def git_changed(ref: str, rel_dir: str, rep: Report) -> set[str] | None:
    try:
        out = subprocess.run(
            ["git", "-C", REPO_ROOT, "diff", "--name-only", ref, "--", rel_dir],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return None
    if out.returncode != 0:
        rep.warn(rel_dir, f"--base-ref: cannot diff against '{ref}' ({out.stderr.strip()})")
        return None
    return {p for p in out.stdout.splitlines() if p.strip()}


def check_symlinks_and_refs(skill_dir: str, name: str, text: str, rep: Report) -> None:
    skill_abs = os.path.realpath(skill_dir)
    for root, dirs, files in os.walk(skill_dir):
        for entry in dirs + files:
            full = os.path.join(root, entry)
            if os.path.islink(full):
                if not os.path.exists(full):
                    rep.error(full, "broken symlink")
                    continue
                target = os.path.realpath(full)
                if os.path.commonpath([target, skill_abs]) != skill_abs:
                    rep.error(full, f"symlink points outside its skill folder -> {target}")
    skill_md = os.path.join(skill_dir, "SKILL.md")
    for m in REF_SIBLING_RE.finditer(text):
        sibling = m.group(1)
        if not os.path.exists(os.path.join(SKILLS_DIR, sibling, "SKILL.md")):
            rep.error(skill_md, f"references missing sibling skill '../{sibling}/SKILL.md'")
    for m in REF_LOCAL_RE.finditer(text):
        ref = m.group(0).rstrip("/.,);:`")
        if not os.path.exists(os.path.join(skill_dir, ref)):
            rep.error(skill_md, f"references missing local file '{ref}'")


def check_hygiene(skill_dir: str, rep: Report) -> None:
    for root, _dirs, files in os.walk(skill_dir):
        for fname in files:
            full = os.path.join(root, fname)
            if os.path.islink(full):
                continue
            try:
                with open(full, encoding="utf-8", errors="replace") as fh:
                    content = fh.read()
            except OSError:
                continue
            if USER_PATH_RE.search(content):
                rep.error(full, "contains a hardcoded local user path (/home/... or /Users/...)")
            for label, rx in SECRET_RES:
                if rx.search(content):
                    rep.error(full, f"possible leaked secret ({label})")


def validate_skill(name: str, catalog: dict[str, str], rep: Report) -> None:
    skill_dir = os.path.join(SKILLS_DIR, name)
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.exists(skill_md):
        rep.error(skill_dir, "missing SKILL.md")
        return
    if not KEBAB_RE.match(name):
        rep.error(skill_dir, f"directory name '{name}' is not kebab-case")

    with open(skill_md, encoding="utf-8") as fh:
        text = fh.read()
    n_lines = text.count("\n") + 1
    if n_lines > MAX_LINES:
        rep.warn(skill_md, f"SKILL.md is {n_lines} lines (> {MAX_LINES}); consider offloading to references/")

    fm = parse_frontmatter(text)
    if fm is None:
        rep.error(skill_md, "missing or malformed YAML frontmatter")
        fm = {}

    fm_name = fm.get("name", "")
    if fm_name != name:
        rep.error(skill_md, f"frontmatter name '{fm_name}' != directory '{name}'")

    desc = fm.get("description", "")
    if not desc:
        rep.error(skill_md, "frontmatter 'description' is empty or missing")
    else:
        if len(desc) > MAX_DESC:
            rep.warn(skill_md, f"description is {len(desc)} chars (> {MAX_DESC})")
        if "do not" not in desc.lower() and "don't" not in desc.lower():
            rep.warn(skill_md, "description lacks a 'Do NOT' boundary")

    fm_ver = norm_version(fm.get("version", ""))
    if fm.get("version", "") == "":
        rep.error(skill_md, "frontmatter 'version' is missing")
    elif fm_ver is None:
        rep.error(skill_md, f"frontmatter version '{fm.get('version')}' is not vX.Y")

    act = ACTIVATION_RE.search(text)
    if not act:
        rep.error(skill_md, "missing '[Skill Active: <name> | vX.Y]' activation header")
        act_name = act_ver = None
    else:
        act_name, act_ver = act.group(1), act.group(2)
        if act_name != name:
            rep.error(skill_md, f"activation header name '{act_name}' != directory '{name}'")

    readme_ver = catalog.get(name)
    if readme_ver is None:
        rep.error(README, f"skill '{name}' is missing from the README catalog")

    # Three-way version sync.
    versions = {
        "frontmatter": fm_ver,
        "activation header": act_ver,
        "README catalog": readme_ver or None,
    }
    present = {k: v for k, v in versions.items() if v}
    if len(set(present.values())) > 1:
        detail = ", ".join(f"{k}=v{v}" for k, v in present.items())
        rep.error(skill_md, f"version mismatch across sources: {detail}")

    check_symlinks_and_refs(skill_dir, name, text, rep)
    check_hygiene(skill_dir, rep)

    if REVIEW_NAME_RE.search(name) and not BANNER_RE.search(text):
        rep.error(skill_md, "review/audit skill is missing the AI attribution banner "
                            "('> **Reviewed by:** ... | **Skill:** ...')")


def check_base_ref(ref: str, names: list[str], rep: Report) -> None:
    for name in names:
        rel_dir = f"skills/{name}"
        changed = git_changed(ref, rel_dir, rep)
        if not changed:
            continue
        old_md = git_show(ref, f"{rel_dir}/SKILL.md")
        if old_md is None:
            continue  # new skill at this ref
        old_fm = parse_frontmatter(old_md) or {}
        old_ver = norm_version(old_fm.get("version", ""))
        cur_fm = parse_frontmatter(open(os.path.join(SKILLS_DIR, name, "SKILL.md"),
                                        encoding="utf-8").read()) or {}
        cur_ver = norm_version(cur_fm.get("version", ""))
        if old_ver and cur_ver and old_ver == cur_ver:
            rep.warn(f"{rel_dir}/SKILL.md",
                     f"files changed since {ref} but version still v{cur_ver} (bump required)")


def main() -> int:
    global README
    ap = argparse.ArgumentParser(description="Validate ai-hub skills.")
    ap.add_argument("--base-ref", help="warn if a skill changed since this git ref without a version bump")
    ap.add_argument("--github-actions", action="store_true", help="emit ::error/::warning annotations")
    ap.add_argument("--strict-warnings", action="store_true", help="exit non-zero on warnings too")
    args = ap.parse_args()

    README = find_readme()
    rep = Report(args.github_actions)

    if not os.path.isdir(SKILLS_DIR):
        rep.error(SKILLS_DIR, "no skills/ directory found")
        rep.emit()
        print("Validated 0 skills: 1 error, 0 warnings")
        return 1

    names = sorted(
        d for d in os.listdir(SKILLS_DIR)
        if os.path.isdir(os.path.join(SKILLS_DIR, d)) and not d.startswith(".")
    )
    catalog = parse_readme_catalog(README, rep)

    for name in catalog:
        if name not in names:
            rep.error(README, f"README catalog lists '{name}' but skills/{name}/ does not exist")

    for name in names:
        validate_skill(name, catalog, rep)

    if args.base_ref:
        check_base_ref(args.base_ref, names, rep)

    rep.emit()
    n_err, n_warn = len(rep.errors), len(rep.warnings)
    print(f"Validated {len(names)} skills: {n_err} error(s), {n_warn} warning(s)")
    if n_err:
        return 1
    if args.strict_warnings and n_warn:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
