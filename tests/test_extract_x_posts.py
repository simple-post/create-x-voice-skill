from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXTRACTOR = (
    ROOT
    / "plugins"
    / "create-x-voice-skill"
    / "skills"
    / "create-x-voice-skill"
    / "scripts"
    / "extract_x_posts.py"
)


class ExtractXPostsTest(unittest.TestCase):
    def test_zip_extraction_is_limited_and_normalized(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive_path = root / "archive.zip"
            output = root / "output"
            tweets = [
                {
                    "tweet": {
                        "id_str": "100",
                        "created_at": "Mon Jan 01 10:00:00 +0000 2024",
                        "full_text": "A direct opening with @someone and https://t.co/example",
                        "conversation_id_str": "100",
                        "lang": "en",
                    }
                },
                {
                    "tweet": {
                        "id_str": "101",
                        "created_at": "Mon Jan 01 10:03:00 +0000 2024",
                        "full_text": "@someone One more thought: details matter.",
                        "conversation_id_str": "100",
                        "in_reply_to_status_id_str": "100",
                        "in_reply_to_user_id_str": "42",
                        "lang": "en",
                    }
                },
                {
                    "tweet": {
                        "id_str": "102",
                        "created_at": "Tue Jan 02 10:00:00 +0000 2024",
                        "full_text": "RT @other: This text belongs to another author",
                        "lang": "en",
                    }
                },
            ]
            notes = [
                {
                    "noteTweet": {
                        "noteTweetId": "200",
                        "createdAt": "2025-04-05T08:30:00.000Z",
                        "core": {"text": "A longer original post with room to breathe."},
                    }
                }
            ]
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("data/tweets.js", "window.YTD.tweets.part0 = " + json.dumps(tweets))
                archive.writestr("data/note-tweet.js", "window.YTD.note_tweet.part0 = " + json.dumps(notes))
                archive.writestr("data/direct-messages.js", '{"text":"private fixture"}')

            result = subprocess.run(
                [sys.executable, str(EXTRACTOR), str(archive_path), "--output", str(output)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["post_count"], 3)
            self.assertEqual(summary["excluded_counts"]["post_type:repost"], 1)
            self.assertNotIn("direct-messages.js", " ".join(summary["selected_source_files"]))

            sample = (output / "sample-recent.md").read_text(encoding="utf-8")
            self.assertIn("@USER", sample)
            self.assertIn("<URL>", sample)
            self.assertNotIn("private fixture", sample)

            threads = (output / "thread-groups.md").read_text(encoding="utf-8")
            self.assertIn("## Group 1", threads)

    def test_direct_message_file_alone_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            direct_messages = root / "direct-messages.js"
            direct_messages.write_text('{"messages":[{"text":"private"}]}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(EXTRACTOR), str(direct_messages), "--output", str(root / "out")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("No recognizable posts", result.stderr)


if __name__ == "__main__":
    unittest.main()
