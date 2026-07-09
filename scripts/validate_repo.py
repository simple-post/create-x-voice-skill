#!/usr/bin/env python3
"""Validate repository structure without third-party dependencies."""

from __future__ import annotations

import json
import py_compile
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = ROOT / "plugins" / "create-x-voice-skill"
SKILL_ROOT = PLUGIN_ROOT / "skills" / "create-x-voice-skill"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
IGNORED_PARTS = {".git", ".venv", "dist", "work", "__pycache__"}


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("SKILL.md must start with ---")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("SKILL.md frontmatter is not closed") from exc
    values: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip().strip('"\'')
    return values


def main() -> int:
    errors: list[str] = []
    required = [
        SKILL_ROOT / "SKILL.md",
        SKILL_ROOT / "references" / "analysis-and-synthesis.md",
        SKILL_ROOT / "references" / "portable-skill-spec.md",
        SKILL_ROOT / "references" / "platform-adapters.md",
        SKILL_ROOT / "scripts" / "extract_x_posts.py",
        SKILL_ROOT / "scripts" / "validate_voice_skill.py",
        PLUGIN_ROOT / ".codex-plugin" / "plugin.json",
        ROOT / ".agents" / "plugins" / "marketplace.json",
    ]
    for path in required:
        if not path.is_file():
            errors.append(f"missing required file: {path.relative_to(ROOT)}")

    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 2

    skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    try:
        metadata = parse_frontmatter(skill_text)
    except ValueError as exc:
        errors.append(str(exc))
        metadata = {}
    name = metadata.get("name", "")
    description = metadata.get("description", "")
    if not NAME_RE.fullmatch(name) or len(name) > 64:
        errors.append("skill name is invalid")
    if name != SKILL_ROOT.name:
        errors.append("skill name must match its directory")
    if not description or len(description) > 1024:
        errors.append("skill description must contain 1–1024 characters")
    if len(skill_text.splitlines()) > 500:
        errors.append("SKILL.md must remain under 500 lines")

    for raw_target in LINK_RE.findall(skill_text):
        target = raw_target.strip().split()[0].strip("<>")
        if target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        relative = target.split("#", 1)[0]
        if relative and not (SKILL_ROOT / relative).exists():
            errors.append(f"SKILL.md references missing file: {relative}")

    manifest = json.loads((PLUGIN_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    if manifest.get("name") != PLUGIN_ROOT.name:
        errors.append("plugin name must match its directory")
    if not re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", manifest.get("version", "")):
        errors.append("plugin version must be strict semantic versioning")
    if manifest.get("skills") != "./skills/":
        errors.append("plugin skills path must be ./skills/")
    for key in ("displayName", "shortDescription", "longDescription", "developerName", "category", "capabilities", "defaultPrompt"):
        if key not in manifest.get("interface", {}):
            errors.append(f"plugin interface is missing {key}")

    marketplace = json.loads((ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
    if marketplace.get("name") != "simple-post":
        errors.append("marketplace name must be simple-post")
    entries = [item for item in marketplace.get("plugins", []) if item.get("name") == manifest.get("name")]
    if len(entries) != 1:
        errors.append("marketplace must contain exactly one create-x-voice-skill entry")
    else:
        entry = entries[0]
        if entry.get("source") != {"source": "local", "path": "./plugins/create-x-voice-skill"}:
            errors.append("marketplace source must point to the repository plugin")
        policy = entry.get("policy", {})
        if policy.get("installation") not in {"AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE"}:
            errors.append("marketplace installation policy is invalid")
        if policy.get("authentication") not in {"ON_INSTALL", "ON_USE"}:
            errors.append("marketplace authentication policy is invalid")

    for path in ROOT.rglob("*"):
        if any(part in IGNORED_PARTS for part in path.parts) or not path.is_file():
            continue
        if path.name in {"posts.jsonl", "summary.json", "sample-recent.md", "sample-stratified.md", "thread-groups.md"}:
            errors.append(f"temporary corpus artifact must not be committed: {path.relative_to(ROOT)}")
        if path.suffix == ".py":
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(str(exc))
        placeholder = "[" + "TODO"
        if path.suffix in {".md", ".json", ".py", ".yml", ".yaml"} and placeholder in path.read_text(encoding="utf-8"):
            errors.append(f"placeholder remains in {path.relative_to(ROOT)}")

    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 2
    print("Repository validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
