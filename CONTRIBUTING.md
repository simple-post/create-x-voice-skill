# Contributing

Thanks for helping improve Create X Voice Skill.

## Ground rules

- Never commit real X archives, extracted post histories, direct messages, credentials, or personalized voice profiles.
- Use synthetic archive fixtures in tests.
- Keep the canonical skill vendor-neutral. Put vendor-specific instructions in the labeled platform adapter.
- Keep one canonical copy under `plugins/create-x-voice-skill/skills/create-x-voice-skill/`.
- Preserve the privacy boundary: only post-related archive files may be read.
- Add or update tests when changing archive parsing, filtering, packaging, or validation.

## Local setup

The project uses the Python standard library at runtime. Python 3.9 or newer is sufficient for local tests.

```bash
git clone https://github.com/simple-post/create-x-voice-skill.git
cd create-x-voice-skill
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
python3 scripts/package_release.py
```

## Pull requests

Describe:

- What changed and why.
- Any privacy or compatibility impact.
- Which archive layouts or agent clients are affected.
- The checks you ran.

Keep changes focused. Do not commit generated `dist/` archives; releases build them from tagged source.

## Releasing

Maintainers should:

1. Update `plugins/create-x-voice-skill/.codex-plugin/plugin.json` to the intended semantic version.
2. Move relevant entries from `Unreleased` into a dated section in `CHANGELOG.md`.
3. Run validation, tests, and release packaging locally.
4. Merge the release change to `main`.
5. Create and push an annotated tag such as `v0.2.0`.
6. Let `.github/workflows/release.yml` validate the tag and publish the release archives and checksums.

The release workflow rejects a tag whose version differs from the plugin manifest.
