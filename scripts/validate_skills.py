#!/usr/bin/env python3
"""Validate every skills/*/SKILL.md in this repo (no dependencies).

Checks: file exists per skill dir, frontmatter parses as simple
key: value pairs, name matches the directory and is a valid skill name,
description is present and concise enough, and relative reference
links in the body point at files that exist.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a --- frontmatter block")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("frontmatter block is not closed")
    fm = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.startswith((" ", "#")):
            continue
        key, sep, val = line.partition(":")
        if not sep:
            raise ValueError(f"bad frontmatter line: {line!r}")
        fm[key.strip()] = val.strip().strip('"').strip("'")
    return fm


def main() -> int:
    errors = []
    skill_dirs = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("no skills/ directories found")
    for d in skill_dirs:
        skill_md = d / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"{d.name}: missing SKILL.md")
            continue
        text = skill_md.read_text()
        try:
            fm = parse_frontmatter(text)
        except ValueError as e:
            errors.append(f"{d.name}: {e}")
            continue
        name = fm.get("name", "")
        if name != d.name:
            errors.append(f"{d.name}: frontmatter name {name!r} != directory")
        if not NAME_RE.match(name) or len(name) > 64:
            errors.append(f"{d.name}: invalid skill name {name!r}")
        desc = fm.get("description", "")
        if not desc:
            errors.append(f"{d.name}: missing description")
        elif len(desc) > 1024:
            errors.append(f"{d.name}: description too long ({len(desc)} > 1024)")
        body = text[text.find("\n---\n") + 5:]
        for target in LINK_RE.findall(body):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            rel = target.split("#")[0]
            if rel and not (d / rel).exists():
                errors.append(f"{d.name}: link to missing file {rel!r}")
    if errors:
        for e in errors:
            print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"ok: {len(skill_dirs)} skill(s) valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
