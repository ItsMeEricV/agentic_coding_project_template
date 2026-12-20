#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["openrouter"]
# ///
"""
agent_code_reviewer.py — Config-driven second-opinion code reviewer

Used by Claude as a collaboration tool to get architecture reviews, edge case
audits, and second opinions from another model. Claude is the sole code writer —
the reviewer provides feedback only.

The available models are data, not code: they live in the roster at
`cli/agent_reviewer.toml` next to this script. Each entry declares a `key`
(passed to --model), an `access_method` (which API to speak), and an `id` (the
model identifier that API expects). Add a model by editing the roster; adding a
new *access method* is the only change that needs Python.

  uv run cli/agent_code_reviewer.py --list             # resolved roster + key status
  uv run cli/agent_code_reviewer.py --find-model astra # search for a new model id
  uv run cli/agent_code_reviewer.py --check-versions   # newer ids per entry, new families

Setup:
  Only the access methods you actually use need a key.
    openrouter  OPENROUTER_API_KEY
                https://openrouter.ai/keys
    gemini_api  GEMINI_API_KEY
                https://aistudio.google.com/api-keys → create a Tier 1 key
                (free-tier rate limits are too low for PR review)
    openai_api  OPENAI_API_KEY
                https://platform.openai.com/api-keys
    agy_cli     no key: Antigravity's `agy` CLI on PATH, signed in. Billed to
                the plan's quota, not per token. A prompt over ~190K
                characters goes in parts, one turn each, and every turn
                re-reads the ones before it, so a big diff costs more quota.

PR Review Mode (--pr):
  Fetches the PR diff via `gh` (built locally with `git diff` when GitHub
  refuses one over 20,000 lines), sends it to the selected model for line-level
  review, and posts comments directly on the PR as inline review comments.
  Each comment is prefixed with the entry's attribution tag, e.g. **[GEMINI]**.
  A comment at a file and line that tag already commented on is skipped, so a
  repeat run does not restate settled points. `--dry-run` prints the review
  as JSON instead of posting it.

    uv run cli/agent_code_reviewer.py --pr 60
    uv run cli/agent_code_reviewer.py --model codex --pr 60
    uv run cli/agent_code_reviewer.py --pr 60 --file docs/rfcs/0009.md

  The whole diff goes in one pass, sized to the entry's `context_window` less
  its `max_output_tokens` (32K if unset). A diff that does not fit is refused (exit 3) with the roster
  entries that would take it — nothing is silently truncated. `--file` (repeatable)
  attaches design docs or sibling-layer code as read-only context so the
  reviewer judges the diff against the real contract, not a guess at it.

  The reviewer never sees lockfiles, docs, or generated output (--ignore-path
  --help lists them); on a diff still over 150K tokens, tests and then
  migrations are trimmed too (--trim-above). --keep-path overrides both. The
  prompt names what was left out. stdout carries `usage: <tokens>; cost $<usd>`
  (cost where OpenRouter reports it) and `excluded: <category>: <count>, ...`,
  or, with --dry-run, both as `usage` and `excluded` keys in the JSON.

  Besides its comments the reviewer may nominate up to three focus areas: an
  invariant it could not settle from the diff alone, and the files that
  enforce it. They go in the review body and, with per-file churn, into
  /tmp/agent_reviewer_<owner>_<repo>_pr<N>_focus.json for the skill to turn
  into vertical slices (`--only-path` to the area's files, `--file` for its
  sibling interfaces). A run with --only-path or --ignore-path is a slice: it
  leaves that file's nominations alone and is admitted only if the whole pass
  recorded there nominated an area or ran over 150K tokens, judged the same
  PR head, and has had fewer than three slices since (exit 4 otherwise).

Version Check:
  A review run (a message or --pr) and --catalog-notice fetch OpenRouter's
  public catalog at most once a day per roster (~1 MB, no key), cached at
  /tmp/agent_reviewer_catalog_<roster hash>.json; editing the roster refetches.
  Until the roster's `catalog_reviewed` date moves past them, every such run
  reports two kinds of listing: a higher major version of an entry's family,
  preview or final (claude-opus-5.5 -> claude-opus-6), and a family the roster
  does not use from a vendor it does (gemini-4-argon). A minor bump
  (grok-4.6 -> grok-4.7) is reported on the fetching run only. A review run
  prints the report to stderr and carries on; --catalog-notice prints it to
  stdout for the session-start adapters (.claude/hooks/catalog-notice.sh for
  Claude Code, .pi/extensions/catalog-notice.ts for pi), so it reaches the user
  however deep the reviewing agent ran. A failed fetch is reported, never
  fatal: the stale cache stands, or the check is skipped. --skip-version-check
  skips the check for one run.

Conversation History:
  - One file per roster entry: /tmp/agent_reviewer_<key>.json
  - Persists across invocations; cleared on system reboot or via --reset.
  - --history prints the selected entry's history as formatted JSON.
  - TTL-pruned (default 30 min, --ttl 0 disables) and optionally scoped to a
    --session id. A session mismatch discards the whole file rather than
    replaying a prior run's diff into an unrelated call.

Usage:
  uv run cli/agent_code_reviewer.py "Your question here"
  uv run cli/agent_code_reviewer.py --model codex "Same question via Codex"
  uv run cli/agent_code_reviewer.py --file path/to/file.ts "Review this code"
  uv run cli/agent_code_reviewer.py --pr 60 --file docs/rfcs/0009.md --file core/session.ts
  uv run cli/agent_code_reviewer.py --pr 60 "Focus on error handling"
  uv run cli/agent_code_reviewer.py --pr 60 --only-path 'core/session/' --only-path 'apps/api/session.ts'
  uv run cli/agent_code_reviewer.py --model grok --pr 60
  uv run cli/agent_code_reviewer.py --pr 60 --dry-run
  uv run cli/agent_code_reviewer.py --pr 60 --skip-version-check
  uv run cli/agent_code_reviewer.py --reset "Start fresh conversation"
  uv run cli/agent_code_reviewer.py --session abc123 "Scoped to this session"
  uv run cli/agent_code_reviewer.py --ttl 60 "Keep history for 1 hour"
  uv run cli/agent_code_reviewer.py --system "You are a security auditor" "Check for XSS"
  uv run cli/agent_code_reviewer.py --list --verbose
  uv run cli/agent_code_reviewer.py --find-model "gpt-6"
  uv run cli/agent_code_reviewer.py --check-versions

  Running under bare `python3` works for every access method except
  `openrouter`, whose SDK import is deferred until that adapter is used.

Environment:
  OPENROUTER_API_KEY           — Required for openrouter entries.
  GEMINI_API_KEY               — Required for gemini_api entries.
  OPENAI_API_KEY               — Required for openai_api entries.
  AGENT_REVIEWER_SYSTEM_PROMPT — Optional. System prompt override
                                 (falls back to GEMINI_SYSTEM_PROMPT).

Exit codes:
  0  success
  1  API error, missing API key, or a `gh` operation failed
  2  roster problem: unreadable/invalid agent_reviewer.toml, or --model naming
     a key that does not exist
  3  --pr diff does not fit the selected model's context window; the message
     names the roster entries that would take it
  4  a slice run (--only-path / --ignore-path) the whole-diff pass did not
     earn: no pass yet, PR head moved, no nomination under 150K tokens, or
     three slices already ran
  5  the model's reply was empty, or it stopped on its output budget, a
     content filter, or a provider error, or (--pr) it was not valid JSON;
     nothing is posted or saved, and stderr carries the stop reason, token
     usage, and generation id (and the raw reply, when it was not JSON)
"""

from __future__ import annotations

import argparse
import calendar
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict, get_args

# --- Config ---

CONFIG_PATH: Path = Path(__file__).resolve().parent / "agent_reviewer.toml"

DEFAULT_TTL_MINUTES: int = 30

# A model call is retried on 429, 5xx, and timeouts: one backoff per retry,
# so len(RETRY_BACKOFF_SECONDS) + 1 attempts in all. Anything else (4xx, bad
# JSON, auth) fails on the first attempt.
RETRY_BACKOFF_SECONDS: tuple[float, ...] = (2.0, 8.0)
RETRYABLE_STATUS: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})

DEFAULT_SYSTEM_PROMPT: str = (
    "You are a staff-level software architect reviewing code and designs. "
    "Be direct and concise — you cost money per token, so don't waste them. "
    "Focus on: edge cases the author likely missed, performance implications "
    "(no shortcuts), cost-saving opportunities (infra, API calls, storage), "
    "and security concerns. Flag issues by severity. Praise budget: at most 2 "
    "sentences, only in the opening overall assessment, and only if genuinely "
    "warranted — omit it entirely when nothing stands out. Everything after "
    "that assessment must flag what needs attention."
)

PR_REVIEW_SYSTEM_PROMPT: str = (
    "You are a staff-level software architect performing an inline code review on a GitHub PR diff. "
    "Be direct and concise. Focus on bugs, edge cases, performance, security, and cost.\n\n"
    "Each diff line inside a hunk is prefixed with `L<lineno>` indicating its line number in the "
    "NEW file (right side of the diff). Use that exact number in the `line` field — do NOT compute "
    "line numbers yourself by counting hunk lines.\n\n"
    "The diff may be preceded by a <pr_description>...</pr_description> block containing the "
    "pull request title and description written by the PR author. This is the author's framing "
    "of their own change — use it for context (intent, design decisions, scope), but don't trust "
    "it unconditionally. Push back on issues you find even if the description says otherwise.\n\n"
    "A <context_files>...</context_files> block may follow, holding files the author attached "
    "for context: design decisions, RFCs, or code from a layer the diff depends on. Each line "
    "carries a `cat -n` style line-number prefix that is not part of the file. Read them "
    "to learn the contracts and deliberate rulings the diff is written against, and judge the "
    "diff by them. They are not under review: never emit a comment whose path is one of them.\n\n"
    "An <excluded_files>...</excluded_files> block may list, by category, files the PR changes "
    "that were left out of the diff: docs, lockfiles, generated output, paths the author "
    "filtered, and on a large PR some tests or migrations. You have not seen them. Never "
    "comment on them, and do not report a test or doc as missing when it is listed there.\n\n"
    "IMPORTANT: Respond with a JSON object containing:\n"
    '- "summary": A 2-3 sentence overall assessment, which may include at most 2 sentences '
    "of praise if genuinely warranted (praise is optional — omit it entirely when nothing "
    "stands out; never manufacture it to soften the review)\n"
    '- "comments": An array of inline comments, each with:\n'
    '  - "path": The file path (from the diff header)\n'
    '  - "line": The line number in the NEW file (the `L<lineno>` value of the targeted line)\n'
    '  - "code_excerpt": A VERBATIM copy of the targeted line\'s code (without the `L<lineno>` '
    "prefix and without the diff marker `+`/space; preserve leading indentation and the rest of "
    "the line exactly). This is used to snap your comment to the right line if `line` is off.\n"
    '  - "body": The review comment (use markdown). Prefix with severity: 🔴 CRITICAL, 🟠 HIGH, 🟡 MEDIUM, 🔵 LOW\n'
    '- "focus_areas": OPTIONAL, at most 3. Areas where you are UNCERTAIN whether an invariant '
    "holds and a focused second pass, with the code that enforces it attached, would settle "
    "it. Not places you already commented on, and not a restatement of your comments. Each has:\n"
    '  - "title": a short name for the area\n'
    '  - "invariant": the property to check, stated so a reviewer could test it\n'
    '  - "paths": files in or beside this diff a focused pass must see together\n'
    '  - "why": what in this diff left it unsettled (a producer or enforcer you could not see, '
    "a race you could not trace to its end)\n\n"
    "Only comment on lines that are ADDED or CHANGED (+ lines in the diff). "
    "Do NOT comment on deleted lines or unchanged context lines. "
    "When the author asks you to check a named invariant, 'it holds' and 'unsettled from "
    "what I can see' are complete answers; do not manufacture a finding to justify the pass, "
    "and do not demand that an invariant hold across concurrent requests unless it says so.\n\n"
    "NEVER put praise in an inline comment — every entry in `comments` must flag something "
    "that needs attention. If a line has nothing wrong with it, emit no comment for it. "
    "Praise belongs only in `summary`, capped at 2 sentences. "
    "Return ONLY valid JSON, no markdown fences."
)

# PR files the reviewer never sees, by category. Prose and license text are not
# code; lockfiles and generated output are machine-written, and one lockfile
# alone can be 10K+ tokens that crowd out the real diff. `--keep-path` overrides.
NEVER_SEND: dict[str, list[str]] = {
    "lockfiles": [
        f"**/{name}"
        for name in (
            "package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock",
            "bun.lock", "bun.lockb", "uv.lock", "poetry.lock", "Pipfile.lock", "Cargo.lock",
            "go.sum", "Gemfile.lock", "composer.lock", "flake.lock", "mix.lock",
            "pubspec.lock", "Package.resolved", "packages.lock.json",
        )
    ],
    "docs": ["*.md", "*.mdx", "*.rst", "*.adoc", "docs/", ".trail/", "*LICENSE*", "*LICENCE*"],
    "generated": [
        "*.generated.*", "**/dist/", "**/vendor/", "*.min.js", "*.min.css", "*.js.map",
        "*.css.map", "*.snap",
    ],
}

# Markdown a program reads (prompt templates, rendered-file snapshots) is code
# input, not prose: it is exempt from the "docs" category.
CODE_INPUT_MARKDOWN: list[str] = ["**/prompts/", "*.prompt.md", "**/__snapshots__/"]

# A first-hunk header line carrying one of these marks a file as generated: the
# `@generated` convention and Go's "Code generated ... DO NOT EDIT.".
GENERATED_MARKER: re.Pattern[str] = re.compile(r"@generated\b|\bDO NOT EDIT\b")

# Kept unless the PR is large (see DEFAULT_TRIM_ABOVE_TOKENS): tests carry the
# author's intent, and migrations are code that can be wrong. Tests go first.
TRIM_WHEN_LARGE: dict[str, list[str]] = {
    "tests": [
        "*.test.*", "*.spec.*", "*_test.*", "**/test_*.py", "*.fixture.*", "**/__tests__/",
        "**/__mocks__/", "**/__snapshots__/", "**/test/", "**/tests/", "**/test-support/",
        "**/testdata/", "**/fixtures/",
    ],
    "migrations": ["**/migrations/", "**/migrate/", "**/alembic/versions/"],
}

# Stems too common to tie a test to a changed source file by name.
GENERIC_STEMS: frozenset[str] = frozenset(
    {"index", "main", "mod", "lib", "__init__", "constants", "types", "utils", "helpers",
     "config", "package", "schema"}
)


# ---------------------------------------------------------------------------
# Roster
# ---------------------------------------------------------------------------
#
# The set of reviewable models is data, loaded from agent_reviewer.toml. An
# entry's `access_method` IS its wire protocol — `id` alone cannot tell the
# script whether to speak Gemini's generateContent or OpenAI's Responses API,
# and inferring it from the model id would break the first time a vendor
# renames a family.

AccessMethod = Literal["openrouter", "gemini_api", "openai_api", "agy_cli"]
ACCESS_METHODS: tuple[AccessMethod, ...] = get_args(AccessMethod)

REQUIRED_FIELDS: tuple[str, ...] = ("key", "name", "access_method", "id")
OPTIONAL_FIELDS: tuple[str, ...] = (
    "tag", "store", "context_window", "max_output_tokens", "effort"
)

# `agy --effort` values; an agy_cli entry without `effort` takes agy's default.
AGY_EFFORTS: frozenset[str] = frozenset({"none", "low", "medium", "high", "xhigh", "max"})

# Window assumed for a roster entry that declares none. Deliberately small: a
# too-generous guess truncates nothing but overflows the model, which fails
# late and expensively. Declare the real figure (`--find-model` prints it).
DEFAULT_CONTEXT_WINDOW: int = 128_000

# Rough chars-per-token for code and diffs, used to turn a token window into a
# character budget without a tokenizer dependency. Set a little below the ~3.3
# measured on a large TypeScript PR, so the estimate errs high and a diff near
# the limit is refused here (exit 3) rather than by the model.
CHARS_PER_TOKEN: float = 3.2

# Tokens held back from the window for the reply when sizing a --pr diff, for
# an entry that declares no `max_output_tokens`. Such an entry sends no output
# cap, so the provider's own default applies; one that declares it sends it as
# the cap and holds back exactly that.
REPLY_RESERVE_TOKENS: int = 32_000

# Where per-model history and per-PR focus files live. Tests pass a temp dir.
STATE_DIR: Path = Path("/tmp")

# String-keyed JSON whose shape is owned by a remote API or the model. Typed
# loosely on purpose: the runtime isinstance checks at each parse site are the
# real validation, and a TypedDict here would promise more than they verify.
JsonDict = dict[str, Any]


class ConfigError(Exception):
    """Roster missing, unreadable, or invalid. main() exits 2 on these."""


@dataclass(frozen=True)
class ModelEntry:
    """One [[models]] table from the roster."""

    key: str
    name: str
    access_method: AccessMethod
    id: str
    tag: str
    store: bool = False
    context_window: int = DEFAULT_CONTEXT_WINDOW
    max_output_tokens: int | None = None  # None: send no cap
    effort: str | None = None  # agy_cli only: passed as `agy --effort`


class DiffTooLargeError(Exception):
    """A --pr diff that overflows the selected entry's window. main() exits 3."""


class SliceGateError(Exception):
    """A slice run the whole pass did not earn. main() exits 4."""


class IncompleteReplyError(Exception):
    """An empty, cut-off, or (--pr) non-JSON model reply, refused before it is posted. main() exits 5."""


MAX_FOCUS_AREAS: int = 3

# A slice (a --pr run with --only-path or --ignore-path) is a second read of
# code the whole pass already covered. The script lets one run only when that
# pass nominated a focus area or was itself large enough that attention per
# line was the problem, and never more than MAX_SLICE_RUNS per whole pass.
SLICE_GATE_TOKENS: int = 150_000
MAX_SLICE_RUNS: int = 3

# Tests, then migrations, are trimmed only while the rest of the diff is over
# this. It is the size at which the slice gate already calls attention per line
# the problem, and about $0.75 of input at $5/M; reviews of real sessions run
# 40K-100K tokens, so a typical PR still goes whole, tests included.
DEFAULT_TRIM_ABOVE_TOKENS: int = SLICE_GATE_TOKENS


class ChurnEntry(TypedDict):
    path: str
    lines: int


class FocusRecord(TypedDict):
    """On-disk record of a whole-diff pass; the slice gate reads it back."""

    repo: str
    pr: str
    head: str
    diff_tokens: int
    focus_areas: list[JsonDict]
    churn: list[ChurnEntry]
    slices: list[str]


@dataclass(frozen=True)
class FocusArea:
    """An invariant the whole-diff pass could not settle; a candidate vertical slice."""

    title: str
    invariant: str
    paths: list[str]
    why: str


@dataclass(frozen=True)
class Roster:
    entries: list[ModelEntry]
    default_key: str
    catalog_reviewed: date
    merge_gate_reviewers: tuple[str, ...] = ()

    def get(self, key: str) -> ModelEntry:
        for entry in self.entries:
            if entry.key == key:
                return entry
        valid = ", ".join(e.key for e in self.entries)
        raise ConfigError(f"unknown model {key!r}; valid keys: {valid}")

    def default_entry(self) -> ModelEntry:
        return self.get(self.default_key)


def parse_config(raw: JsonDict) -> Roster:
    """Validate a parsed roster. Pure — takes the toml dict, not a path.

    Strict on purpose: this file is hand-edited, and a silently-ignored typo
    (`tags = "GEMINI"`) would surface much later as a wrong PR comment."""
    default = raw.get("default")
    if not isinstance(default, str) or not default:
        raise ConfigError("roster needs a top-level `default = \"<key>\"`")

    reviewed = raw.get("catalog_reviewed")
    # A TOML datetime parses to a date subclass; the roster wants the bare day.
    if not isinstance(reviewed, date) or isinstance(reviewed, datetime):
        raise ConfigError(
            "roster needs a top-level `catalog_reviewed = YYYY-MM-DD` (an unquoted "
            "TOML date): the day the model catalog was last weighed against it"
        )

    models = raw.get("models")
    if not isinstance(models, list) or not models:
        raise ConfigError("roster needs at least one [[models]] entry")

    entries: list[ModelEntry] = []
    seen: set[str] = set()
    for i, model in enumerate(models):
        where = f"[[models]] #{i + 1}"
        if not isinstance(model, dict):
            raise ConfigError(f"{where}: not a table")

        for field in REQUIRED_FIELDS:
            value = model.get(field)
            if not isinstance(value, str) or not value:
                raise ConfigError(f"{where}: missing or empty required field `{field}`")

        unknown = set(model) - set(REQUIRED_FIELDS) - set(OPTIONAL_FIELDS)
        if unknown:
            allowed = ", ".join(REQUIRED_FIELDS + OPTIONAL_FIELDS)
            raise ConfigError(
                f"{where}: unknown field(s) {', '.join(sorted(unknown))}; allowed: {allowed}"
            )

        key = model["key"]
        if key in seen:
            raise ConfigError(f"{where}: duplicate key {key!r}")
        seen.add(key)

        access_method = model["access_method"]
        if access_method not in ACCESS_METHODS:
            raise ConfigError(
                f"{where}: unknown access_method {access_method!r}; "
                f"expected one of {', '.join(ACCESS_METHODS)}"
            )

        tag = model.get("tag", key.upper())
        if not isinstance(tag, str) or not tag:
            raise ConfigError(f"{where}: `tag` must be a non-empty string")

        store = model.get("store", False)
        if not isinstance(store, bool):
            raise ConfigError(f"{where}: `store` must be a boolean")
        if store and access_method != "openai_api":
            raise ConfigError(
                f"{where}: `store` is only valid on openai_api entries "
                f"(this one is {access_method})"
            )

        effort = model.get("effort")
        if effort is not None:
            if access_method != "agy_cli":
                raise ConfigError(
                    f"{where}: `effort` is only valid on agy_cli entries "
                    f"(this one is {access_method})"
                )
            if effort not in AGY_EFFORTS:
                raise ConfigError(
                    f"{where}: `effort` must be one of {', '.join(sorted(AGY_EFFORTS))}"
                )

        context_window = _positive_int(model, "context_window", DEFAULT_CONTEXT_WINDOW, where)
        max_output = None
        if "max_output_tokens" in model:
            max_output = _positive_int(model, "max_output_tokens", 0, where)
            if max_output >= context_window:
                raise ConfigError(f"{where}: `max_output_tokens` must be below `context_window`")

        entries.append(
            ModelEntry(
                key=key,
                name=model["name"],
                access_method=access_method,
                id=model["id"],
                tag=tag,
                store=store,
                context_window=context_window,
                max_output_tokens=max_output,
                effort=effort,
            )
        )

    if default not in seen:
        raise ConfigError(
            f"default {default!r} matches no entry; valid keys: {', '.join(sorted(seen))}"
        )

    # Read by hooks/require-review-before-merge.sh; validated here so a typo
    # fails on the next review run instead of blocking every large merge.
    gate = raw.get("merge_gate_reviewers", [])
    if not isinstance(gate, list) or not all(isinstance(k, str) and k for k in gate):
        raise ConfigError("`merge_gate_reviewers` must be a list of roster keys")
    unknown_gate = [k for k in gate if k not in seen]
    if unknown_gate:
        raise ConfigError(
            f"`merge_gate_reviewers` names no entry: {', '.join(unknown_gate)}; "
            f"valid keys: {', '.join(sorted(seen))}"
        )
    return Roster(
        entries=entries,
        default_key=default,
        catalog_reviewed=reviewed,
        merge_gate_reviewers=tuple(gate),
    )


def _positive_int(model: JsonDict, field: str, default: int, where: str) -> int:
    value = model.get(field, default)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ConfigError(f"{where}: `{field}` must be a positive integer (tokens)")
    return value


def load_config(path: Path = CONFIG_PATH) -> Roster:
    try:
        raw = tomllib.loads(path.read_text())
    except FileNotFoundError:
        raise ConfigError(f"roster not found: {path}") from None
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path}: invalid TOML: {exc}") from None
    return parse_config(raw)


def format_roster(roster: Roster, verbose: bool = False) -> str:
    """--list output: what is available and what is actually usable today."""
    rows = []
    for entry in roster.entries:
        adapter = make_adapter(entry)
        marker = "*" if entry.key == roster.default_key else " "
        row = [
            f"{entry.key}{marker}",
            entry.access_method,
            entry.id,
            _compact_count(entry.context_window),
            _compact_count(entry.max_output_tokens) if entry.max_output_tokens else "-",
            "set" if adapter.api_key() else f"MISSING: {adapter.missing_credential()}",
        ]
        if verbose:
            row.insert(1, entry.name)
            row.append(f"[{entry.tag}]")
        rows.append(row)

    headers = ["KEY", "ACCESS", "ID", "CONTEXT", "OUTPUT", "API KEY"]
    if verbose:
        headers.insert(1, "NAME")
        headers.append("TAG")
    return _render_table(headers, rows) + "\n\n* = default"


def _render_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(r[i]) for r in [headers] + rows) for i in range(len(headers))]
    lines = ["  ".join(h.ljust(w) for h, w in zip(headers, widths)).rstrip()]
    lines += ["  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Model catalog lookup (--find-model)
# ---------------------------------------------------------------------------
#
# Answers "what is the exact id for the model I know by its marketing name",
# so a roster entry is never a guessed slug. OpenRouter only: its catalog is
# public (no key), so this works on a fresh clone before any setup, and it
# lists every family the roster uses. The two direct-API access methods reach
# models that are listed here too — only their `id` spelling differs.

OPENROUTER_CATALOG_URL: str = "https://openrouter.ai/api/v1/models"

# The version check rides on review runs, so its fetch is daily and its timeout
# short: the user is waiting on the review, not the check.
VERSION_CHECK_INTERVAL_SECONDS: int = 24 * 60 * 60
VERSION_CHECK_TIMEOUT_SECONDS: int = 5


@dataclass(frozen=True)
class CatalogModel:
    """One model from a provider catalog, reduced to what picking one needs."""

    id: str
    name: str
    context_length: int
    prompt_price: float  # USD per million tokens
    completion_price: float
    alias_target: str  # "" unless this id is a floating alias
    is_batch: bool
    created: int = 0  # unix seconds the catalog listed it; 0 when unknown
    text_only: bool = True  # outputs text alone, not images or audio
    max_output: int = 0  # the top provider's completion cap; 0 when unlisted

    @property
    def sort_key(self) -> tuple[int, int, str]:
        # Pinned interactive ids first: they are what a roster entry should
        # name. Aliases drift under a fixed roster `name`; batch variants are
        # queued rather than interactive.
        return (bool(self.alias_target), self.is_batch, self.id)


def parse_openrouter_catalog(payload: JsonDict) -> list[CatalogModel]:
    """Reduce an OpenRouter /models response to CatalogModels. Pure."""
    models = []
    for raw in payload.get("data", []):
        model_id = raw.get("id", "")
        if not model_id:
            continue
        pricing = raw.get("pricing") or {}
        outputs = (raw.get("architecture") or {}).get("output_modalities") or ["text"]
        models.append(
            CatalogModel(
                id=model_id,
                name=raw.get("name") or model_id,
                context_length=int(raw.get("context_length") or 0),
                prompt_price=_per_million(pricing.get("prompt")),
                completion_price=_per_million(pricing.get("completion")),
                alias_target=((raw.get("alias_target") or {}).get("slug") or ""),
                is_batch=model_id.endswith(":batch"),
                created=int(raw.get("created") or 0),
                text_only=outputs == ["text"],
                max_output=int((raw.get("top_provider") or {}).get("max_completion_tokens") or 0),
            )
        )
    return models


def _per_million(price: object) -> float:
    """Catalog prices are USD per token as strings; humans compare per M."""
    try:
        return float(price) * 1_000_000  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


# Release-stage tokens. They mark where a model is in its life, not which model
# it is, so they are dropped from the family: `gemini-3.1-pro-preview` and a later
# `gemini-3.1-pro` are the same family, and the final release counts as newer.
STAGE_TOKENS: frozenset[str] = frozenset({"preview", "beta", "exp", "experimental"})


def model_family(model_id: str) -> tuple[str, tuple[int, ...]]:
    """Split an id into (family, version): `anthropic/claude-opus-5.5` ->
    ("anthropic/claude-opus", (5, 5)). The version is the first numeric token plus
    any integer tokens right after it (`claude-3-5-sonnet` -> (3, 5)). Stage tokens
    (STAGE_TOKENS) are dropped; every other token, suffixes and `:variant`
    included, is the family, so `-pro`, `-mini`, and `:free` never pass as
    upgrades of the plain id."""
    vendor, _, rest = model_id.rpartition("/")
    tokens = rest.split("-")
    k = next((i for i, t in enumerate(tokens) if re.fullmatch(r"\d+(\.\d+)*", t)), None)
    if k is None:
        name = [t for t in tokens if t not in STAGE_TOKENS]
        return (f"{vendor}/{'-'.join(name)}" if vendor else "-".join(name)), ()
    version = [int(part) for part in tokens[k].split(".")]
    j = k + 1
    while j < len(tokens) and re.fullmatch(r"\d+", tokens[j]):
        version.append(int(tokens[j]))
        j += 1
    name = [t for t in tokens[:k] + tokens[j:] if t not in STAGE_TOKENS]
    family = "-".join(name)
    return (f"{vendor}/{family}" if vendor else family), tuple(version)


def is_prerelease(model_id: str) -> bool:
    rest = model_id.rpartition("/")[2].split(":", 1)[0]
    return any(token in STAGE_TOKENS for token in rest.split("-"))


@dataclass(frozen=True)
class VersionReport:
    entry: ModelEntry
    in_catalog: bool
    current: CatalogModel | None  # the catalog row the entry resolved to
    newest: CatalogModel | None  # a newer pinned id in the same family, else None


def _is_newer(candidate: CatalogModel, current: CatalogModel) -> bool:
    """Listing date decides: vendors disagree on whether 4.20 follows 4.6 (xAI's
    does not), so the version tuple is only a fallback when a date is missing.
    A pre-release is never newer than a final release."""
    if is_prerelease(candidate.id) and not is_prerelease(current.id):
        return False
    if candidate.created and current.created:
        return candidate.created > current.created
    cand_version, cur_version = model_family(candidate.id)[1], model_family(current.id)[1]
    if cand_version == cur_version:
        return is_prerelease(current.id) and not is_prerelease(candidate.id)
    return cand_version > cur_version


def _pinned(catalog: list[CatalogModel]) -> list[CatalogModel]:
    return [m for m in catalog if not m.alias_target and not m.is_batch]


def _resolve(entry: ModelEntry, pinned: list[CatalogModel]) -> CatalogModel | None:
    """Direct-API ids (`gemini-3.1-pro-preview`) match the catalog id ending `/<id>`."""
    return next((m for m in pinned if m.id == entry.id or m.id.endswith("/" + entry.id)), None)


def _newer(current: CatalogModel, pinned: list[CatalogModel]) -> list[CatalogModel]:
    family = model_family(current.id)[0]
    return [
        m
        for m in pinned
        if m.id != current.id and model_family(m.id)[0] == family and _is_newer(m, current)
    ]


def _latest(models: list[CatalogModel]) -> CatalogModel | None:
    return max(models, key=lambda m: (m.created, model_family(m.id)[1]), default=None)


def _review_cutoff(roster: Roster) -> int:
    """Unix seconds from which a listing is unreviewed. A listing on the
    reviewed day itself counts as reviewed."""
    return calendar.timegm(roster.catalog_reviewed.timetuple()) + 24 * 60 * 60


def check_versions(roster: Roster, catalog: list[CatalogModel]) -> list[VersionReport]:
    """For each roster entry, the newest same-family pinned catalog id, if newer.
    Aliases and batch variants are never offered as upgrades."""
    pinned = _pinned(catalog)
    reports: list[VersionReport] = []
    for entry in roster.entries:
        current = _resolve(entry, pinned)
        if current is None:
            reports.append(VersionReport(entry, in_catalog=False, current=None, newest=None))
            continue
        newest = _latest(_newer(current, pinned))
        reports.append(VersionReport(entry, in_catalog=True, current=current, newest=newest))
    return reports


def major_jumps(roster: Roster, catalog: list[CatalogModel]) -> list[VersionReport]:
    """Entries whose family gained a higher major version (`opus-5.5` -> `opus-6`)
    after `catalog_reviewed`, each with the newest such id. A preview counts:
    vendors ship majors as months-long previews, and _is_newer's rule against
    previews guards bump suggestions, not news. Gated on the listing date so
    that declining the jump and moving the date settles it."""
    pinned = _pinned(catalog)
    cutoff = _review_cutoff(roster)
    reports: list[VersionReport] = []
    for entry in roster.entries:
        current = _resolve(entry, pinned)
        if current is None or not model_family(current.id)[1]:
            continue
        family, version = model_family(current.id)
        jumps = [
            m
            for m in pinned
            if m.created >= cutoff
            and model_family(m.id)[0] == family
            and model_family(m.id)[1][:1] > version[:1]
        ]
        if jumps:
            newest = _latest(jumps)
            reports.append(VersionReport(entry, in_catalog=True, current=current, newest=newest))
    return reports


def _listed(model: CatalogModel | None) -> str:
    if model is None or not model.created:
        return ""
    return time.strftime("%Y-%m-%d", time.gmtime(model.created))


def format_version_report(reports: list[VersionReport]) -> str:
    rows = []
    for r in reports:
        newest, context, price = "", "", ""
        if not r.in_catalog:
            status = "not in catalog"
        elif r.newest is None:
            status = "up to date"
        else:
            status = "newer"
            newest = r.newest.id
            context = _compact_count(r.newest.context_length)
            price = f"${r.newest.prompt_price:g}/${r.newest.completion_price:g}"
        rows.append(
            [
                r.entry.key,
                r.entry.id,
                _listed(r.current),
                status,
                newest,
                _listed(r.newest),
                context,
                price,
            ]
        )
    headers = [
        "KEY", "CURRENT ID", "LISTED", "STATUS", "NEWEST ID", "LISTED", "CONTEXT", "$IN/$OUT per M"
    ]
    return _render_table(headers, rows)


@dataclass(frozen=True)
class NewFamily:
    family: str
    listed: int  # unix seconds of the family's first catalog listing
    newest: CatalogModel


def new_families(roster: Roster, catalog: list[CatalogModel]) -> list[NewFamily]:
    """Families the roster has never weighed: from a vendor it already uses, a name
    none of its entries carry (`gemini-4-argon` beside `gemini-3.1-pro`), first
    listed after `catalog_reviewed`. check_versions cannot see these, since it
    only follows families the roster has. Image and audio models cannot review
    code, and a `:variant` id repeats a family rather than starting one."""
    pinned = _pinned(catalog)
    current = [m for entry in roster.entries if (m := _resolve(entry, pinned))]
    vendors = {m.id.partition("/")[0] for m in current}
    known = {model_family(m.id)[0] for m in current}
    by_family: dict[str, list[CatalogModel]] = {}
    for m in pinned:
        if m.text_only and ":" not in m.id and m.id.partition("/")[0] in vendors:
            by_family.setdefault(model_family(m.id)[0], []).append(m)

    cutoff = _review_cutoff(roster)
    found = []
    for family, models in by_family.items():
        listed = min(m.created for m in models)
        newest = _latest(models)
        if family in known or listed < cutoff or newest is None:
            continue
        found.append(NewFamily(family, listed, newest))
    return sorted(found, key=lambda f: f.listed, reverse=True)


def format_new_families(found: list[NewFamily]) -> str:
    rows = [
        [
            f.family,
            f.newest.id,
            time.strftime("%Y-%m-%d", time.gmtime(f.listed)),
            _compact_count(f.newest.context_length),
            f"${f.newest.prompt_price:g}/${f.newest.completion_price:g}",
        ]
        for f in found
    ]
    headers = ["NEW FAMILY", "NEWEST ID", "FIRST LISTED", "CONTEXT", "$IN/$OUT per M"]
    return _render_table(headers, rows)


def filter_catalog(models: list[CatalogModel], query: str) -> list[CatalogModel]:
    """Case-insensitive substring match over id and display name."""
    needle = query.lower()
    hits = [m for m in models if needle in m.id.lower() or needle in m.name.lower()]
    return sorted(hits, key=lambda m: m.sort_key)


def format_catalog(models: list[CatalogModel]) -> str:
    rows = []
    for model in models:
        notes = []
        if model.alias_target:
            notes.append(f"alias -> {model.alias_target}")
        if model.is_batch:
            notes.append("batch (queued, not interactive)")
        rows.append(
            [
                model.id,
                model.name,
                _compact_count(model.context_length),
                _compact_count(model.max_output) if model.max_output else "-",
                f"${model.prompt_price:g}/${model.completion_price:g}",
                ", ".join(notes),
            ]
        )
    headers = ["ID", "NAME", "CONTEXT", "MAX OUT", "$IN/$OUT per M", "NOTES"]
    return _render_table(headers, rows)


def _compact_count(value: int) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M".replace(".00M", "M")
    if value >= 1_000:
        return f"{value // 1_000}K"
    return str(value)


def fetch_openrouter_catalog(url: str = OPENROUTER_CATALOG_URL, timeout: int = 30) -> JsonDict:
    """Fetch the public catalog. No auth — deliberately usable key-less."""
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_for_check() -> JsonDict:
    return fetch_openrouter_catalog(timeout=VERSION_CHECK_TIMEOUT_SECONDS)


def catalog_cache_path(roster_bytes: bytes, state_dir: Path = STATE_DIR) -> Path:
    """Keyed by roster content: each repo's roster gets its own daily check, and
    editing the roster checks again at once."""
    digest = hashlib.sha256(roster_bytes).hexdigest()[:12]
    return state_dir / f"agent_reviewer_catalog_{digest}.json"


def load_cached_catalog(
    cache: Path, now: float, fetch: Callable[[], JsonDict]
) -> tuple[list[CatalogModel] | None, bool, str]:
    """The catalog, whether this call fetched it, and the failure when a fetch
    failed. A cache under a day old is used as-is; an older one is refetched, or
    kept when the fetch fails. None only when the fetch fails with nothing cached."""
    cached: JsonDict | None = None
    try:
        cached = json.loads(cache.read_text())
    except (OSError, json.JSONDecodeError):
        pass  # missing or corrupt: fetch as if never cached
    if cached is not None and now - cached.get("fetched", 0) < VERSION_CHECK_INTERVAL_SECONDS:
        return parse_openrouter_catalog(cached.get("payload", {})), False, ""
    try:
        payload = fetch()
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
        if cached is None:
            problem = (
                f"could not fetch the catalog ({exc}) and none is cached, so models "
                "newer than the roster go unreported until it is reachable"
            )
            return None, False, problem
        fetched_on = time.strftime("%Y-%m-%d", time.gmtime(cached.get("fetched", 0)))
        problem = f"could not fetch the catalog ({exc}); this uses the copy from {fetched_on}"
        return parse_openrouter_catalog(cached.get("payload", {})), False, problem
    cache.write_text(json.dumps({"fetched": now, "payload": payload}))
    return parse_openrouter_catalog(payload), True, ""


def catalog_check(roster: Roster, cache: Path, now: float, fetch: Callable[[], JsonDict]) -> str:
    """What the user should hear about the roster: on every run, the major jumps
    and new families listed after `catalog_reviewed`; on the day's fetching run,
    also newer minor ids. A failed fetch is reported too, so a broken check never
    reads as a quiet day. Empty when there is nothing to say."""
    catalog, fetched, problem = load_cached_catalog(cache, now, fetch)
    parts = [f"Catalog check problem: {problem}."] if problem else []
    if catalog is None:
        return "\n\n".join(parts)
    jumps = major_jumps(roster, catalog)
    found = new_families(roster, catalog)
    if jumps or found:
        sections = []
        if jumps:
            sections.append(f"Major version jumps:\n{format_version_report(jumps)}")
        if found:
            sections.append(f"New families:\n{format_new_families(found)}")
        parts.append(
            "Model catalog review pending: listed after the roster's catalog_reviewed = "
            f"{roster.catalog_reviewed} ({CONFIG_PATH.name}).\n\n"
            + "\n\n".join(sections)
            + "\n\nTell the user. They decide whether any should replace a roster entry, "
            "then catalog_reviewed moves to today, declining included. Do not edit the "
            "roster unasked."
        )
    if fetched:
        flagged = {r.entry.key for r in jumps}
        stale = [
            r
            for r in check_versions(roster, catalog)
            if (r.newest or not r.in_catalog) and r.entry.key not in flagged
        ]
        if stale:
            parts.append(
                "Newer same-family ids, or entries the catalog does not list (bump only "
                f"on the user's say-so):\n{format_version_report(stale)}"
            )
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Access-method adapters
# ---------------------------------------------------------------------------
#
# Each adapter owns its message format, API endpoint, and response parsing for
# one access method. The only shared surface is what main() needs to run a
# turn-and-save cycle. History-file layout is shared: one file per roster entry.


@dataclass(frozen=True)
class ModelReply:
    """One model turn as an adapter reads it off the API's response. Token
    counts are None where the API gave none; `completion_tokens` includes
    reasoning, which `reasoning_tokens` breaks out."""

    text: str
    stop_reason: str  # as the API spells it; "" when it gave none
    complete: bool  # stopped on its own end, not a budget, filter, or error
    signature: str = ""  # access-method specific; threaded into the next turn
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_tokens: int | None = None
    generation_id: str = ""  # the provider's id for the call (agy: its conversation id)
    cost: float | None = None  # USD, where the API reports it (OpenRouter's usage.cost)

    def usage(self) -> str:
        def count(n: int | None) -> str:
            return "?" if n is None else f"{n:,}"

        usage = f"{count(self.prompt_tokens)} prompt + {count(self.completion_tokens)} completion"
        if self.reasoning_tokens is not None:
            usage += f" ({count(self.reasoning_tokens)} reasoning)"
        return usage + (f"; cost ${self.cost:.4f}" if self.cost is not None else "")

    def describe(self) -> str:
        line = f"stop reason {self.stop_reason or '(none given)'}; tokens {self.usage()}"
        return line + (f"; generation {self.generation_id}" if self.generation_id else "")


def require_complete(reply: ModelReply) -> ModelReply:
    if not reply.text.strip():
        raise IncompleteReplyError(f"the model's reply is empty: {reply.describe()}")
    if not reply.complete:
        raise IncompleteReplyError(f"the model's reply was cut off: {reply.describe()}")
    return reply


def is_transient(exc: BaseException) -> bool:
    """429, 5xx, or a timeout, from urllib or from an SDK that exposes
    `status_code`. Duck-typed so the OpenRouter SDK need not be importable."""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in RETRYABLE_STATUS
    if isinstance(exc, (urllib.error.URLError, TimeoutError)):
        return True
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status in RETRYABLE_STATUS
    return "Timeout" in type(exc).__name__


class Adapter(ABC):
    """Strategy interface for one access method, bound to one roster entry."""

    def __init__(self, entry: ModelEntry, state_dir: Path = STATE_DIR) -> None:
        self.entry = entry
        self.state_dir = state_dir

    @abstractmethod
    def api_key(self) -> str | None:
        """Configured key, or None if unset. main() does the fail-fast check."""

    @abstractmethod
    def api_key_env_var(self) -> str:
        """Env var name holding this access method's key (for error messages)."""

    def missing_credential(self) -> str:
        return f"{self.api_key_env_var()} not set"

    @abstractmethod
    def add_message(
        self, history: list[JsonDict], role: str, text: str, signature: str = ""
    ) -> list[JsonDict]: ...

    @abstractmethod
    def build_request(self, system_prompt: str, history: list[JsonDict]) -> JsonDict: ...

    @abstractmethod
    def call_api(self, request_body: JsonDict) -> JsonDict: ...

    def call(self, request_body: JsonDict, sleep: Callable[[float], None] = time.sleep) -> JsonDict:
        """`call_api` with a bounded retry on transient failures."""
        for attempt, backoff in enumerate(RETRY_BACKOFF_SECONDS, start=1):
            try:
                return self.call_api(request_body)
            except Exception as exc:
                if not is_transient(exc):
                    raise
                print(
                    f"--> {type(exc).__name__} from {self.entry.key} "
                    f"(attempt {attempt}/{len(RETRY_BACKOFF_SECONDS) + 1}); "
                    f"retrying in {backoff:g}s",
                    file=sys.stderr,
                )
                sleep(backoff)
        return self.call_api(request_body)

    @abstractmethod
    def extract_response(self, data: JsonDict) -> ModelReply: ...

    # Shared history-file ops. The on-disk shape is the same everywhere
    # (entries list + session + per-entry timestamps); only the per-entry
    # `message` payload is access-method-flavored. Scoped by roster key so
    # switching models never replays another model's conversation.

    def history_file(self) -> Path:
        return self.state_dir / f"agent_reviewer_{self.entry.key}.json"

    def load_history_raw(self) -> JsonDict:
        hf = self.history_file()
        if hf.exists():
            try:
                return json.loads(hf.read_text())
            except json.JSONDecodeError:
                return {}
        return {}

    def load_history(
        self, session: str | None = None, ttl_minutes: int = DEFAULT_TTL_MINUTES
    ) -> list[JsonDict]:
        raw = self.load_history_raw()
        # Clear on any session mismatch, including the case where the caller
        # omits --session but the saved history was scoped to one. Without
        # this, a prior `--session abc` run's entries (a diff, a prompt) would
        # silently replay into the next un-scoped call and leak back out.
        if raw.get("session") != session:
            return []
        entries: list[JsonDict] = raw.get("entries", [])
        if ttl_minutes > 0:
            cutoff = time.time() - (ttl_minutes * 60)
            entries = [e for e in entries if e.get("timestamp", 0) >= cutoff]
        return [e["message"] for e in entries]

    def save_history(
        self,
        history_messages: list[JsonDict],
        session: str | None = None,
        timestamps: list[float] | None = None,
    ) -> None:
        now = time.time()
        entries = []
        for i, msg in enumerate(history_messages):
            ts = timestamps[i] if timestamps and i < len(timestamps) else now
            entries.append({"timestamp": ts, "message": msg})
        data: JsonDict = {"entries": entries}
        if session:
            data["session"] = session
        self.history_file().write_text(json.dumps(data))

    def reset_history(self) -> None:
        self.history_file().write_text(json.dumps({}))


class GeminiAdapter(Adapter):
    """Google Gemini generateContent API."""

    def api_key(self) -> str | None:
        return os.environ.get("GEMINI_API_KEY") or None

    def api_key_env_var(self) -> str:
        return "GEMINI_API_KEY"

    def add_message(
        self, history: list[JsonDict], role: str, text: str, signature: str = ""
    ) -> list[JsonDict]:
        part: JsonDict = {"text": text}
        if signature:
            part["thoughtSignature"] = signature
        history.append({"role": role, "parts": [part]})
        return history

    def build_request(self, system_prompt: str, history: list[JsonDict]) -> JsonDict:
        body: JsonDict = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": history,
        }
        if self.entry.max_output_tokens:
            body["generationConfig"] = {"maxOutputTokens": self.entry.max_output_tokens}
        return body

    def call_api(self, request_body: JsonDict) -> JsonDict:
        key = self.api_key()
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.entry.id}"
            f":generateContent?key={key}"
        )
        data = json.dumps(request_body).encode("utf-8")
        req = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read())

    def extract_response(self, data: JsonDict) -> ModelReply:
        if data.get("error"):
            msg = data["error"].get("message", "unknown error")
            print(f"API Error: {msg[:200]}", file=sys.stderr)
            sys.exit(1)
        candidate = (data.get("candidates") or [{}])[0]
        parts = candidate.get("content", {}).get("parts", [{}])
        text = "".join(p.get("text", "") for p in parts)
        signature = parts[0].get("thoughtSignature", "") if parts else ""
        # No candidate at all means the prompt itself was blocked.
        stop = candidate.get("finishReason") or (data.get("promptFeedback") or {}).get(
            "blockReason", ""
        )
        usage = data.get("usageMetadata") or {}
        answer, thoughts = usage.get("candidatesTokenCount"), usage.get("thoughtsTokenCount")
        return ModelReply(
            text=text,
            stop_reason=stop,
            complete=stop in ("", "STOP"),
            signature=signature,
            prompt_tokens=usage.get("promptTokenCount"),
            # Gemini counts thoughts apart from the answer; the reply counts them in.
            completion_tokens=None if answer is None else answer + (thoughts or 0),
            reasoning_tokens=thoughts,
        )


class OpenAIAdapter(Adapter):
    """OpenAI Responses API.

    Default mode is **stateless**: each call sets `store: false`, so no
    prompt/diff/file payload is persisted on OpenAI's side. This matches
    the Gemini path's privacy model and is the right default for `--pr`
    reviews, where the diff often contains private source.

    Opt-in stateful chaining: set `store = true` on the roster entry.
    With that, each session becomes a chain of `previous_response_id`
    references the server maintains, and only the last response id is
    persisted locally. Useful for `--session <id>` multi-turn work where
    the cost of re-sending the full transcript every turn is high enough
    to justify the server-side retention trade-off.

    Local-store entries are kept for `--history` display + TTL bookkeeping
    regardless of mode."""

    def __init__(self, entry: ModelEntry, state_dir: Path = STATE_DIR) -> None:
        super().__init__(entry, state_dir)
        # Populated by load_history(); read by build_request().
        self._last_response_id: str | None = None

    def api_key(self) -> str | None:
        return os.environ.get("OPENAI_API_KEY") or None

    def api_key_env_var(self) -> str:
        return "OPENAI_API_KEY"

    def load_history(
        self, session: str | None = None, ttl_minutes: int = DEFAULT_TTL_MINUTES
    ) -> list[JsonDict]:
        # Side effect: capture the most recent assistant message's response_id
        # so build_request() can pass it as previous_response_id. main() uses
        # the Gemini-flavored role name "model" for assistant turns, so accept
        # either spelling here rather than forcing a callsite normalization.
        history = super().load_history(session=session, ttl_minutes=ttl_minutes)
        self._last_response_id = None
        for msg in reversed(history):
            if msg.get("role") in ("assistant", "model") and msg.get("response_id"):
                self._last_response_id = msg["response_id"]
                break
        return history

    def add_message(
        self, history: list[JsonDict], role: str, text: str, signature: str = ""
    ) -> list[JsonDict]:
        # OpenAI's message shape is {role, content[]}, but we only persist the
        # bits we need: role, visible text, and (for assistant messages) the
        # response id we'll thread into the next turn's previous_response_id.
        msg: JsonDict = {"role": role, "text": text}
        if signature:
            msg["response_id"] = signature
        history.append(msg)
        return history

    def build_request(self, system_prompt: str, history: list[JsonDict]) -> JsonDict:
        # Two modes:
        #
        # 1. Stateless (default, store = false): replay the full local history
        #    as `input[]` each turn — same shape Gemini uses. OpenAI does not
        #    retain anything. --session multi-turn context is preserved
        #    client-side in the entry's history file.
        #
        # 2. Stateful (opt-in, store = true): send only the latest user
        #    message + `previous_response_id`; the server walks the chain it
        #    retained. Cheaper per-turn (no transcript re-send) at the cost
        #    of server-side retention of all prior payloads.
        store = self.entry.store
        body: JsonDict = {
            "instructions": system_prompt,
            "store": store,
        }
        if self.entry.max_output_tokens:
            body["max_output_tokens"] = self.entry.max_output_tokens
        if store:
            latest_user = ""
            for msg in reversed(history):
                if msg.get("role") == "user":
                    latest_user = msg.get("text", "")
                    break
            body["input"] = latest_user
            if self._last_response_id:
                body["previous_response_id"] = self._last_response_id
        else:
            # Map our local role names ("model" is the Gemini-flavored
            # assistant tag also used by main()) to OpenAI's vocabulary.
            def to_openai_role(role: str) -> str:
                return "assistant" if role == "model" else role

            body["input"] = [
                {"role": to_openai_role(msg["role"]), "content": msg.get("text", "")}
                for msg in history
                if msg.get("role") in ("user", "assistant", "model")
            ]
        return body

    def call_api(self, request_body: JsonDict) -> JsonDict:
        key = self.api_key()
        url = "https://api.openai.com/v1/responses"
        body = dict(request_body)
        body["model"] = self.entry.id
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            },
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read())

    def extract_response(self, data: JsonDict) -> ModelReply:
        # OpenAI returns `"error": null` on success; only treat truthy as a failure.
        if data.get("error"):
            msg = data["error"].get("message", "unknown error")
            print(f"API Error: {msg[:200]}", file=sys.stderr)
            sys.exit(1)
        # `output_text` is the convenience flattener; fall back to walking
        # output[].content[].text for older payload shapes.
        text = data.get("output_text", "")
        if not text:
            for item in data.get("output", []) or []:
                for content in item.get("content", []) or []:
                    if isinstance(content, dict) and "text" in content:
                        text += content["text"]
        status = data.get("status", "")
        if status == "incomplete":
            status = (data.get("incomplete_details") or {}).get("reason") or status
        usage = data.get("usage") or {}
        return ModelReply(
            text=text,
            stop_reason=status,
            complete=status in ("", "completed"),
            signature=data.get("id", ""),
            prompt_tokens=usage.get("input_tokens"),
            completion_tokens=usage.get("output_tokens"),
            reasoning_tokens=(usage.get("output_tokens_details") or {}).get("reasoning_tokens"),
        )


class OpenRouterAdapter(Adapter):
    """OpenRouter, via the `openrouter` SDK.

    Stateless: OpenRouter has no server-side conversation chaining, so the
    full local transcript is replayed as `messages` every turn — the same
    shape the OpenAI adapter uses in its default mode. No signature is
    threaded back, so multi-turn history is purely client-side."""

    def api_key(self) -> str | None:
        return os.environ.get("OPENROUTER_API_KEY") or None

    def api_key_env_var(self) -> str:
        return "OPENROUTER_API_KEY"

    def add_message(
        self, history: list[JsonDict], role: str, text: str, signature: str = ""
    ) -> list[JsonDict]:
        history.append({"role": role, "text": text})
        return history

    def build_request(self, system_prompt: str, history: list[JsonDict]) -> JsonDict:
        def to_chat_role(role: str) -> str:
            return "assistant" if role == "model" else role

        messages = [{"role": "system", "content": system_prompt}]
        messages += [
            {"role": to_chat_role(msg["role"]), "content": msg.get("text", "")}
            for msg in history
            if msg.get("role") in ("user", "assistant", "model")
        ]
        body: JsonDict = {"messages": messages}
        if self.entry.max_output_tokens:
            # max_tokens, not max_completion_tokens: every roster model on
            # OpenRouter takes the former, and several reject the latter.
            body["max_tokens"] = self.entry.max_output_tokens
        return body

    def call_api(self, request_body: JsonDict) -> JsonDict:
        # Deferred import: the SDK is declared in this script's PEP 723 header,
        # but the two direct adapters must keep working under a bare `python3`
        # with nothing installed.
        try:
            from openrouter import OpenRouter  # pyright: ignore[reportMissingImports]
        except ImportError:
            print(
                "Error: the openrouter access method needs the SDK. Run this "
                "script with `uv run` (which installs it from the PEP 723 "
                "header), or `pip install openrouter`.",
                file=sys.stderr,
            )
            sys.exit(1)

        # timeout_ms matches the 300s the urllib adapters pass to urlopen.
        with OpenRouter(api_key=self.api_key(), timeout_ms=300_000) as client:
            response = client.chat.send(model=self.entry.id, **request_body)
        return response.model_dump(mode="json")

    def extract_response(self, data: JsonDict) -> ModelReply:
        choice = (data.get("choices") or [{}])[0]
        stop = choice.get("finish_reason") or ""
        usage = data.get("usage") or {}
        return ModelReply(
            text=(choice.get("message") or {}).get("content") or "",
            stop_reason=stop,
            complete=stop in ("", "stop"),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            reasoning_tokens=(usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            generation_id=data.get("id", ""),
            cost=usage.get("cost"),
        )


# agy 1.5.27 keeps the first ~191K characters of a message and drops the rest
# with no error (measured 2026-12-08), but keeps earlier turns whole. A longer
# prompt goes as numbered parts, one turn each, with the instructions last.
AGY_MAX_MESSAGE_CHARS: int = 190_000
AGY_PART_CHARS: int = 185_000  # leaves room for each part's wrapper
AGY_TIMEOUT_SECONDS: int = 900  # per turn

AGY_TEXT_ONLY_PREAMBLE = (
    "You are acting as a one-shot text reviewer, not a coding agent. Do not call "
    "tools, read or write files, run commands, or browse. Answer from the text "
    "you are given alone, and reply with only what the instructions ask for."
)


def render_agy_prompt(system_prompt: str, history: list[JsonDict]) -> list[str]:
    """The stdin messages for one agy run. agy takes no system prompt and no
    saved turns, so the instructions and prior turns ride in the text; a body
    over AGY_MAX_MESSAGE_CHARS is split into parts the model ACKs one by one."""
    turns = []
    for msg in history[:-1]:
        role = "you" if msg["role"] == "model" else "user"
        turns.append(f'<earlier_turn role="{role}">\n{msg["text"]}\n</earlier_turn>')
    if history:
        turns.append(history[-1]["text"])
    body = "\n\n".join(turns)
    instructions = f"{AGY_TEXT_ONLY_PREAMBLE}\n\n<instructions>\n{system_prompt}\n</instructions>"

    single = f"{instructions}\n\n{body}"
    if len(single) <= AGY_MAX_MESSAGE_CHARS:
        return [single]

    pieces = split_on_lines(body, AGY_PART_CHARS)
    n = len(pieces)
    messages = [
        f"Part {i} of {n} of one message, split to fit. Do not answer yet; reply "
        f"with only ACK {i}.\n<part n=\"{i}\">\n{piece}\n</part>"
        for i, piece in enumerate(pieces, start=1)
    ]
    messages.append(
        f"All {n} parts are sent. Joined in order, they are one message. Answer it now.\n\n"
        + instructions
    )
    return messages


def split_on_lines(text: str, limit: int) -> list[str]:
    """Pieces of at most `limit` characters, cut after a newline where one falls
    in the second half of the piece."""
    pieces = []
    while len(text) > limit:
        cut = text.rfind("\n", limit // 2, limit) + 1 or limit
        pieces.append(text[:cut])
        text = text[cut:]
    return pieces + [text] if text else pieces


class AgyAdapter(Adapter):
    """Antigravity's `agy` CLI in print mode, fed stream-json messages on stdin
    (an argv prompt would hit the OS limit on a large diff). Runs in an empty
    temp dir under --sandbox so the agent has nothing to read or change."""

    def api_key(self) -> str | None:
        return shutil.which("agy")

    def api_key_env_var(self) -> str:
        return "agy CLI"

    def missing_credential(self) -> str:
        return "agy CLI not found on PATH (install Antigravity's CLI and sign in)"

    def add_message(
        self, history: list[JsonDict], role: str, text: str, signature: str = ""
    ) -> list[JsonDict]:
        history.append({"role": role, "text": text})
        return history

    def build_request(self, system_prompt: str, history: list[JsonDict]) -> JsonDict:
        return {"messages": render_agy_prompt(system_prompt, history)}

    def command(self) -> list[str]:
        args = [
            "agy",
            "--input-format", "stream-json",
            "--output-format", "stream-json",
            "--model", self.entry.id,
            "--sandbox",
            "--disable-slash-commands",
            "--print-timeout", f"{AGY_TIMEOUT_SECONDS}s",
        ]
        if self.entry.effort:
            args += ["--effort", self.entry.effort]
        # agy's -p takes the next argv word as the prompt; `-p=` leaves it to stdin.
        return args + ["-p="]

    def call_api(self, request_body: JsonDict) -> JsonDict:
        messages: list[str] = request_body["messages"]
        if len(messages) > 1:
            print(
                f"--> agy: prompt sent in {len(messages) - 1} parts; each turn re-reads "
                "the ones before it, so quota use grows with the part count",
                file=sys.stderr,
            )
        lines = "".join(
            json.dumps({"event": "user", "message": {"role": "user", "content": m}}) + "\n"
            for m in messages
        )
        budget = AGY_TIMEOUT_SECONDS * len(messages)
        with tempfile.TemporaryDirectory(prefix="agent_reviewer_agy_") as cwd:
            try:
                result = subprocess.run(
                    self.command(),
                    input=lines,
                    capture_output=True,
                    text=True,
                    cwd=cwd,
                    timeout=budget + 60,
                )
            except subprocess.TimeoutExpired:
                # Not retried: a review this slow will be as slow again.
                raise RuntimeError(f"agy did not finish within {budget}s") from None
        return combine_agy_results(
            parse_agy_stream(result.stdout, result.returncode, result.stderr), len(messages)
        )

    def extract_response(self, data: JsonDict) -> ModelReply:
        status = str(data.get("status", ""))
        stop = str(data.get("finished_reason") or status)
        if data.get("error"):
            stop = f"{stop}: {data['error']}"
        usage = data.get("usage") or {}
        return ModelReply(
            text=str(data.get("response") or ""),
            stop_reason=stop,
            complete=status == "SUCCESS",
            prompt_tokens=usage.get("input_tokens"),
            # agy's output_tokens already counts the thinking it breaks out.
            completion_tokens=usage.get("output_tokens"),
            reasoning_tokens=usage.get("thinking_tokens"),
            generation_id=str(data.get("conversation_id") or ""),
        )


def parse_agy_stream(stdout: str, returncode: int, stderr: str) -> list[JsonDict]:
    """Every `result` payload in agy's stream-json output, one per turn, in order."""
    results = []
    for raw in stdout.splitlines():
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("event") == "result":
            result = event.get("result")
            if isinstance(result, dict):
                results.append(result)
    if not results:
        tail = stderr.strip()[-500:] or "(no stderr)"
        raise RuntimeError(f"agy exited {returncode} without a result event: {tail}")
    return results


def combine_agy_results(results: list[JsonDict], turns_sent: int) -> JsonDict:
    """The answering turn's result, with token usage summed over every turn so
    the reported cost is the quota spent. A failed or missing part turn is
    returned in its place, so the run is refused rather than half-read."""
    for i, result in enumerate(results[:-1], start=1):
        if result.get("status") != "SUCCESS":
            return {**result, "error": f"part {i}: {result.get('error') or result.get('status')}"}
    if len(results) < turns_sent:
        return {
            **results[-1],
            "status": "ERROR",
            "error": f"agy answered {len(results)} of {turns_sent} turns",
        }
    usage: JsonDict = {}
    for key in ("input_tokens", "output_tokens", "thinking_tokens"):
        counts = [r.get("usage", {}).get(key) for r in results]
        if all(isinstance(c, int) for c in counts):
            usage[key] = sum(counts)
    return {**results[-1], "usage": usage}

ADAPTERS: dict[AccessMethod, type[Adapter]] = {
    "openrouter": OpenRouterAdapter,
    "gemini_api": GeminiAdapter,
    "openai_api": OpenAIAdapter,
    "agy_cli": AgyAdapter,
}


def make_adapter(entry: ModelEntry, state_dir: Path = STATE_DIR) -> Adapter:
    try:
        return ADAPTERS[entry.access_method](entry, state_dir)
    except KeyError:
        # parse_config validates the enum, so reaching here means a new
        # access_method was added to ACCESS_METHODS without an adapter.
        raise ConfigError(
            f"no adapter registered for access_method {entry.access_method!r}"
        ) from None


# ---------------------------------------------------------------------------
# PR Review Mode
# ---------------------------------------------------------------------------


def _run_or_exit(args: list[str], what: str) -> str:
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error {what}: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    return result.stdout


def get_pr_diff(pr_number: str) -> str:
    """Fetch PR diff using gh CLI. GitHub refuses a diff over 20,000 lines
    (HTTP 406, too_large); that one is built locally from the same head SHA,
    so inline comments still anchor."""
    result = subprocess.run(["gh", "pr", "diff", pr_number], capture_output=True, text=True)
    if result.returncode == 0:
        return result.stdout
    if "too_large" not in result.stderr and "HTTP 406" not in result.stderr:
        print(f"Error fetching PR diff: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    refs = json.loads(
        _run_or_exit(
            ["gh", "pr", "view", pr_number, "--json", "baseRefName,headRefOid"],
            "fetching PR refs",
        )
    )
    base, head = refs["baseRefName"], refs["headRefOid"]
    _run_or_exit(
        ["git", "fetch", "--quiet", "--no-tags", "origin", f"pull/{pr_number}/head",
         f"+refs/heads/{base}:refs/remotes/origin/{base}"],
        "fetching PR refs from origin",
    )
    # Three-dot: from the merge base, as GitHub diffs a PR. Prefix flags pin
    # the a/ b/ headers plan_pr_input parses, whatever the local diff config.
    diff = _run_or_exit(
        ["git", "diff", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/",
         f"origin/{base}...{head}"],
        "building PR diff locally",
    )
    print(
        f"--> GitHub refused the PR diff as too large; built it locally (origin/{base}...{head[:12]})",
        file=sys.stderr,
    )
    return diff


def _path_matches_any(path: str, patterns: list[str]) -> bool:
    """True if `path` matches any of `patterns`. A pattern equal to the path
    matches literally first, so route files like `[...slug]/route.ts` need no
    escaping; a `**/` prefix matches the rest at any depth; trailing-slash
    patterns are directory prefixes; the rest are fnmatch globs."""
    for pat in patterns:
        if pat.startswith("**/"):
            tails = [path] + [path[i + 1 :] for i, c in enumerate(path) if c == "/"]
            if any(_path_matches_any(tail, [pat[3:]]) for tail in tails):
                return True
        elif pat == path:
            return True
        elif pat.endswith("/"):
            if path.startswith(pat):
                return True
        elif fnmatch.fnmatch(path, pat):
            return True
    return False


@dataclass(frozen=True)
class DiffFile:
    """One file's block of a unified diff, with its annotated size."""

    path_a: str
    path: str
    block: str
    tokens: int

    def matches(self, patterns: list[str]) -> bool:
        return _path_matches_any(self.path_a, patterns) or _path_matches_any(self.path, patterns)


@dataclass(frozen=True)
class InputPlan:
    """What a --pr run sends. `excluded` maps a category to the paths it left
    out, in the order the report lists them."""

    diff: str
    excluded: dict[str, list[str]]
    tokens_before: int
    tokens_sent: int


def _estimate_tokens(diff: str) -> int:
    return int(len(annotate_diff_with_line_numbers(diff)) / CHARS_PER_TOKEN)


def _has_generated_marker(block: str) -> bool:
    """A GENERATED_MARKER in the first five new-file lines, seen only when the first hunk starts there."""
    lines = block.splitlines()
    first_hunk = next((i for i, line in enumerate(lines) if line.startswith("@@")), None)
    if first_hunk is None or not re.match(r"@@ -\S+ \+1(,\d+)? @@", lines[first_hunk]):
        return False
    head = [line for line in lines[first_hunk + 1 :] if not line.startswith("-")][:5]
    return any(GENERATED_MARKER.search(line) for line in head)


def _never_send_category(file: DiffFile) -> str | None:
    for category, patterns in NEVER_SEND.items():
        if category == "docs" and file.matches(CODE_INPUT_MARKDOWN):
            continue
        if file.matches(patterns):
            return category
    if _has_generated_marker(file.block):
        return "generated"
    return None


def _stem(path: str) -> str:
    return Path(path).name.split(".", 1)[0]


def plan_pr_input(
    diff: str,
    ignore_paths: list[str] | None = None,
    only_paths: list[str] | None = None,
    keep_paths: list[str] | None = None,
    trim_above: int = DEFAULT_TRIM_ABOVE_TOKENS,
) -> InputPlan:
    """Choose which file blocks of a PR diff the reviewer sees. NEVER_SEND
    categories and the caller's path filters always drop; TRIM_WHEN_LARGE ones
    drop only while the rest is over `trim_above` tokens (0 never trims).
    `keep_paths` exempts a file from all of it. Pure."""
    keep_paths = keep_paths or []
    # The first split element is anything before the first block (usually empty).
    preamble, *blocks = re.split(r"^(?=diff --git )", diff, flags=re.MULTILINE)
    kept: list[DiffFile | str] = [preamble]
    excluded: dict[str, list[str]] = {}
    trimmable: dict[str, list[DiffFile]] = {category: [] for category in TRIM_WHEN_LARGE}
    for block in blocks:
        match = re.match(r"diff --git a/(\S+) b/(\S+)", block)
        if not match:
            kept.append(block)  # malformed — keep so we don't silently drop content
            continue
        file = DiffFile(match.group(1), match.group(2), block, _estimate_tokens(block))
        if not file.matches(keep_paths):
            category = (
                _never_send_category(file)
                or ("--ignore-path" if file.matches(ignore_paths or []) else None)
                or ("--only-path" if only_paths and not file.matches(only_paths) else None)
            )
            if category:
                excluded.setdefault(category, []).append(file.path)
                continue
            trim = next((c for c, pats in TRIM_WHEN_LARGE.items() if file.matches(pats)), None)
            if trim:
                trimmable[trim].append(file)
        kept.append(file)

    tokens = sum(f.tokens if isinstance(f, DiffFile) else _estimate_tokens(f) for f in kept)
    dropped: set[str] = set()
    if trim_above and tokens > trim_above:
        trimmable_paths = {f.path for files in trimmable.values() for f in files}
        source_stems = {
            stem
            for f in kept
            if isinstance(f, DiffFile) and f.path not in trimmable_paths
            for stem in [_stem(f.path)]
            if len(stem) >= 4 and stem not in GENERIC_STEMS
        }

        def related(test: DiffFile) -> bool:
            return _stem(test.path) in source_stems or any(s in test.block for s in source_stems)

        tests = sorted(trimmable["tests"], key=lambda f: (related(f), -f.tokens))
        # Migrations are the riskier code and usually small: they go only when
        # dropping them gets the diff under the threshold.
        migrations = sorted(trimmable["migrations"], key=lambda f: -f.tokens)
        after_tests = tokens - sum(f.tokens for f in tests)
        if after_tests > trim_above and after_tests - sum(f.tokens for f in migrations) > trim_above:
            migrations = []
        for category, files in (("tests", tests), ("migrations", migrations)):
            for file in files:
                if tokens <= trim_above:
                    break
                tokens -= file.tokens
                dropped.add(file.path)
                excluded.setdefault(category, []).append(file.path)

    sent = "".join(
        f.block if isinstance(f, DiffFile) else f
        for f in kept
        if not (isinstance(f, DiffFile) and f.path in dropped)
    )
    return InputPlan(sent, excluded, _estimate_tokens(diff), _estimate_tokens(sent))


def get_repo_slug() -> str:
    """`owner_repo` for the checkout `gh` resolves, or "" when it cannot."""
    result = subprocess.run(
        ["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip().replace("/", "_")


def get_pr_info(pr_number: str) -> JsonDict:
    """Fetch PR title and body using gh CLI."""
    result = subprocess.run(
        ["gh", "pr", "view", pr_number, "--json", "title,body,headRefOid"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"Error fetching PR info: {result.stderr}", file=sys.stderr)
        sys.exit(1)
    return json.loads(result.stdout)


def _parse_diff_anchorable_lines(diff: str) -> dict[str, set[int]]:
    """Return {path: set of new-file line numbers eligible for RIGHT-side
    inline review comments} for a unified diff.

    GitHub's PR review API rejects (422) any inline comment whose line
    isn't inside a hunk on the side it targets. LLM reviewers regularly
    hallucinate line numbers — off-the-end of files, on pure-deletion
    lines, in unchanged regions. We pre-validate against this map and
    bucket invalid anchors into the review body instead of losing them
    to a 422.

    RIGHT-side eligibility: lines that exist in the new file inside a
    hunk — i.e. additions ('+') and context (' '). Pure deletions ('-')
    are LEFT-side only.
    """
    result: dict[str, set[int]] = {}
    current_path: str | None = None
    current_new_line = 0
    in_hunk = False
    for raw in diff.splitlines():
        m = re.match(r"^diff --git a/\S+ b/(\S+)", raw)
        if m:
            path = m.group(1)
            result.setdefault(path, set())
            current_path = path
            in_hunk = False
            continue
        if current_path is None:
            continue
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
        if m:
            current_new_line = int(m.group(1))
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            result[current_path].add(current_new_line)
            current_new_line += 1
        elif raw.startswith(" "):
            result[current_path].add(current_new_line)
            current_new_line += 1
        # '-' lines: no new-file advance. Other lines ('\\ No newline...'): skip.
    return result


def annotate_diff_with_line_numbers(diff: str) -> str:
    """Prefix every in-hunk new-file line with `L<lineno> ` so the reviewing
    model can read line numbers directly off each line instead of counting
    hunk offsets (which it gets wrong).

    Additions (`+`) and context (` `) get the prefix using their new-file
    line number. Deletions (`-`) and other lines (headers, hunk markers,
    `\\ No newline...`) pass through unchanged.
    """
    out: list[str] = []
    current_new_line = 0
    in_hunk = False
    for raw in diff.splitlines():
        if re.match(r"^diff --git a/\S+ b/(\S+)", raw):
            in_hunk = False
            out.append(raw)
            continue
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
        if m:
            current_new_line = int(m.group(1))
            in_hunk = True
            out.append(raw)
            continue
        if not in_hunk:
            out.append(raw)
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            out.append(f"L{current_new_line} {raw}")
            current_new_line += 1
        elif raw.startswith(" "):
            out.append(f"L{current_new_line} {raw}")
            current_new_line += 1
        else:
            out.append(raw)
    return "\n".join(out)


def _build_line_content_index(diff: str) -> dict[str, dict[str, list[int]]]:
    """Map `{path: {line_content: [new_file_line_numbers]}}` for RIGHT-side
    lines (additions + context). Used by `post_pr_review` to snap a comment's
    `line` to the actual file line by matching the model-provided
    `code_excerpt` against this index.

    `line_content` is the verbatim text after the diff marker — for `+ foo`
    we index `"foo"`; for ` foo` (context) we also index `"foo"`. Deletions
    are not indexed (LEFT-side only)."""
    result: dict[str, dict[str, list[int]]] = {}
    current_path: str | None = None
    current_new_line = 0
    in_hunk = False
    for raw in diff.splitlines():
        m = re.match(r"^diff --git a/\S+ b/(\S+)", raw)
        if m:
            path = m.group(1)
            result.setdefault(path, {})
            current_path = path
            in_hunk = False
            continue
        if current_path is None:
            continue
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
        if m:
            current_new_line = int(m.group(1))
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            content = raw[1:]
            result[current_path].setdefault(content, []).append(current_new_line)
            current_new_line += 1
        elif raw.startswith(" "):
            content = raw[1:]
            result[current_path].setdefault(content, []).append(current_new_line)
            current_new_line += 1
    return result


def existing_comment_anchors(pr_number: str, attribution: str) -> set[tuple[str, int]]:
    """(path, line) of every inline comment this attribution tag already left
    on the PR. Empty on any `gh` failure: posting a duplicate beats losing a
    review to a lookup error."""
    result = subprocess.run(
        [
            "gh", "api", "--paginate",
            f"repos/{{owner}}/{{repo}}/pulls/{pr_number}/comments",
            "--jq", ".[] | [.path, (.line // .original_line // 0), .body] | @json",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"Warning: could not list existing comments: {result.stderr[:200]}", file=sys.stderr)
        return set()
    anchors: set[tuple[str, int]] = set()
    for row in result.stdout.splitlines():
        try:
            path, line, body = json.loads(row)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(body, str) and body.startswith(f"**[{attribution}]**") and line:
            anchors.add((path, int(line)))
    return anchors


def drop_already_posted(comments: list[JsonDict], posted: set[tuple[str, int]]) -> list[JsonDict]:
    """Comments whose (path, line) this tag has not already commented on."""
    return [c for c in comments if (c.get("path", ""), c.get("line")) not in posted]


def post_pr_review(
    pr_number: str,
    summary: str,
    comments: list[JsonDict],
    attribution: str,
    reviewer_key: str,
    diff: str = "",
) -> None:
    """Post a review with inline comments on the PR using gh API. The
    `attribution` tag (the roster entry's `tag`, e.g. "GEMINI") prefixes every
    comment + the review body so reviewers can tell at a glance which model
    authored each. The heading also names `reviewer_key`, the roster key, which
    hooks/require-review-before-merge.sh matches; tags are shared across keys.

    Comments whose (path, line) pair isn't a valid RIGHT-side anchor in the
    PR diff get bucketed into the review body's "Additional comments"
    section instead of being submitted as inline (which would 422). The
    `diff` argument is the unified diff used to compute anchor eligibility;
    pass the full filtered diff so anchor validation matches what
    GitHub sees, not what the model saw."""
    pr_info = get_pr_info(pr_number)
    commit_id = pr_info.get("headRefOid", "")

    if not diff and comments:
        # Caller forgot to thread the diff through. Every comment will be
        # bucketed to the body, which is correct-but-degraded — warn so the
        # regression is visible instead of silently losing all inline anchors.
        print(
            f"Warning: post_pr_review called without diff but with {len(comments)} "
            "comment(s); all will be posted in body, none inline",
            file=sys.stderr,
        )
    anchorable = _parse_diff_anchorable_lines(diff) if diff else {}
    content_index = _build_line_content_index(diff) if diff else {}

    if comments:
        before = len(comments)
        comments = drop_already_posted(comments, existing_comment_anchors(pr_number, attribution))
        if len(comments) < before:
            print(
                f"--> Skipped {before - len(comments)} comment(s) already posted by "
                f"[{attribution}] at the same file and line",
                file=sys.stderr,
            )

    valid_inline: list[JsonDict] = []
    invalid_fallback: list[JsonDict] = []
    for c in comments:
        line = c.get("line")
        path = c.get("path", "")
        # Snap to excerpt: if the model returned a code_excerpt that appears
        # exactly once in the file's anchorable lines, trust the excerpt over
        # the (often-miscounted) line number. Models reliably copy text more
        # accurately than they count hunk offsets.
        excerpt = c.get("code_excerpt")
        if excerpt and path in content_index:
            matches = content_index[path].get(excerpt, [])
            if len(matches) == 1:
                snapped = matches[0]
                if snapped != line:
                    print(
                        f"  snapped {path}: line {line} -> {snapped} via code_excerpt",
                        file=sys.stderr,
                    )
                    c["line"] = snapped
                    line = snapped
        if line and path in anchorable and line in anchorable[path]:
            valid_inline.append(c)
        else:
            invalid_fallback.append(c)

    heading = f"## [{attribution}] Code Review — {reviewer_key}"
    body_parts = [heading, "", summary]
    if invalid_fallback:
        body_parts += [
            "",
            "### Additional comments",
            "",
            "_These anchors fell outside the diff (off-the-end line numbers, "
            "unchanged regions, or LEFT-side-only lines) so GitHub would have "
            "rejected them as inline. Posted here instead so nothing is lost._",
            "",
        ]
        for c in invalid_fallback:
            line_str = f" (line {c['line']})" if c.get("line") else ""
            body_parts.append(f"**{c['path']}**{line_str}")
            if c.get("code_excerpt"):
                body_parts.append(f"> `{c['code_excerpt']}`")
            body_parts.append(c["body"])
            body_parts.append("")
    body = "\n".join(body_parts)

    review_comments = [
        {
            "path": c["path"],
            "body": f"**[{attribution}]** {c['body']}",
            "line": c["line"],
            "side": "RIGHT",
        }
        for c in valid_inline
    ]

    payload = {
        "commit_id": commit_id,
        "body": body,
        "event": "COMMENT",
        "comments": review_comments,
    }

    result = subprocess.run(
        [
            "gh",
            "api",
            f"repos/{{owner}}/{{repo}}/pulls/{pr_number}/reviews",
            "--method",
            "POST",
            "--input",
            "-",
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        # Defensive fallback for unexpected failures (network, auth, malformed
        # JSON, etc.). Inline-anchor 422s are already handled above by
        # bucketing invalids — this path shouldn't normally fire.
        print("Warning: review POST failed, retrying as body-only", file=sys.stderr)
        print(f"  gh error: {result.stderr[:200]}", file=sys.stderr)
        fallback_body = f"{heading}\n\n{summary}\n\n"
        for c in comments:
            fallback_body += f"**{c['path']}**"
            if c.get("line"):
                fallback_body += f" (line {c['line']})"
            fallback_body += f"\n{c['body']}\n\n"

        retry = subprocess.run(
            [
                "gh",
                "api",
                f"repos/{{owner}}/{{repo}}/pulls/{pr_number}/reviews",
                "--method",
                "POST",
                "--input",
                "-",
            ],
            input=json.dumps({
                "commit_id": commit_id,
                "body": fallback_body,
                "event": "COMMENT",
                "comments": [],
            }),
            capture_output=True,
            text=True,
        )
        if retry.returncode != 0:
            # Both POSTs failed — surface the second error and exit non-zero so
            # the caller doesn't see misleading green output.
            print("Error: body-only retry also failed", file=sys.stderr)
            print(f"  gh error: {retry.stderr[:500]}", file=sys.stderr)
            sys.exit(1)
        print("Posted review as summary comment (no inline comments)", file=sys.stderr)
    else:
        print(
            f"Posted review: {len(valid_inline)} inline, "
            f"{len(invalid_fallback)} bucketed to summary",
            file=sys.stderr,
        )


def diff_char_budget(entry: ModelEntry, overhead_chars: int) -> int:
    """Characters of annotated diff that fit beside `overhead_chars` of prompt
    (system prompt, PR description, attached files) with the entry's output budget held back."""
    room = entry.context_window - (entry.max_output_tokens or REPLY_RESERVE_TOKENS)
    return max(0, int(room * CHARS_PER_TOKEN) - overhead_chars)


def entries_that_fit(roster: Roster, needed_chars: int, overhead_chars: int) -> list[ModelEntry]:
    """Roster entries, in roster order, whose window takes `needed_chars` of diff."""
    return [
        e
        for e in roster.entries
        if diff_char_budget(e, overhead_chars) >= needed_chars
    ]


def churn_by_file(diff: str) -> list[tuple[str, int]]:
    """Added plus removed lines per file, most churned first. File headers do not count."""
    counts: dict[str, int] = {}
    current: str | None = None
    for line in diff.splitlines():
        match = re.match(r"diff --git a/(\S+) b/(\S+)", line)
        if match:
            path = match.group(2)
            counts.setdefault(path, 0)
            current = path
            continue
        if current is None or line.startswith(("+++", "---")):
            continue
        if line.startswith(("+", "-")):
            counts[current] += 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def parse_focus_areas(review: JsonDict) -> list[FocusArea]:
    """The reviewer's `focus_areas`, malformed entries dropped, capped at MAX_FOCUS_AREAS."""
    raw = review.get("focus_areas")
    if not isinstance(raw, list):
        return []
    areas: list[FocusArea] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        title, invariant, why, paths = (item.get(k) for k in ("title", "invariant", "why", "paths"))
        if not (isinstance(title, str) and title and isinstance(invariant, str) and invariant):
            continue
        if not isinstance(paths, list):
            continue
        areas.append(
            FocusArea(
                title=title,
                invariant=invariant,
                paths=[p for p in paths if isinstance(p, str) and p],
                why=why if isinstance(why, str) else "",
            )
        )
        if len(areas) == MAX_FOCUS_AREAS:
            break
    return areas


def format_focus_section(areas: list[FocusArea]) -> str:
    """Markdown for the review body: what a focused pass should check, and where."""
    if not areas:
        return ""
    lines = ["", "### Suggested focused passes", ""]
    for area in areas:
        paths = ", ".join(f"`{p}`" for p in area.paths) or "_no paths named_"
        why = area.why.rstrip(".") + ". " if area.why else ""
        lines.append(f"- **{area.title}** — {area.invariant.rstrip('.')}. {why}Files: {paths}")
    return "\n".join(lines)


def focus_file_path(pr_number: str, repo_slug: str, state_dir: Path = STATE_DIR) -> Path:
    """Beside the history files, scoped by repo so PR #68 in two repos cannot collide."""
    scope = f"{repo_slug}_" if repo_slug else ""
    return state_dir / f"agent_reviewer_{scope}pr{pr_number}_focus.json"


def prune_focus_paths(areas: list[FocusArea], known_paths: set[str]) -> list[FocusArea]:
    """Drop nominated paths that neither exist in the checkout nor appear in the
    diff. Reviewers invent plausible directories (`infra/`); a slice built on
    one would ignore-path its way to an empty diff."""
    pruned: list[FocusArea] = []
    for area in areas:
        paths = [p for p in area.paths if p in known_paths or Path(p).exists()]
        pruned.append(FocusArea(area.title, area.invariant, paths, area.why))
    return pruned


def write_focus_file(
    pr_number: str,
    areas: list[FocusArea],
    churn: list[tuple[str, int]],
    repo_slug: str = "",
    head: str = "",
    diff_tokens: int = 0,
    state_dir: Path = STATE_DIR,
) -> Path:
    """Machine-readable hand-off for the skill, and the slice gate's record of
    the whole pass: which head it judged, how large it was, and which slices
    have run since."""
    path = focus_file_path(pr_number, repo_slug, state_dir)
    payload: FocusRecord = {
        "repo": repo_slug,
        "pr": pr_number,
        "head": head,
        "diff_tokens": diff_tokens,
        "focus_areas": [vars(a) for a in areas],
        "churn": [{"path": p, "lines": n} for p, n in churn],
        "slices": [],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def slice_gate_reason(focus: FocusRecord | None, head: str) -> str | None:
    """Why a slice may not run against this whole-pass record, or None if it may."""
    if focus is None:
        return "no whole-diff pass has run for this PR; run --pr without path filters first"
    if focus["head"] and head and focus["head"] != head:
        return (
            f"the whole-diff pass judged {focus['head'][:7]} but the PR is now at "
            f"{head[:7]}; run it again before slicing"
        )
    if len(focus["slices"]) >= MAX_SLICE_RUNS:
        return f"{MAX_SLICE_RUNS} slices have already run against this whole pass"
    if focus["focus_areas"]:
        return None
    tokens = focus["diff_tokens"]
    if tokens >= SLICE_GATE_TOKENS:
        return None
    return (
        f"the whole-diff pass (~{tokens:,} tokens, under {SLICE_GATE_TOKENS:,}) nominated "
        "no focus area, so there is nothing a second read would settle"
    )


def load_focus_file(path: Path) -> FocusRecord | None:
    """The whole pass's record, or None if the file is missing or not one this script wrote."""
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    if not isinstance(raw, dict):
        return None
    head, tokens, areas, churn, slices = (
        raw.get(k) for k in ("head", "diff_tokens", "focus_areas", "churn", "slices")
    )
    if not (isinstance(head, str) and isinstance(tokens, int)):
        return None
    if not (isinstance(areas, list) and isinstance(churn, list) and isinstance(slices, list)):
        return None
    return FocusRecord(
        repo=str(raw.get("repo", "")),
        pr=str(raw.get("pr", "")),
        head=head,
        diff_tokens=tokens,
        focus_areas=areas,
        churn=churn,
        slices=slices,
    )


def record_slice(path: Path, focus: FocusRecord, description: str) -> None:
    focus["slices"].append(description)
    path.write_text(json.dumps(focus, indent=2) + "\n")


def number_lines(text: str) -> str:
    """Prefix each line `cat -n` style. Besides letting reviewers cite lines, this
    stops OpenRouter 403ing ("prompt injection patterns detected") a line that
    starts with a chat role label such as `  system: ...`."""
    return "\n".join(f"{i:>6}\t{line}" for i, line in enumerate(text.splitlines(), 1))


def format_exclusions(excluded: dict[str, list[str]]) -> str:
    """`docs: 2, tests: 1` — per-category counts for stdout and the review body."""
    return ", ".join(f"{category}: {len(paths)}" for category, paths in excluded.items())


# Paths listed per category in the prompt; the rest are counted.
MAX_LISTED_EXCLUSIONS: int = 40


def build_pr_prompt(
    annotated_diff: str,
    context_block: str,
    extra_instructions: str,
    context_files: list[tuple[str, str]],
    excluded: dict[str, list[str]] | None = None,
) -> str:
    """User turn for --pr: instructions, PR description, attached files, what
    was left out, then the diff."""
    files_block = ""
    if context_files:
        files_block = (
            "<context_files>\n"
            + "".join(f'<file path="{path}">\n{number_lines(body)}\n</file>\n' for path, body in context_files)
            + "</context_files>\n\n"
        )
    excluded_block = ""
    if excluded:
        lines = []
        for category, paths in excluded.items():
            listed = ", ".join(paths[:MAX_LISTED_EXCLUSIONS])
            rest = len(paths) - MAX_LISTED_EXCLUSIONS
            lines.append(f"{category} ({len(paths)}): {listed}" + (f", and {rest} more" if rest > 0 else ""))
        excluded_block = "<excluded_files>\n" + "\n".join(lines) + "\n</excluded_files>\n\n"
    prompt = f"{context_block}{files_block}{excluded_block}Review this PR diff:\n\n```diff\n{annotated_diff}\n```"
    if extra_instructions:
        prompt = f"{extra_instructions}\n\n{prompt}"
    return prompt


def review_pr(
    pr_number: str,
    adapter: Adapter,
    roster: Roster,
    extra_instructions: str = "",
    ignore_paths: list[str] | None = None,
    only_paths: list[str] | None = None,
    context_files: list[tuple[str, str]] | None = None,
    whole_pass: bool = True,
    dry_run: bool = False,
    keep_paths: list[str] | None = None,
    trim_above: int = DEFAULT_TRIM_ABOVE_TOKENS,
) -> None:
    """Full PR review flow: fetch diff → plan input → size check → review → post.

    `whole_pass` is False when the caller restricted the diff (a vertical
    slice). A slice still prints any focus areas it nominates, but does not
    overwrite the whole pass's focus file, which is the one the skill reads.
    `dry_run` prints the parsed review as JSON on stdout instead of posting."""
    print(
        f"--> Reviewing PR #{pr_number} with {adapter.entry.name} ({adapter.entry.id})",
        file=sys.stderr,
    )

    diff = get_pr_diff(pr_number)
    if not diff.strip():
        print("PR diff is empty.", file=sys.stderr)
        return

    plan = plan_pr_input(diff, ignore_paths, only_paths, keep_paths, trim_above)
    diff = plan.diff
    print(
        f"--> Input: ~{plan.tokens_before:,} diff tokens in the PR, ~{plan.tokens_sent:,} sent",
        file=sys.stderr,
    )
    for category, paths in plan.excluded.items():
        print(f"    excluded {category} ({len(paths)}): {', '.join(paths)}", file=sys.stderr)

    # If every changed file was filtered out (docs-only PR, all snapshots, etc.),
    # exit cleanly. Sending an empty diff to the model would produce hallucinated
    # comments about content we explicitly meant to skip.
    if not diff.strip():
        count = sum(len(paths) for paths in plan.excluded.values())
        print(f"--> Nothing to review: all {count} changed file(s) excluded.", file=sys.stderr)
        print(f"excluded: {format_exclusions(plan.excluded)}")
        return

    annotated_diff = annotate_diff_with_line_numbers(diff)

    # Give the reviewer the author's framing (intent, scope, design choices)
    # alongside the diff. System prompt tells the model to treat it as the
    # author's view, not ground truth.
    pr_info = get_pr_info(pr_number)
    pr_title = pr_info.get("title", "").strip()
    pr_body = pr_info.get("body", "").strip()
    head = pr_info.get("headRefOid", "")
    repo_slug = get_repo_slug()
    focus_path = focus_file_path(pr_number, repo_slug)
    diff_tokens = int(len(annotated_diff) / CHARS_PER_TOKEN)

    # A slice runs only when the whole pass earned it. Checked before the
    # size check so a refused slice costs nothing, not even a token estimate.
    focus: FocusRecord | None = None
    if not whole_pass:
        focus = load_focus_file(focus_path)
        reason = slice_gate_reason(focus, head)
        if reason:
            raise SliceGateError(f"slice refused: {reason}.")
    context_block = ""
    if pr_title or pr_body:
        context_block = (
            "<pr_description>\n"
            f"Title: {pr_title}\n\n"
            f"{pr_body}\n"
            "</pr_description>\n\n"
        )

    # Everything in the prompt that is not the diff competes with it for the window.
    overhead = len(
        build_pr_prompt("", context_block, extra_instructions, context_files or [], plan.excluded)
    )
    overhead += len(PR_REVIEW_SYSTEM_PROMPT)
    entry = adapter.entry
    budget = diff_char_budget(entry, overhead)
    if len(annotated_diff) > budget:
        fits = [e.key for e in entries_that_fit(roster, len(annotated_diff), overhead)]
        hint = (
            f"Roster entries that would take it: {', '.join(fits)} (pass --model)."
            if fits
            else "No roster entry takes it whole: split the PR by vertical "
            "(one invariant's router + workflow + store together) with --only-path, "
            "never by layer."
        )
        if whole_pass:
            # Record the refused whole pass so the slices it sends you to
            # clear the gate: a diff no roster entry takes is over the size
            # threshold by definition.
            write_focus_file(pr_number, [], churn_by_file(diff), repo_slug, head, diff_tokens)
        raise DiffTooLargeError(
            f"diff is ~{diff_tokens:,} tokens after annotation; "
            f"{entry.key} ({_compact_count(entry.context_window)} window, "
            f"{_compact_count(entry.max_output_tokens or REPLY_RESERVE_TOKENS)} of it for output) "
            "has room for "
            f"~{int(budget / CHARS_PER_TOKEN):,} beside the prompt. {hint}"
        )
    print(
        f"--> Diff ~{diff_tokens:,} tokens of ~{int(budget / CHARS_PER_TOKEN):,} available on {entry.key}",
        file=sys.stderr,
    )

    prompt = build_pr_prompt(
        annotated_diff, context_block, extra_instructions, context_files or [], plan.excluded
    )

    # Single-turn review — no persisted history.
    history: list[JsonDict] = []
    history = adapter.add_message(history, "user", prompt)
    request_body = adapter.build_request(PR_REVIEW_SYSTEM_PROMPT, history)
    response_data = adapter.call(request_body)
    reply = require_complete(adapter.extract_response(response_data))
    print(f"--> {entry.key}: {reply.describe()}", file=sys.stderr)
    if not dry_run:
        print(f"usage: {reply.usage()}")
    text = reply.text

    # Parse JSON response
    try:
        # Strip markdown fences if present
        clean = text.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[1]
        if clean.endswith("```"):
            clean = clean.rsplit("```", 1)[0]
        review = json.loads(clean.strip())
    except json.JSONDecodeError as exc:
        print(text, file=sys.stderr)
        raise IncompleteReplyError(f"the model's reply is not valid JSON: {reply.describe()}") from exc

    summary = review.get("summary", "No summary provided.")
    comments = review.get("comments", [])
    areas = parse_focus_areas(review)

    print(f"\n{summary}\n", file=sys.stderr)
    print(f"  {len(comments)} inline comment(s)", file=sys.stderr)
    churn = churn_by_file(diff)
    areas = prune_focus_paths(areas, {path for path, _ in churn})
    if whole_pass:
        write_focus_file(pr_number, areas, churn, repo_slug, head, diff_tokens)
        print(f"  {len(areas)} focus area(s) for vertical slices -> {focus_path}", file=sys.stderr)
    else:
        assert focus is not None  # the gate loaded it
        only = ", ".join(only_paths or []) or "(none)"
        record_slice(focus_path, focus, f"only={only}; ignore={len(ignore_paths or [])}; {extra_instructions[:80]}")
        used = len(focus["slices"])
        print(
            f"  slice {used}/{MAX_SLICE_RUNS} recorded; {len(areas)} focus area(s) printed, file kept",
            file=sys.stderr,
        )
    for area in areas:
        print(f"    - {area.title}: {', '.join(area.paths)}", file=sys.stderr)
    summary += format_focus_section(areas)
    if plan.excluded:
        summary += f"\n\n_Not sent to the reviewer: {format_exclusions(plan.excluded)}._"

    if dry_run:
        print(
            json.dumps(
                {
                    "summary": summary,
                    "comments": comments,
                    "excluded": plan.excluded,
                    "usage": {
                        "prompt_tokens": reply.prompt_tokens,
                        "completion_tokens": reply.completion_tokens,
                        "reasoning_tokens": reply.reasoning_tokens,
                        "cost": reply.cost,
                    },
                },
                indent=2,
            )
        )
        print("--> Dry run: nothing posted", file=sys.stderr)
        return

    # Post to GitHub — the model saw the whole filtered diff, so anchors
    # validate against exactly what it reviewed.
    post_pr_review(
        pr_number,
        summary,
        comments,
        attribution=adapter.entry.tag,
        reviewer_key=adapter.entry.key,
        diff=diff,
    )
    print(f"--> Review posted to PR #{pr_number}", file=sys.stderr)
    if plan.excluded:
        print(f"excluded: {format_exclusions(plan.excluded)}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    # --help ends with the docstring's exit-code table, its one source.
    _, heading, exit_codes = (__doc__ or "").partition("Exit codes:")
    parser = argparse.ArgumentParser(
        description="Config-driven second-opinion code reviewer.\n"
        f"Models are declared in {CONFIG_PATH.name} next to this script; "
        "run --list to see them.",
        epilog=heading + exit_codes,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("message", nargs="?", default="", help="Message to send")
    parser.add_argument(
        "--model",
        dest="model_key",
        default="",
        metavar="KEY",
        help="Roster key of the model to use (default: the roster's `default`). See --list.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List the roster (key, access method, model id, whether its API key is set) and exit.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="With --list, also show each entry's full name and attribution tag.",
    )
    parser.add_argument(
        "--find-model",
        dest="find_model",
        default="",
        metavar="QUERY",
        help=(
            "Search OpenRouter's public catalog for QUERY (matches model id and "
            "name) and exit. Use it to resolve a marketing name to the exact `id` "
            "a roster entry needs. Needs no API key. Exit 1 if nothing matches."
        ),
    )
    parser.add_argument(
        "--check-versions",
        dest="check_versions",
        action="store_true",
        help=(
            "Compare every roster entry against OpenRouter's public catalog and report "
            "same-family ids listed later (e.g. claude-opus-5 -> claude-opus-5.5). The "
            "listing date decides, not version arithmetic. Also lists families the "
            "roster's vendors added. Report only; the roster is never edited. "
            "Needs no API key."
        ),
    )
    parser.add_argument(
        "--skip-version-check",
        dest="skip_version_check",
        action="store_true",
        help="Skip this review run's daily catalog check: no fetch, no report.",
    )
    parser.add_argument(
        "--catalog-notice",
        dest="catalog_notice",
        action="store_true",
        help=(
            "Run the daily catalog check, print its report to stdout, and exit 0; print "
            "nothing when there is nothing to report. For a session-start hook, so the "
            "report reaches the user however deep the reviewing agent ran. Needs no API key."
        ),
    )
    parser.add_argument(
        "--file",
        dest="file_paths",
        action="append",
        default=[],
        metavar="PATH",
        help=(
            "Attach a file's content. Repeatable. With --pr it rides along as read-only "
            "context (an RFC, a decision log, code from a layer the diff depends on) "
            "that the reviewer judges the diff against but does not comment on."
        ),
    )
    parser.add_argument(
        "--system", dest="system_prompt", default="", help="Override system prompt"
    )
    parser.add_argument("--pr", dest="pr_number", default="", help="Review a GitHub PR by number")
    parser.add_argument(
        "--ignore-path",
        dest="ignore_paths",
        action="append",
        default=[],
        metavar="PATTERN",
        help=(
            "Skip files matching PATTERN when reviewing a PR. A '**/' prefix matches "
            "at any depth ('**/dist/'); trailing-slash patterns match a directory "
            "prefix ('docs/'); other patterns use fnmatch globs ('*.snap'). "
            "Repeatable. Added to the defaults, which never send lockfiles, docs "
            "(prose markdown, docs/, .trail/, license text; markdown under "
            f"{', '.join(CODE_INPUT_MARKDOWN)} is code input and is sent), or "
            "generated output (*.generated.*, dist/, vendor/, *.snap, files headed "
            "@generated or DO NOT EDIT)."
        ),
    )
    parser.add_argument(
        "--keep-path",
        dest="keep_paths",
        action="append",
        default=[],
        metavar="PATTERN",
        help=(
            "Always send files matching PATTERN (same syntax as --ignore-path), "
            "past every default exclusion and the large-PR trim. Repeatable. For "
            "markdown a program reads that the code-input defaults miss."
        ),
    )
    parser.add_argument(
        "--trim-above",
        dest="trim_above",
        type=int,
        default=DEFAULT_TRIM_ABOVE_TOKENS,
        metavar="TOKENS",
        help=(
            "When the PR diff left after the default exclusions estimates over "
            f"TOKENS (default {DEFAULT_TRIM_ABOVE_TOKENS:,}), drop tests until it "
            "fits: those naming no changed source file first, largest first. "
            "Migrations go next, only if dropping them makes it fit. A diff still "
            "over is sent as it stands. 0 never trims."
        ),
    )
    parser.add_argument(
        "--only-path",
        dest="only_paths",
        action="append",
        default=[],
        metavar="PATTERN",
        help=(
            "Review only files matching PATTERN (same syntax as --ignore-path). "
            "Repeatable. The inverse of --ignore-path, for a vertical slice that "
            "names its handful of files instead of excluding everything else."
        ),
    )
    parser.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        help=(
            "With --pr, run the review and print it as JSON on stdout instead of "
            "posting to GitHub. The focus file is still written on a whole pass."
        ),
    )
    parser.add_argument("--session", dest="session", default="", help="Session ID to scope history (e.g. a UUID per conversation)")
    parser.add_argument("--ttl", dest="ttl_minutes", type=int, default=DEFAULT_TTL_MINUTES, help=f"Prune history older than N minutes (default: {DEFAULT_TTL_MINUTES}, 0 to disable)")
    parser.add_argument("--reset", action="store_true", help="Reset conversation history")
    parser.add_argument(
        "--history", action="store_true", help="Print conversation history"
    )
    args = parser.parse_args()

    # Catalog lookup needs neither the roster nor a key — a user resolving an
    # id is usually doing it *because* the roster has no entry yet.
    if args.find_model:
        try:
            catalog = parse_openrouter_catalog(fetch_openrouter_catalog())
        except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
            print(f"Error: could not fetch {OPENROUTER_CATALOG_URL}: {exc}", file=sys.stderr)
            sys.exit(1)
        hits = filter_catalog(catalog, args.find_model)
        if not hits:
            print(
                f"No model matches {args.find_model!r} "
                f"({len(catalog)} models in the catalog).",
                file=sys.stderr,
            )
            sys.exit(1)
        print(format_catalog(hits))
        return

    # Roster problems are exit 2 — distinct from an API failure (1), so a
    # caller can tell "you configured it wrong" from "the model call failed".
    try:
        roster = load_config()
        if args.list:
            print(format_roster(roster, verbose=args.verbose))
            return
        if args.check_versions:
            try:
                catalog = parse_openrouter_catalog(fetch_openrouter_catalog())
            except (urllib.error.URLError, json.JSONDecodeError, OSError) as exc:
                print(f"Error: could not fetch {OPENROUTER_CATALOG_URL}: {exc}", file=sys.stderr)
                sys.exit(1)
            print(format_version_report(check_versions(roster, catalog)))
            found = new_families(roster, catalog)
            print()
            if found:
                print(format_new_families(found))
            else:
                print(f"No new families since catalog_reviewed = {roster.catalog_reviewed}.")
            return
        if args.catalog_notice:
            cache = catalog_cache_path(CONFIG_PATH.read_bytes())
            notice = catalog_check(roster, cache, time.time(), _fetch_for_check)
            if notice:
                print(notice)
            return
        entry = roster.get(args.model_key) if args.model_key else roster.default_entry()
    except ConfigError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)

    adapter = make_adapter(entry)

    # Offline operations first — these are pure local file ops and must not
    # require an API key. A user setting up the script for the first time
    # may legitimately want to inspect or wipe history before configuring
    # any provider key.

    # Show history and exit
    if args.history:
        raw = adapter.load_history_raw()
        print(json.dumps(raw, indent=2))
        return

    # Read from stdin if no message yet (do it now so we know whether
    # --reset is being used standalone or with a message to send).
    message: str = args.message
    if not message and not sys.stdin.isatty():
        message = sys.stdin.read().strip()

    # Standalone --reset (no message) is also offline — clear and exit
    # without requiring an API key.
    if args.reset and not message and not args.pr_number:
        adapter.reset_history()
        print(f"History reset for {entry.key}.", file=sys.stderr)
        return

    if (message or args.pr_number) and not args.skip_version_check:
        cache = catalog_cache_path(CONFIG_PATH.read_bytes())
        notice = catalog_check(roster, cache, time.time(), _fetch_for_check)
        if notice:
            print(f"--> Catalog check:\n{notice}", file=sys.stderr)

    # Anything past this point will call the model's API.
    if not adapter.api_key():
        print(
            f"Error: {adapter.missing_credential()} "
            f"(required by model {entry.key!r}, access_method {entry.access_method}).",
            file=sys.stderr,
        )
        sys.exit(1)

    attached: list[tuple[str, str]] = []
    for file_path in args.file_paths:
        path = Path(file_path)
        if not path.is_file():
            print(f"Error: File not found: {file_path}", file=sys.stderr)
            sys.exit(1)
        attached.append((file_path, path.read_text()))

    # PR review mode
    if args.pr_number:
        try:
            review_pr(
                args.pr_number,
                adapter,
                roster,
                args.message,
                ignore_paths=args.ignore_paths,
                only_paths=args.only_paths,
                context_files=attached,
                whole_pass=not (args.ignore_paths or args.only_paths),
                dry_run=args.dry_run,
                keep_paths=args.keep_paths,
                trim_above=args.trim_above,
            )
        except DiffTooLargeError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(3)
        except SliceGateError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(4)
        except IncompleteReplyError as exc:
            print(f"Error: {exc}. Nothing posted.", file=sys.stderr)
            sys.exit(5)
        return

    # --reset combined with a message: reset first, then proceed to send.
    if args.reset:
        adapter.reset_history()

    if not message:
        parser.print_help()
        sys.exit(1)

    print(f"--> Model: {entry.name} ({entry.id})", file=sys.stderr)

    # Build full message
    full_message = message
    for _, file_content in attached:
        full_message += f"\n\n```\n{number_lines(file_content)}\n```"

    # Token estimate for large context warning
    token_est = int(len(full_message) / CHARS_PER_TOKEN)
    if token_est > 32000:
        print(
            f"--> Large context: ~{token_est} tokens. Consider context caching.",
            file=sys.stderr,
        )

    # Load history (filtered by session + TTL)
    session = args.session or None
    ttl = args.ttl_minutes
    history = adapter.load_history(session=session, ttl_minutes=ttl)

    # Preserve timestamps from surviving entries for re-save
    raw = adapter.load_history_raw()
    old_entries = raw.get("entries", [])
    # After load_history filtering, we have len(history) surviving messages.
    # Grab their timestamps (from the tail of old_entries that survived).
    if session and raw.get("session") != session:
        surviving_timestamps: list[float] = []
    else:
        cutoff = time.time() - (ttl * 60) if ttl > 0 else 0
        surviving_timestamps = [
            e["timestamp"] for e in old_entries if e.get("timestamp", 0) >= cutoff
        ]

    history = adapter.add_message(history, "user", full_message)
    surviving_timestamps.append(time.time())

    system_prompt = (
        args.system_prompt
        or os.environ.get("AGENT_REVIEWER_SYSTEM_PROMPT")
        or os.environ.get("GEMINI_SYSTEM_PROMPT")
        or DEFAULT_SYSTEM_PROMPT
    )

    # API call
    request_body = adapter.build_request(system_prompt, history)
    response_data = adapter.call(request_body)

    try:
        reply = require_complete(adapter.extract_response(response_data))
    except IncompleteReplyError as exc:
        print(f"Error: {exc}. Nothing saved to history.", file=sys.stderr)
        sys.exit(5)
    print(f"--> {entry.key}: tokens {reply.usage()}", file=sys.stderr)
    text = reply.text

    # Save to history
    history = adapter.add_message(history, "model", text, reply.signature)
    surviving_timestamps.append(time.time())
    adapter.save_history(history, session=session, timestamps=surviving_timestamps)

    # Output
    print(text)


if __name__ == "__main__":
    main()
