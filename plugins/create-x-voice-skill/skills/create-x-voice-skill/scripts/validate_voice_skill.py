#!/usr/bin/env python3
"""Validate the portable core of a generated personal voice Agent Skill."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FORBIDDEN_CORPUS_FILES = {
    "posts.jsonl",
    "summary.json",
    "sample-recent.md",
    "sample-stratified.md",
    "thread-groups.md",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a generated personal voice skill against its portable core contract."
    )
    parser.add_argument("skill_directory")
    return parser.parse_args()


def unquote(value: str) -> str:
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        try:
            return str(json.loads(value))
        except json.JSONDecodeError:
            return value[1:-1]
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with YAML frontmatter delimited by ---")
    try:
        end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("SKILL.md frontmatter is missing its closing ---") from exc

    frontmatter_lines = lines[1:end]
    values: dict[str, str] = {}
    index = 0
    while index < len(frontmatter_lines):
        line = frontmatter_lines[index]
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            index += 1
            continue
        key, raw_value = match.groups()
        if raw_value in {">", ">-", "|", "|-"}:
            block: list[str] = []
            index += 1
            while index < len(frontmatter_lines):
                continuation = frontmatter_lines[index]
                if continuation and not continuation[0].isspace():
                    break
                block.append(continuation.strip())
                index += 1
            values[key] = (" " if raw_value.startswith(">") else "\n").join(block).strip()
            continue
        values[key] = unquote(raw_value)
        index += 1
    return values, "\n".join(lines[end + 1 :])


def validate_links(skill_dir: Path, markdown: str) -> list[str]:
    errors: list[str] = []
    for raw_target in LINK_RE.findall(markdown):
        target = raw_target.strip().split()[0].strip("<>")
        if not target or target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        relative = target.split("#", 1)[0]
        if relative and not (skill_dir / relative).exists():
            errors.append(f"SKILL.md references missing file: {relative}")
    return errors


def main() -> int:
    args = parse_args()
    skill_dir = Path(args.skill_directory).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.is_dir():
        print(f"error: not a directory: {skill_dir}", file=sys.stderr)
        return 2
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        print("error: SKILL.md is required at the skill root", file=sys.stderr)
        return 2

    text = skill_md.read_text(encoding="utf-8")
    try:
        metadata, body = parse_frontmatter(text)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    name = metadata.get("name", "")
    description = metadata.get("description", "")
    if not NAME_RE.fullmatch(name) or len(name) > 64:
        errors.append("name must be 1–64 lowercase letters, digits, and single hyphens")
    if name and skill_dir.name != name:
        errors.append(f"directory name {skill_dir.name!r} must match skill name {name!r}")
    if not description or len(description) > 1024:
        errors.append("description must be 1–1024 characters")
    if not body.strip():
        errors.append("SKILL.md must contain instructions after the frontmatter")

    for required in ("references/voice-profile.md", "references/curated-examples.md"):
        if not (skill_dir / required).is_file():
            errors.append(f"missing required portable voice resource: {required}")

    errors.extend(validate_links(skill_dir, text))
    line_count = len(text.splitlines())
    if line_count > 500:
        warnings.append(f"SKILL.md has {line_count} lines; keep the portable entry point under 500")

    for path in skill_dir.rglob("*"):
        if path.is_file() and path.name in FORBIDDEN_CORPUS_FILES:
            errors.append(f"temporary corpus artifact must not be packaged: {path.relative_to(skill_dir)}")
        if path.is_file() and path.suffix.lower() == ".zip":
            warnings.append(f"review nested ZIP before distribution: {path.relative_to(skill_dir)}")

    for warning in warnings:
        print(f"warning: {warning}")
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"Portable voice skill is valid: {skill_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
