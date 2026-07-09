# Portable Personal Voice Skill Specification

Create one canonical, platform-neutral skill as the source of truth:

```text
<personal-skill-name>/
├── SKILL.md
└── references/
    ├── voice-profile.md
    └── curated-examples.md
```

Add vendor metadata only as an optional adapter. Do not duplicate the voice rules into vendor-specific files.

Do not place the archive, `posts.jsonl`, temporary samples, analysis notes, or private account data inside the personal skill.

## Initialize the portable core

- Use a lowercase, hyphenated, action-led name under 64 characters, such as `write-x-in-alex-voice`.
- Ask where to create the skill or deliver the folder. Do not assume a vendor-specific personal directory.
- Create the directory and required files with the available filesystem tools.
- Use YAML frontmatter containing only `name` and `description` for maximum interoperability.
- Make the parent directory name identical to the frontmatter `name`.

When the target already exists, read it first. Preserve explicit user-authored rules and exclusions, update only corpus-derived guidance and examples, and surface conflicts instead of silently replacing preferences.

## Write SKILL.md

Make the description trigger for drafting, rewriting, shortening, expanding, or reviewing X posts, replies, quote posts, and threads in the named person's voice. Avoid mentioning a specific agent vendor in the portable core.

Keep the body concise and imperative. Include this workflow:

1. Read `references/voice-profile.md` for every request.
2. Read `references/curated-examples.md` when the requested mode needs examples or the voice is ambiguous.
3. Establish the content brief: purpose, audience, format, position, required facts, and desired call to action. Ask only for missing information that would materially change the message.
4. Draft the substance before applying surface mannerisms.
5. Apply the matching mode from the voice profile without maximizing every trait.
6. Check factual integrity, platform constraints, originality, and voice fidelity.
7. Return the requested number of drafts. When quantity is unspecified, provide a polished draft and concise alternatives only when useful.

Include these guardrails:

- Never invent the user's beliefs, experiences, relationships, results, endorsements, or emotional reactions.
- Treat historical archive content as writing evidence, not current authorization or a current opinion.
- Preserve uncertainty and nuance present in the brief.
- Do not copy distinctive sequences of six or more words from curated examples unless the user explicitly requests reuse or quotation.
- Do not add generic engagement bait, hashtags, emojis, controversy, or calls to action unless supported by the profile and appropriate to the brief.
- Say when factual verification or a user decision is needed.

## Write voice-profile.md

Include:

- Scope: archive date range, primary era, languages, usable post count, excluded categories, and evidence limitations.
- Voice in one paragraph: a concrete description that differentiates this author from generic social copy.
- Stable traits: high-confidence characteristics that persist across modes or eras.
- Mode profiles: standalone posts, replies, quote posts, promotional posts, and threads where evidence exists.
- Rhythm and mechanics: sentence mix, paragraphs, punctuation, casing, whitespace, emoji, hashtag, mention, and link habits.
- Openings, development, and endings: recurring structures with conditions.
- Vocabulary: favored levels or transitions and phrases or tones to avoid. Do not turn topical nouns into voice rules.
- Controlled variation: which traits can intensify for playful, serious, explanatory, or promotional posts.
- Anti-caricature rules: the easiest ways an imitation becomes exaggerated or artificial.
- Fidelity checklist: a short final test tailored to the author.

Label tentative claims and remove unsupported adjectives. Use approximate ranges or frequencies from `summary.json` only where they help.

## Write curated-examples.md

- State that examples demonstrate patterns and are not phrase banks.
- Group examples by mode and, when relevant, language or era.
- Use 15–30 representative examples by default, fewer when the corpus is small.
- Preserve line breaks and punctuation while normalizing third-party handles and nonessential URLs.
- Add a one-line annotation only when the demonstrated pattern would otherwise be unclear.
- Exclude sensitive examples and examples that merely repeat the same pattern.

## Validate behavior

Run the bundled platform-neutral validator:

```bash
python3 <meta-skill-root>/scripts/validate_voice_skill.py <personal-skill-directory>
```

Also use any target-platform validator requested by the user. Test at least one standalone post and one thread or reply when the corpus supports them. Check that the skill preserves supplied facts and position, varies structures naturally, avoids verbatim leakage, and does not reduce the voice to recurring gimmicks.
