from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGER = ROOT / "scripts" / "package_release.py"
MANIFEST = ROOT / "plugins" / "create-x-voice-skill" / ".codex-plugin" / "plugin.json"


class PackagingTest(unittest.TestCase):
    def test_release_archives_have_expected_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "dist"
            version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
            result = subprocess.run(
                [sys.executable, str(PACKAGER), "--version", version, "--output", str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            portable = output / f"create-x-voice-skill-{version}.zip"
            codex = output / f"create-x-voice-skill-codex-plugin-{version}.zip"
            self.assertTrue(portable.is_file())
            self.assertTrue(codex.is_file())
            self.assertTrue((output / "SHA256SUMS").is_file())

            first_hashes = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in (portable, codex)
            }

            with zipfile.ZipFile(portable) as archive:
                names = set(archive.namelist())
                self.assertIn("create-x-voice-skill/SKILL.md", names)
                self.assertIn("create-x-voice-skill/LICENSE", names)
                self.assertNotIn("create-x-voice-skill/agents/openai.yaml", names)

            with zipfile.ZipFile(codex) as archive:
                names = set(archive.namelist())
                self.assertIn("create-x-voice-skill/.codex-plugin/plugin.json", names)
                self.assertIn(
                    "create-x-voice-skill/skills/create-x-voice-skill/agents/openai.yaml",
                    names,
                )

            second = subprocess.run(
                [sys.executable, str(PACKAGER), "--version", version, "--output", str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(second.returncode, 0, second.stderr)
            second_hashes = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in (portable, codex)
            }
            self.assertEqual(first_hashes, second_hashes)


if __name__ == "__main__":
    unittest.main()
