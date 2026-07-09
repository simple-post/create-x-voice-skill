#!/usr/bin/env python3
"""Build deterministic portable-skill and Codex-plugin release archives."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import stat
import zipfile
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = ROOT / "plugins" / "create-x-voice-skill"
SKILL_ROOT = PLUGIN_ROOT / "skills" / "create-x-voice-skill"
MANIFEST = PLUGIN_ROOT / ".codex-plugin" / "plugin.json"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="Expected semantic version; defaults to plugin.json")
    parser.add_argument("--output", default=str(ROOT / "dist"), help="Output directory")
    return parser.parse_args()


def should_include(path: Path, portable: bool) -> bool:
    relative = path.relative_to(SKILL_ROOT) if path.is_relative_to(SKILL_ROOT) else path
    if "__pycache__" in path.parts or path.suffix == ".pyc" or path.name == ".DS_Store":
        return False
    if portable and path.is_relative_to(SKILL_ROOT) and relative.parts[:1] == ("agents",):
        return False
    return path.is_file()


def add_bytes(archive: zipfile.ZipFile, archive_name: str, data: bytes, executable: bool = False) -> None:
    info = zipfile.ZipInfo(archive_name, date_time=FIXED_TIME)
    info.create_system = 3
    mode = 0o755 if executable else 0o644
    info.external_attr = (stat.S_IFREG | mode) << 16
    archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def add_tree(
    archive: zipfile.ZipFile,
    source: Path,
    archive_root: str,
    predicate: Callable[[Path], bool],
) -> None:
    for path in sorted(source.rglob("*")):
        if not predicate(path):
            continue
        relative = path.relative_to(source).as_posix()
        executable = path.suffix == ".py" or bool(path.stat().st_mode & 0o111)
        add_bytes(archive, f"{archive_root}/{relative}", path.read_bytes(), executable)


def build_archive(path: Path, source: Path, archive_root: str, portable: bool) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        add_tree(archive, source, archive_root, lambda item: should_include(item, portable))
        add_bytes(archive, f"{archive_root}/LICENSE", (ROOT / "LICENSE").read_bytes())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    args = parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    version = manifest["version"]
    if args.version and args.version != version:
        raise SystemExit(f"version mismatch: requested {args.version}, plugin.json contains {version}")

    output = Path(args.output).expanduser().resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    portable = output / f"create-x-voice-skill-{version}.zip"
    codex = output / f"create-x-voice-skill-codex-plugin-{version}.zip"
    build_archive(portable, SKILL_ROOT, "create-x-voice-skill", portable=True)
    build_archive(codex, PLUGIN_ROOT, "create-x-voice-skill", portable=False)

    archives = (portable, codex)
    checksum_lines = [f"{sha256(path)}  {path.name}" for path in archives]
    (output / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    for path in (*archives, output / "SHA256SUMS"):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
