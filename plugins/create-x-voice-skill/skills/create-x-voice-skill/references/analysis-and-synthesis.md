# Analyze and Synthesize the Voice

Use this reference after `extract_x_posts.py` creates the temporary corpus.

## Establish corpus quality

- Read `summary.json` before reading samples.
- Treat fewer than 50 usable posts as fragile evidence, 50–199 as limited evidence, and 200 or more as generally workable. Treat these as heuristics, not quality guarantees.
- Check the date range, languages, post-type balance, and number of conversation groups.
- Prefer the period the user identifies as current. If unspecified, use the most recent 24 months as the primary voice and older material only to identify stable traits.
- Analyze languages separately when no language clearly dominates. Do not translate examples and then infer style from the translations.
- Treat replies, standalone posts, quote posts, and threads as different modes. Do not average them into one generic voice.
- Flag likely scheduled campaigns, repeated promotions, bulk imports, or obvious generated text. Ask whether to exclude them if they materially affect the corpus.
- Never use reposted text as evidence of the user's voice.

## Separate style from subject matter

Infer how the author communicates, not what the author must believe.

- Describe observable form: cadence, syntax, vocabulary level, punctuation, casing, line breaks, openings, endings, rhetorical devices, emotional temperature, humor, and interaction style.
- Describe recurring structures: claim → explanation → example, short hook → list, question → answer, story → lesson, and thread transitions.
- Distinguish stable traits from topic-dependent traits and recent traits from historical traits.
- Do not encode political positions, product preferences, biographical claims, predictions, or past opinions as standing instructions.
- Do not infer demographics, personality diagnoses, or private attributes.
- Do not mistake high engagement for authenticity. Use engagement only as optional context when the user wants performance patterns analyzed.

## Build evidence-backed observations

Read `sample-recent.md`, `sample-stratified.md`, and `thread-groups.md`. Query `posts.jsonl` when an observation needs confirmation across the full corpus.

For every strong rule, record:

1. The observable pattern.
2. The modes and period where it occurs.
3. The evidence strength: strong, moderate, or tentative.
4. A counterexample or condition when the pattern does not apply.

Prefer bounded guidance such as “often opens explanatory posts with a direct claim” over absolutes such as “always opens with a bold claim.” Remove generic advice that would apply to most good social writing.

## Cover these dimensions

- Voice: directness, warmth, confidence, playfulness, restraint, and stance toward the reader.
- Rhythm: sentence-length mix, fragments, paragraph length, repetition, and cadence.
- Diction: formality, contractions, jargon, idioms, intensifiers, filler, and signature transitions.
- Mechanics: punctuation, capitalization, emojis, hashtags, mentions, links, numbering, and whitespace.
- Openings: questions, claims, observations, anecdotes, tension, or context-first starts.
- Development: evidence, examples, qualification, contrast, lists, and parentheticals.
- Endings: conclusions, questions, calls to action, punchlines, or abrupt stops.
- Modes: standalone post, reply, quote post, promotional post, and multi-post thread.
- Avoidances: patterns that are rare enough that adding them would feel synthetic.

## Curate examples safely

- Keep only the minimum examples needed to demonstrate distinct modes, usually 15–30 total.
- Favor recent examples plus a few older examples that demonstrate stable traits.
- Normalize third-party handles and nonessential URLs.
- Exclude sensitive, regretted, deleted, private, or identity-revealing examples when the user requests it or when inclusion is unnecessary.
- Keep examples separate from rules so they can be removed without weakening the skill.
- Instruct the generated skill to learn patterns from examples without reusing distinctive sequences of six or more words.

## Calibrate with the user

Generate several drafts from two or three realistic briefs. Ask the user to rate “sounds like me,” “would publish,” and “too exaggerated” and to mark phrases they would never use. Convert repeated feedback into rules; do not patch individual samples with one-off wording preferences.

Treat the first generated skill as a calibrated baseline. Update it when the user's voice, audience, or platform goals change.
