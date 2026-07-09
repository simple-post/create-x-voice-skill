#!/usr/bin/env python3
"""Extract authored posts from an X data archive without unpacking unrelated data."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


POST_FILE_RE = re.compile(
    r"^(?:tweets?|note-tweets?)(?:[-_.]?(?:part)?\d+)?\.(?:js|json)$",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
MENTION_RE = re.compile(r"(?<![\w@])@[A-Za-z0-9_]{1,30}")
HASHTAG_RE = re.compile(r"(?<!\w)#[\w]+", re.UNICODE)
WORD_RE = re.compile(r"\b[\w’'-]+\b", re.UNICODE)
TWITTER_DATE = "%a %b %d %H:%M:%S %z %Y"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Read only tweet/note-tweet data from an X archive and create a "
            "normalized, privacy-limited analysis corpus."
        )
    )
    parser.add_argument("archive", help="X archive ZIP, extracted directory, or post JS/JSON file")
    parser.add_argument("--output", required=True, help="Directory for analysis artifacts")
    parser.add_argument("--since", help="Include posts on/after YYYY-MM-DD")
    parser.add_argument("--until", help="Include posts on/before YYYY-MM-DD")
    parser.add_argument(
        "--post-types",
        default="original,reply,quote",
        help="Comma-separated types: original,reply,quote,repost (default excludes reposts)",
    )
    parser.add_argument("--sample-size", type=int, default=240)
    parser.add_argument("--thread-limit", type=int, default=80)
    parser.add_argument(
        "--max-member-mb",
        type=int,
        default=512,
        help="Refuse any selected ZIP member larger than this many MiB",
    )
    return parser.parse_args()


def is_post_filename(name: str) -> bool:
    return bool(POST_FILE_RE.fullmatch(PurePosixPath(name).name))


def decode_js_or_json(raw: bytes, source_name: str) -> Any:
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{source_name}: not valid UTF-8") from exc

    stripped = text.lstrip()
    starts = [index for index in (stripped.find("["), stripped.find("{")) if index >= 0]
    if not starts:
        raise ValueError(f"{source_name}: no JSON object or array found")
    start = min(starts)
    try:
        value, _ = json.JSONDecoder().raw_decode(stripped[start:])
    except json.JSONDecodeError as exc:
        raise ValueError(f"{source_name}: cannot decode wrapped JSON: {exc}") from exc
    return value


def read_sources(path: Path, max_member_bytes: int) -> list[tuple[str, bytes]]:
    if not path.exists():
        raise FileNotFoundError(path)

    if path.is_file() and zipfile.is_zipfile(path):
        selected: list[tuple[str, bytes]] = []
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                if info.is_dir() or not is_post_filename(info.filename):
                    continue
                if info.file_size > max_member_bytes:
                    raise ValueError(
                        f"Refusing {info.filename}: {info.file_size} bytes exceeds safety limit"
                    )
                selected.append((info.filename, archive.read(info)))
        return selected

    if path.is_dir():
        files = sorted(
            candidate
            for candidate in path.rglob("*")
            if candidate.is_file() and is_post_filename(candidate.name)
        )
        return [(str(candidate.relative_to(path)), candidate.read_bytes()) for candidate in files]

    if path.is_file() and path.suffix.lower() in {".js", ".json"}:
        return [(path.name, path.read_bytes())]

    raise ValueError("Input must be an X archive ZIP, an extracted directory, or a JS/JSON file")


def iter_wrapped_entries(value: Any) -> Iterable[tuple[str, dict[str, Any]]]:
    if isinstance(value, list):
        for item in value:
            yield from iter_wrapped_entries(item)
        return

    if not isinstance(value, dict):
        return

    for wrapper, format_name in (("tweet", "tweet"), ("noteTweet", "note")):
        payload = value.get(wrapper)
        if isinstance(payload, dict):
            yield format_name, payload
            return

    if any(key in value for key in ("full_text", "created_at", "id_str", "noteTweetId")):
        yield ("note" if "noteTweetId" in value else "tweet"), value
        return

    for key in ("tweets", "noteTweets", "data"):
        nested = value.get(key)
        if isinstance(nested, (list, dict)):
            yield from iter_wrapped_entries(nested)


def nested_get(value: dict[str, Any], *path: str) -> Any:
    current: Any = value
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def first_present(value: dict[str, Any], paths: Iterable[tuple[str, ...]]) -> Any:
    for path in paths:
        result = nested_get(value, *path)
        if result not in (None, ""):
            return result
    return None


def parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        return datetime.strptime(text, TWITTER_DATE).astimezone(timezone.utc)
    except ValueError:
        pass
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def as_string(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def as_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def normalize_for_analysis(text: str) -> str:
    text = URL_RE.sub("<URL>", text)
    text = MENTION_RE.sub("@USER", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def normalize_post(format_name: str, payload: dict[str, Any], source: str) -> dict[str, Any] | None:
    raw_text = first_present(
        payload,
        (
            ("full_text",),
            ("text",),
            ("noteTweetText",),
            ("core", "text"),
        ),
    )
    if raw_text is None:
        return None
    text = html.unescape(str(raw_text)).replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return None

    created_raw = first_present(payload, (("created_at",), ("createdAt",)))
    created = parse_datetime(created_raw)
    post_id = as_string(
        first_present(payload, (("id_str",), ("id",), ("noteTweetId",), ("note_tweet_id",)))
    )
    if not post_id:
        digest = hashlib.sha256(f"{created_raw}\0{text}".encode("utf-8")).hexdigest()[:20]
        post_id = f"derived-{digest}"

    reply_to_id = as_string(
        first_present(
            payload,
            (("in_reply_to_status_id_str",), ("in_reply_to_status_id",), ("inReplyToStatusId",)),
        )
    )
    reply_to_user_id = as_string(
        first_present(
            payload,
            (("in_reply_to_user_id_str",), ("in_reply_to_user_id",), ("inReplyToUserId",)),
        )
    )
    conversation_id = as_string(
        first_present(
            payload,
            (("conversation_id_str",), ("conversation_id",), ("conversationId",)),
        )
    )
    quoted_id = as_string(
        first_present(
            payload,
            (("quoted_status_id_str",), ("quoted_status_id",), ("quotedStatusId",)),
        )
    )
    is_repost = bool(payload.get("retweeted_status")) or text.startswith("RT @")
    if is_repost:
        post_type = "repost"
    elif reply_to_id or reply_to_user_id:
        post_type = "reply"
    elif quoted_id or payload.get("is_quote_status") is True:
        post_type = "quote"
    else:
        post_type = "original"

    return {
        "id": post_id,
        "created_at": created.isoformat().replace("+00:00", "Z") if created else as_string(created_raw),
        "text": text,
        "analysis_text": normalize_for_analysis(text),
        "post_type": post_type,
        "format": format_name,
        "conversation_id": conversation_id,
        "in_reply_to_status_id": reply_to_id,
        "in_reply_to_user_id": reply_to_user_id,
        "quoted_status_id": quoted_id,
        "language": as_string(first_present(payload, (("lang",), ("language",)))),
        "favorite_count": as_int(first_present(payload, (("favorite_count",), ("favoriteCount",)))),
        "repost_count": as_int(first_present(payload, (("retweet_count",), ("repostCount",)))),
        "source_file": source,
    }


def date_key(post: dict[str, Any]) -> datetime:
    return parse_datetime(post.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc)


def post_quality_score(post: dict[str, Any]) -> tuple[int, int]:
    metadata_fields = (
        "conversation_id",
        "in_reply_to_status_id",
        "in_reply_to_user_id",
        "quoted_status_id",
        "language",
        "favorite_count",
        "repost_count",
    )
    metadata_count = sum(post.get(field) is not None for field in metadata_fields)
    return metadata_count, len(post.get("text") or "")


def percentile(values: list[int], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1))
    return float(ordered[index])


def has_emoji(text: str) -> bool:
    return any(unicodedata.category(char) in {"So", "Sk"} and ord(char) > 127 for char in text)


def metric_summary(posts: list[dict[str, Any]], source_files: list[str], excluded: Counter[str]) -> dict[str, Any]:
    char_counts = [len(post["text"]) for post in posts]
    word_counts = [len(WORD_RE.findall(post["text"])) for post in posts]
    line_counts = [post["text"].count("\n") + 1 for post in posts]
    by_year: Counter[str] = Counter()
    for post in posts:
        parsed = parse_datetime(post.get("created_at"))
        by_year[str(parsed.year) if parsed else "unknown"] += 1

    def rate(predicate: Any) -> float:
        return round(100.0 * sum(1 for post in posts if predicate(post["text"])) / len(posts), 1) if posts else 0.0

    dates = [date_key(post) for post in posts if parse_datetime(post.get("created_at"))]
    return {
        "selected_source_files": source_files,
        "post_count": len(posts),
        "excluded_counts": dict(sorted(excluded.items())),
        "date_range_utc": {
            "first": min(dates).isoformat().replace("+00:00", "Z") if dates else None,
            "last": max(dates).isoformat().replace("+00:00", "Z") if dates else None,
        },
        "counts": {
            "by_year": dict(sorted(by_year.items())),
            "by_post_type": dict(sorted(Counter(post["post_type"] for post in posts).items())),
            "by_format": dict(sorted(Counter(post["format"] for post in posts).items())),
            "by_language": dict(
                sorted(Counter(post.get("language") or "unknown" for post in posts).items())
            ),
        },
        "lengths": {
            "characters": {
                "mean": round(statistics.mean(char_counts), 1) if char_counts else 0,
                "median": round(statistics.median(char_counts), 1) if char_counts else 0,
                "p90": percentile(char_counts, 0.9),
            },
            "words": {
                "mean": round(statistics.mean(word_counts), 1) if word_counts else 0,
                "median": round(statistics.median(word_counts), 1) if word_counts else 0,
                "p90": percentile(word_counts, 0.9),
            },
            "lines": {
                "mean": round(statistics.mean(line_counts), 1) if line_counts else 0,
                "median": round(statistics.median(line_counts), 1) if line_counts else 0,
                "p90": percentile(line_counts, 0.9),
            },
        },
        "style_rates_percent": {
            "contains_question_mark": rate(lambda text: "?" in text),
            "contains_exclamation_mark": rate(lambda text: "!" in text),
            "contains_ellipsis": rate(lambda text: "..." in text or "…" in text),
            "contains_emoji_or_symbol": rate(has_emoji),
            "contains_hashtag": rate(lambda text: bool(HASHTAG_RE.search(text))),
            "contains_mention": rate(lambda text: bool(MENTION_RE.search(text))),
            "contains_url": rate(lambda text: bool(URL_RE.search(text))),
            "is_multiline": rate(lambda text: "\n" in text),
        },
    }


def stratified_sample(posts: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    buckets: dict[tuple[str, str], deque[dict[str, Any]]] = defaultdict(deque)
    for post in sorted(posts, key=date_key, reverse=True):
        parsed = parse_datetime(post.get("created_at"))
        year = str(parsed.year) if parsed else "unknown"
        buckets[(year, post["post_type"])].append(post)
    keys = sorted(buckets, reverse=True)
    selected: list[dict[str, Any]] = []
    while keys and len(selected) < limit:
        next_keys: list[tuple[str, str]] = []
        for key in keys:
            if buckets[key] and len(selected) < limit:
                selected.append(buckets[key].popleft())
            if buckets[key]:
                next_keys.append(key)
        keys = next_keys
    return selected


def write_markdown_sample(path: Path, title: str, posts: list[dict[str, Any]]) -> None:
    lines = [f"# {title}", "", "Handles and URLs are normalized in this analysis view.", ""]
    for post in posts:
        lines.extend(
            [
                f"## {post.get('created_at') or 'unknown date'} · {post['post_type']} · {post['format']}",
                "",
                post["analysis_text"],
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def write_thread_groups(path: Path, posts: list[dict[str, Any]], limit: int) -> int:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for post in posts:
        conversation_id = post.get("conversation_id")
        if conversation_id:
            groups[conversation_id].append(post)
    sequences = [group for group in groups.values() if len(group) >= 2]
    sequences.sort(key=lambda group: max(date_key(post) for post in group), reverse=True)
    sequences = sequences[:limit]

    lines = [
        "# Authored Conversation Groups",
        "",
        "These are groups of two or more archived posts sharing a conversation ID. Some may be replies in another person's conversation rather than self-authored threads.",
        "",
    ]
    for index, group in enumerate(sequences, start=1):
        ordered = sorted(group, key=date_key)
        lines.extend([f"## Group {index}", ""])
        for position, post in enumerate(ordered, start=1):
            lines.extend([f"{position}. {post['analysis_text']}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")
    return len(sequences)


def parse_boundary(value: str | None, is_until: bool) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(f"Invalid date {value!r}; expected YYYY-MM-DD") from exc
    if is_until:
        parsed = parsed.replace(hour=23, minute=59, second=59, microsecond=999999)
    return parsed


def main() -> int:
    args = parse_args()
    if args.sample_size < 1 or args.thread_limit < 0 or args.max_member_mb < 1:
        raise ValueError("sample-size and max-member-mb must be positive; thread-limit cannot be negative")

    allowed_types = {item.strip() for item in args.post_types.split(",") if item.strip()}
    valid_types = {"original", "reply", "quote", "repost"}
    if not allowed_types or not allowed_types <= valid_types:
        raise ValueError(f"post-types must be a subset of {sorted(valid_types)}")
    since = parse_boundary(args.since, is_until=False)
    until = parse_boundary(args.until, is_until=True)
    if since and until and since > until:
        raise ValueError("--since must not be later than --until")

    source_path = Path(args.archive).expanduser().resolve()
    sources = sorted(
        read_sources(source_path, args.max_member_mb * 1024 * 1024),
        key=lambda item: item[0],
    )
    if not sources:
        raise ValueError(
            "No tweet/tweets/note-tweet JS or JSON files were found. "
            "Provide the archive ZIP, extracted archive directory, or the post data file directly."
        )

    normalized: list[dict[str, Any]] = []
    parse_errors: list[str] = []
    for source_name, raw in sources:
        try:
            value = decode_js_or_json(raw, source_name)
        except ValueError as exc:
            parse_errors.append(str(exc))
            continue
        for format_name, payload in iter_wrapped_entries(value):
            post = normalize_post(format_name, payload, source_name)
            if post:
                normalized.append(post)

    if not normalized:
        detail = f" Parse errors: {'; '.join(parse_errors)}" if parse_errors else ""
        raise ValueError(f"No recognizable posts were found in the selected files.{detail}")

    deduplicated: dict[str, dict[str, Any]] = {}
    excluded: Counter[str] = Counter()
    for post in normalized:
        if post["id"] in deduplicated:
            excluded["duplicate_id"] += 1
            if post_quality_score(post) > post_quality_score(deduplicated[post["id"]]):
                deduplicated[post["id"]] = post
            continue
        deduplicated[post["id"]] = post

    selected: list[dict[str, Any]] = []
    for post in deduplicated.values():
        if post["post_type"] not in allowed_types:
            excluded[f"post_type:{post['post_type']}"] += 1
            continue
        created = parse_datetime(post.get("created_at"))
        if since and (not created or created < since):
            excluded["before_since"] += 1
            continue
        if until and (not created or created > until):
            excluded["after_until"] += 1
            continue
        selected.append(post)

    selected.sort(key=date_key)
    if not selected:
        raise ValueError("All posts were excluded by the requested filters")

    output = Path(args.output).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    with (output / "posts.jsonl").open("w", encoding="utf-8") as handle:
        for post in selected:
            handle.write(json.dumps(post, ensure_ascii=False, sort_keys=True) + "\n")

    source_files = [name for name, _ in sources]
    summary = metric_summary(selected, source_files, excluded)
    summary["filters"] = {
        "since": args.since,
        "until": args.until,
        "post_types": sorted(allowed_types),
    }
    summary["parse_errors"] = parse_errors
    (output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    recent = sorted(selected, key=date_key, reverse=True)[: args.sample_size]
    write_markdown_sample(output / "sample-recent.md", "Recent Post Sample", recent)
    write_markdown_sample(
        output / "sample-stratified.md",
        "Stratified Post Sample",
        stratified_sample(selected, args.sample_size),
    )
    thread_count = write_thread_groups(output / "thread-groups.md", selected, args.thread_limit)

    print(
        json.dumps(
            {
                "output": str(output),
                "posts": len(selected),
                "thread_groups": thread_count,
                "source_files": source_files,
                "warnings": parse_errors,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, ValueError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
