from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = (
    ROOT
    / "plugins"
    / "create-x-voice-skill"
    / "skills"
    / "create-x-voice-skill"
    / "scripts"
    / "validate_voice_skill.py"
)


class ValidateVoiceSkillTest(unittest.TestCase):
    def create_skill(self, parent: Path) -> Path:
        skill = parent / "write-x-in-test-voice"
        references = skill / "references"
        references.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            """---
name: write-x-in-test-voice
description: Draft and revise X posts in the test author's voice when requested.
---

# Write X in Test Voice

Read [the voice profile](references/voice-profile.md) and use [the examples](references/curated-examples.md) carefully.
""",
            encoding="utf-8",
        )
        (references / "voice-profile.md").write_text("# Voice Profile\n", encoding="utf-8")
        (references / "curated-examples.md").write_text("# Curated Examples\n", encoding="utf-8")
        return skill

    def test_valid_portable_voice_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            skill = self.create_skill(Path(temporary))
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), str(skill)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Portable voice skill is valid", result.stdout)

    def test_temporary_corpus_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            skill = self.create_skill(Path(temporary))
            (skill / "posts.jsonl").write_text('{}\n', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), str(skill)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("temporary corpus artifact", result.stderr)


if __name__ == "__main__":
    unittest.main()
