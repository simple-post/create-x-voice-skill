# Platform Adapters

Read only the sections for the user's requested target. Treat the portable `SKILL.md` and `references/` files as canonical.

## Universal Agent Skills core

The portable package follows the open [Agent Skills specification](https://agentskills.io/specification): a directory whose required entry point is `SKILL.md`, with optional `scripts/`, `references/`, and `assets/` directories.

- Use the portable package directly when the target supports Agent Skills.
- Keep frontmatter to `name` and `description` for the broadest compatibility.
- Use relative links from `SKILL.md` to bundled resources.
- Validate with `skills-ref validate <skill-directory>` when `skills-ref` is already available. The bundled `validate_voice_skill.py` is the dependency-free fallback for this voice-skill contract.
- Keep install paths, UI metadata, invocation syntax, and upload operations out of the portable core.

## Codex only — ignore on other agents

Apply this section only when the user requests Codex compatibility or the current environment is Codex and the skill should be installed there.

- Ask whether to install under `${CODEX_HOME:-$HOME/.codex}/skills` or deliver elsewhere.
- Use Codex's `skill-creator/scripts/init_skill.py` for a new Codex installation when available.
- Add `agents/openai.yaml` with `display_name`, a 25–64 character `short_description`, and a one-sentence `default_prompt` that explicitly mentions `$<skill-name>`.
- Run Codex's `skill-creator/scripts/quick_validate.py` in addition to the portable validator.
- Use `$<skill-name>` only in Codex-facing examples. Do not put that invocation syntax in the portable core.
- Keep `agents/openai.yaml` optional; other agents may ignore or remove it.

## Claude only — ignore on other agents

Apply this section only when the user requests Claude compatibility.

Claude directly supports the portable Agent Skills core: a folder with `SKILL.md` and optional supporting resources. Do not add Codex's `agents/openai.yaml` for a Claude-only deliverable.

- For Claude Code, install the folder in a personal or project custom-skills location supported by the current Claude Code version. Current official guidance uses `~/.claude/skills/<name>/` for personal skills and `.claude/skills/<name>/` for project skills.
- For claude.ai, package the skill folder as a ZIP and upload it through the custom Skills interface. Keep the skill folder as the archive's single top-level directory unless the current upload UI specifies otherwise.
- For the Claude API, upload through the Skills API only when the user explicitly requests that external action and supplies the necessary authorization.
- Recheck [Anthropic's current Agent Skills documentation](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) before giving exact UI, API, or installation instructions because product surfaces can change.

## Other agents — vendor-neutral fallback

- Use the portable folder unchanged when the agent implements the Agent Skills specification.
- If the agent uses a different rules or prompt format, keep the portable folder as the source of truth and create a thin adapter that points to or embeds its instructions.
- Label every adapter with its target vendor. Do not introduce vendor commands, paths, or metadata into the portable core.
- Verify the target's current official documentation before installing or uploading. Creating local adapter files does not authorize an external upload or account change.

## Multi-platform delivery

When the user requests multiple platforms:

1. Create one portable canonical folder.
2. Validate the portable folder once.
3. Add only the requested vendor adapters.
4. Validate each adapter with its native validator when available.
5. Package or install separately per platform; do not assume skills synchronize between products.
