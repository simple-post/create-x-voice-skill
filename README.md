# Create X Voice Skill

[![CI](https://github.com/simple-post/create-x-voice-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/simple-post/create-x-voice-skill/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/simple-post/create-x-voice-skill)](https://github.com/simple-post/create-x-voice-skill/releases)
[![skills.sh](https://skills.sh/b/simple-post/create-x-voice-skill)](https://skills.sh/simple-post/create-x-voice-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Create X Voice Skill is a portable [Agent Skill](https://agentskills.io/specification) that turns an X (formerly Twitter) data archive into a reusable personal writing-voice skill.

It is a skill that creates another skill: give it an archive, choose the period and writing modes that represent the author, and it produces a compact voice profile plus curated examples for drafting future posts, replies, quote posts, and threads.

## Why use it?

- Derive style guidance from writing the person actually published.
- Analyze standalone posts, replies, quotes, and threads separately.
- Distinguish writing style from topics, biography, and historical opinions.
- Exclude reposts and unrelated archive data by default.
- Create one portable `SKILL.md` package for Claude, Codex, and other Agent Skills-compatible clients.
- Keep Codex- or Claude-specific installation details in clearly labeled adapters.
- Validate the generated voice skill without external Python dependencies.

## Privacy model

The bundled extractor:

- Reads only post-related `tweet`, `tweets`, and `note-tweet` JavaScript or JSON files.
- Does not read direct messages, contacts, advertising data, account-security data, media, or browsing history.
- Excludes reposts by default.
- Makes no network requests and uses only the Python 3.9+ standard library.
- Writes normalized analysis files to a temporary work directory, never into the generated personal skill.

The archive is still processed inside whichever agent product you choose. Review that product's privacy and retention terms before providing personal data. See [PRIVACY.md](PRIVACY.md) for details.

## Installation

### Recommended: Skills CLI

Install the skill globally with the open-source [Skills CLI](https://skills.sh/docs/cli). It detects supported agents such as Claude Code, Codex, Cursor, and others, then installs the skill in the appropriate user-level location:

```bash
npx skills add simple-post/create-x-voice-skill --global
```

This requires Node.js 18 or newer. Start a new agent session or task after installation.

To install the skill only in the current project, omit `--global`:

```bash
npx skills add simple-post/create-x-voice-skill
```

To update a global installation later:

```bash
npx skills update create-x-voice-skill --global
```

### Manual release packages

The [Releases page](https://github.com/simple-post/create-x-voice-skill/releases/latest) contains two packages for clients that do not use the Skills CLI:

- `create-x-voice-skill-<version>.zip`: portable Agent Skill for Claude and other compatible clients.
- `create-x-voice-skill-codex-plugin-<version>.zip`: standalone Codex plugin archive.

Checksums are published in `SHA256SUMS` with every release.

### Claude.ai

1. Download the portable ZIP from the latest release.
2. Open Claude's custom Skills settings.
3. Upload the ZIP and enable the skill.
4. Start a new conversation and attach your X archive when you are ready to build a personal voice skill.

Anthropic documents custom Skill ZIP uploads in its [Agent Skills guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview).

### Claude Code

Download and extract the portable release into your personal skills directory:

```text
~/.claude/skills/create-x-voice-skill/
```

For a project-only installation, place it under the project's `.claude/skills/` directory instead. Start a new Claude Code session after installation.

### Codex plugin marketplace

As an alternative to the Skills CLI, install the full Codex plugin through its marketplace:

```bash
codex plugin marketplace add simple-post/create-x-voice-skill
codex plugin add create-x-voice-skill@simple-post
```

Start a new Codex task after installation. The repository follows OpenAI's [plugin marketplace structure](https://learn.chatgpt.com/docs/build-plugins#marketplace-metadata).

### Other Agent Skills clients

Prefer the Skills CLI when it supports your client. Otherwise, download the portable release and install the `create-x-voice-skill` folder using the client's Agent Skills discovery mechanism. The portable package contains only the standard `SKILL.md`, `references/`, `scripts/`, and license files.

## Usage

Give the agent your X archive or the archive's exported post file and invoke the skill. For example:

```text
Use create-x-voice-skill to build a personal writing skill from my X archive.
Prioritize the most recent 24 months and support standalone posts, replies,
and threads. Create a portable skill I can use in both Claude and Codex.
```

Or, on Codex:

```text
Use $create-x-voice-skill:create-x-voice-skill to turn this X archive into
a reusable personal writing-voice skill.
```

The workflow will:

1. Ask where the resulting personal skill should be created or delivered.
2. Extract only authored post data from the archive.
3. Summarize corpus coverage, writing modes, eras, and surface-style patterns.
4. Ask which era, languages, modes, or sensitive examples should be included.
5. Create a portable personal voice skill.
6. Validate it and generate calibration drafts for feedback.

### Accepted inputs

- An X archive ZIP.
- An extracted X archive directory.
- A post export in JavaScript or JSON format.

If the archive layout is not recognized, provide the exported tweet/post data file directly. The skill deliberately does not broaden its scan to unrelated archive files.

### Generated personal skill

The default output is intentionally small:

```text
write-x-in-my-voice/
├── SKILL.md
└── references/
    ├── voice-profile.md
    └── curated-examples.md
```

The source archive, normalized corpus, and temporary analysis files are not copied into the personal skill.

## Design principles

- **Portable core:** Keep one vendor-neutral source of truth.
- **Evidence over stereotypes:** Record observable patterns, confidence, and exceptions.
- **Style is not identity:** Never infer current beliefs or fabricate personal experiences.
- **Examples are not phrase banks:** Avoid copying distinctive sequences from archived posts.
- **Recent voice by default:** Prefer the latest 24 months unless the user chooses another period.
- **Human calibration:** Treat the first version as a baseline and refine it with author feedback.

## Repository layout

```text
.
├── .agents/plugins/marketplace.json
├── plugins/
│   └── create-x-voice-skill/
│       ├── .codex-plugin/plugin.json
│       └── skills/
│           └── create-x-voice-skill/  # canonical Agent Skill
├── scripts/
│   ├── package_release.py
│   └── validate_repo.py
├── tests/
├── .github/workflows/
├── CHANGELOG.md
├── CONTRIBUTING.md
├── PRIVACY.md
├── SECURITY.md
└── LICENSE
```

The canonical skill lives at `plugins/create-x-voice-skill/skills/create-x-voice-skill/`. Release automation packages that source into portable and Codex-specific archives; there are no independently maintained copies.

## Development

Requirements:

- Python 3.9 or newer for the skill scripts and tests.
- Python 3.11 or newer only when running the optional upstream `skills-ref` validator.

Run the local checks:

```bash
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
python3 scripts/package_release.py
```

CI additionally validates the canonical skill with the upstream Agent Skills reference validator.

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution and release instructions.

## Security

Do not include a real X archive in an issue, pull request, test fixture, or bug report. Report archive-handling vulnerabilities privately using the process in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 Simple Post.

X and Twitter are trademarks of their respective owners. This project is not affiliated with or endorsed by X Corp.
