# Privacy

Create X Voice Skill is designed to minimize access to X archive data.

## What the software reads

The bundled extractor selects only post-related JavaScript or JSON files whose names match tweet, tweets, note-tweet, or numbered part variants. It normalizes authored posts for analysis and excludes reposts by default.

It does not intentionally read or copy:

- Direct messages
- Contacts or address books
- Advertising or inferred-interest data
- Account-security or login data
- Location history
- Media files
- Browsing history

## Network and telemetry

The extractor uses the Python standard library and makes no network requests. This repository includes no telemetry, analytics, or remote service integration.

## Temporary data

During analysis, the skill creates a normalized corpus and samples in a temporary work directory. Those files can contain authored posts. They are not placed inside the generated personal voice skill, and the workflow asks before deleting them.

## Agent-provider processing

The archive is processed inside the agent environment selected by the user. Uploading or attaching an archive to Claude, Codex, or another product is governed by that product's privacy, retention, workspace, and administrator policies. Users should review those terms before providing personal or confidential data.

## Public reports

Never attach a real archive, extracted corpus, or personal voice profile to a public GitHub issue. For a vulnerability involving sensitive data handling, follow [SECURITY.md](SECURITY.md).
