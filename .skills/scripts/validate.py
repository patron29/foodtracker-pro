#!/usr/bin/env python3
"""Check that this repository's agent system is complete and consistent.

Covers .skills/, the entry point (SKILLS.md), the assistant adapters and the
docs/ tree. Standard library only; Python 3.9 or newer.

    python3 .skills/scripts/validate.py            # human-readable report
    python3 .skills/scripts/validate.py --strict   # warnings fail too
    python3 .skills/scripts/validate.py --json     # machine-readable

Exit status: 0 no errors, 1 errors found, 2 could not run.

Every finding carries a check code (CFG, REG, LNK, ...). The codes, and how
to fix each one, are listed in .skills/README.md.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import subprocess
import sys
import urllib.parse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterator

SCHEMA_VERSION = 2
CONFIG_PATH = ".skills/config.yaml"
RULES_DIR = ".skills/rules"
AGENTS_DIR = ".skills/agents"
PROMPTS_DIR = ".skills/prompts"
SKILLS_DIR = ".skills/prompts/skills"
ADR_DIR = "docs/adr"
HANDOFFS_DIR = "docs/runbooks/handoffs"
WORKFLOW_PATH = ".github/workflows/skills-validate.yml"

MODES = ("template", "adopted")
ALLOW_MARKER = "scaffold:allow"
EXAMPLE_MARKER = "scaffold:example"
PLACEHOLDER_RE = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")
TODO_RE = re.compile(r"TODO\(owner\)")

NAME_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
NAME_MAX = 64
DESCRIPTION_MAX = 1024
PREFIX_RE = re.compile(r"^[A-Z]{2,4}$")
RULE_DEF_RE = re.compile(r"^\s*- \*\*([A-Z]{2,4})-(\d{2})\*\*")
RULE_REF_RE = re.compile(r"(?<![A-Za-z0-9-])([A-Z]{2,4})-(\d{2})(?![0-9A-Za-z])")

AGENT_SECTIONS = ("Use when", "Inputs", "Procedure", "Output", "Must not")
PROMPT_SECTIONS = ("Inputs", "Steps", "Output")
ADR_FILE_RE = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
ADR_TITLE_RE = re.compile(r"^# (\d{4})\. \S")
ADR_STATUSES = ("Proposed", "Accepted", "Rejected", "Deprecated", "Superseded")
HANDOFF_FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
CHANGELOG_RELEASE_RE = re.compile(r"^## \[(\d+\.\d+\.\d+[^\]]*)\] - (\d{4}-\d{2}-\d{2})\s*$")

DEFAULT_MAX_LINES = {"entry_point": 150, "rule": 100, "agent": 120, "prompt": 100, "skill": 200}
TEXT_SUFFIXES = {
    ".md", ".yaml", ".yml", ".mmd", ".puml", ".json", ".txt", ".example", ".py", ".sh", ".toml",
}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}
SKIP_FILES = {".DS_Store"}
ENV_FILE_RE = re.compile(r"(^|/)\.env(\.[^/]+)?$")
ENV_SAFE_SUFFIXES = (".example", ".sample", ".template")

# What a leaked credential looks like. Kept as patterns so that this file
# never contains anything that matches them.
SECRET_PATTERNS = (
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})\b")),
    ("Stripe live key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{40,}")),
    ("JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
)
OPAQUE_VALUE_RE = re.compile(r"^[A-Za-z0-9+/=_\-]{24,}$")
# A setting whose name says it is secret, a URL with a password in it, and the
# stand-ins people write where a value goes.
CREDENTIAL_NAME_RE = re.compile(r"(?:PASSWORD|PASSWD|PASSCODE|SECRET|TOKEN|KEY)$", re.I)
URL_PASSWORD_RE = re.compile(r"://[^/\s:@]*:(?!\*+@|<)[^/\s@]+@")
PLACEHOLDER_VALUE_RE = re.compile(r"\.\.\.|^<.*>$|^(?:your|change|replace|example|placeholder|xxx)", re.I)


# ---------------------------------------------------------------------------
# A strict YAML subset
# ---------------------------------------------------------------------------
#
# config.yaml and front matter are read without third-party packages, so they
# must stay inside a subset of YAML that this parser and every real YAML
# parser read the same way: mappings and lists by indentation, plain or quoted
# scalars, one-line [a, b] lists of scalars, {} and block scalars (| and >).
# Anything a full parser might read differently (anchors, tags, {a: b},
# yes/no, unquoted dates, "a: b" inside a plain value) is refused with a
# message that says to quote it.


class YamlError(ValueError):
    """The text left the supported YAML subset."""


_KEY_RE = re.compile(r"^(?P<key>[A-Za-z0-9_][A-Za-z0-9_.\-/]*)\s*:(?:\s+(?P<val>.*))?$")
_INT_RE = re.compile(r"^-?(?:0|[1-9]\d*)$")
_FLOAT_RE = re.compile(r"^-?(?:0|[1-9]\d*)\.\d+$")
_AMBIGUOUS_RE = re.compile(
    r"^(?:y|n|yes|no|on|off|\d{4}-\d{2}-\d{2}.*|0\d+|0x[0-9a-f]+|0o[0-7]+|[-+]?\.(?:inf|nan)|\d+:\d+.*)$",
    re.IGNORECASE,
)
_BLOCK_STYLES = ("|", ">", "|-", ">-", "|+", ">+")


def _parse_quoted(text: str, lineno: int) -> tuple[str, str]:
    """Read the quoted scalar that starts `text`. Returns (value, rest)."""
    quote = text[0]
    out: list[str] = []
    i = 1
    while i < len(text):
        ch = text[i]
        if quote == '"' and ch == "\\":
            if i + 1 >= len(text):
                break
            escaped = text[i + 1]
            known = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/", "0": "\0"}
            if escaped not in known:
                raise YamlError(f"line {lineno}: unsupported escape \\{escaped}")
            out.append(known[escaped])
            i += 2
            continue
        if ch == quote:
            if quote == "'" and text[i + 1 : i + 2] == "'":
                out.append("'")
                i += 2
                continue
            return "".join(out), text[i + 1 :]
        out.append(ch)
        i += 1
    raise YamlError(f"line {lineno}: quoted string is never closed")


def _plain(text: str, lineno: int) -> Any:
    """Interpret an unquoted scalar."""
    cut = text.find(" #")
    if cut != -1:
        text = text[:cut]
    text = text.strip()
    if not text:
        return None
    if text[0] in "&*!%@`|>{}?":
        raise YamlError(f"line {lineno}: quote this value (it starts with '{text[0]}')")
    if text.startswith("- ") or text == "-":
        raise YamlError(f"line {lineno}: quote this value (it starts with '- ')")
    if ": " in text or text.endswith(":"):
        raise YamlError(f"line {lineno}: quote this value (it contains ': ')")
    lowered = text.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered in ("null", "~"):
        return None
    if _INT_RE.match(text):
        return int(text)
    if _FLOAT_RE.match(text):
        return float(text)
    if _AMBIGUOUS_RE.match(text):
        raise YamlError(f"line {lineno}: quote this value ('{text}' is read differently by different YAML parsers)")
    return text


def _flow_list(text: str, lineno: int) -> list[Any]:
    """Read a one-line [a, "b", 3] list of scalars."""
    cut = text.rfind("]")
    tail = text[cut + 1 :].strip() if cut != -1 else "x"
    if cut == -1 or (tail and not tail.startswith("#")):
        raise YamlError(f"line {lineno}: a [list] must open and close on one line")
    rest = text[1:cut]
    items: list[Any] = []
    while True:
        rest = rest.lstrip()
        if not rest:
            break
        if rest[0] in "\"'":
            value, rest = _parse_quoted(rest, lineno)
            items.append(value)
            rest = rest.lstrip()
        else:
            comma = rest.find(",")
            token = rest if comma == -1 else rest[:comma]
            if "[" in token or "{" in token:
                raise YamlError(f"line {lineno}: nested [lists] and {{maps}} are not supported")
            if not token.strip():
                raise YamlError(f"line {lineno}: empty item in list")
            items.append(_plain(token, lineno))
            rest = "" if comma == -1 else rest[comma:]
        if not rest:
            break
        if rest[0] != ",":
            raise YamlError(f"line {lineno}: expected ',' between list items")
        rest = rest[1:]
    return items


def _scalar(text: str, lineno: int) -> Any:
    text = text.strip()
    if not text or text.startswith("#"):
        return None
    if text[0] in "\"'":
        value, rest = _parse_quoted(text, lineno)
        rest = rest.strip()
        if rest and not rest.startswith("#"):
            raise YamlError(f"line {lineno}: unexpected text after the closing quote")
        return value
    if text.startswith("["):
        return _flow_list(text, lineno)
    if text == "{}" or (text.startswith("{}") and text[2:].strip().startswith("#")):
        return {}
    return _plain(text, lineno)


def _is_item(content: str) -> bool:
    return content == "-" or content.startswith("- ")


class _Parser:
    def __init__(self, text: str) -> None:
        # (line number, indent or None for blank/comment lines, raw line)
        self.lines: list[tuple[int, int | None, str]] = []
        started = False
        for number, raw in enumerate(text.splitlines(), 1):
            lead = raw[: len(raw) - len(raw.lstrip())]
            if "\t" in lead:
                raise YamlError(f"line {number}: tab used for indentation")
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                self.lines.append((number, None, raw))
                continue
            if stripped == "---" and not started:
                started = True
                continue
            if stripped in ("---", "..."):
                raise YamlError(f"line {number}: more than one document")
            started = True
            self.lines.append((number, len(lead), raw.rstrip()))
        self.i = 0

    def peek(self) -> tuple[int, int, str] | None:
        while self.i < len(self.lines) and self.lines[self.i][1] is None:
            self.i += 1
        if self.i >= len(self.lines):
            return None
        number, indent, raw = self.lines[self.i]
        assert indent is not None
        return number, indent, raw

    def document(self) -> Any:
        first = self.peek()
        if first is None:
            return None
        value = self.node(first[1])
        extra = self.peek()
        if extra is not None:
            raise YamlError(f"line {extra[0]}: unexpected indentation")
        return value

    def node(self, indent: int) -> Any:
        line = self.peek()
        assert line is not None
        return self.sequence(indent) if _is_item(line[2].strip()) else self.mapping(indent)

    def mapping(self, indent: int) -> dict[str, Any]:
        result: dict[str, Any] = {}
        while True:
            line = self.peek()
            if line is None:
                break
            number, found, raw = line
            content = raw.strip()
            if found < indent or (found == indent and _is_item(content)):
                break
            if found > indent:
                raise YamlError(f"line {number}: unexpected indentation")
            match = _KEY_RE.match(content)
            if not match:
                raise YamlError(f"line {number}: expected 'key: value'")
            key = match.group("key")
            if key in result:
                raise YamlError(f"line {number}: key '{key}' appears twice")
            self.i += 1
            result[key] = self.value(match.group("val") or "", indent, number, in_mapping=True)
        return result

    def sequence(self, indent: int) -> list[Any]:
        result: list[Any] = []
        while True:
            line = self.peek()
            if line is None:
                break
            number, found, raw = line
            content = raw.strip()
            if found < indent or (found == indent and not _is_item(content)):
                break
            if found > indent:
                raise YamlError(f"line {number}: unexpected indentation")
            rest = content[1:]
            inner = indent + 1 + (len(rest) - len(rest.lstrip()))
            rest = rest.strip()
            if rest and rest[0] not in "\"'[{#" and _KEY_RE.match(rest):
                # "- key: value" opens a mapping whose keys sit at `inner`.
                self.lines[self.i] = (number, inner, " " * inner + rest)
                result.append(self.mapping(inner))
            else:
                self.i += 1
                result.append(self.value(rest, indent, number, in_mapping=False))
        return result

    def value(self, text: str, indent: int, number: int, in_mapping: bool) -> Any:
        """The value that follows a key or a '-' on a line indented by `indent`."""
        text = text.strip()
        if text.startswith("#"):
            text = ""
        if text.split(" #")[0].strip() in _BLOCK_STYLES:
            return self.block_scalar(indent, text.split(" #")[0].strip())
        if text:
            if text[0] in "\"'[" or text.startswith("{}"):
                return _scalar(text, number)
            return self.plain_scalar(text, indent, number)
        following = self.peek()
        if following is None:
            return None
        _, found, raw = following
        if found > indent:
            return self.node(found)
        if found == indent and in_mapping and _is_item(raw.strip()):
            return self.sequence(indent)
        return None

    def plain_scalar(self, text: str, indent: int, number: int) -> Any:
        """A plain scalar, including continuation lines indented deeper."""
        parts = [text]
        while self.i < len(self.lines):
            cont_number, found, raw = self.lines[self.i]
            if found is None:
                # A blank line or a comment ends a plain scalar.
                break
            if found <= indent:
                break
            content = raw.strip()
            if _KEY_RE.match(content) or _is_item(content):
                raise YamlError(
                    f"line {cont_number}: this looks like a new key or item inside the value "
                    f"that starts on line {number}; quote the value or use a '|' block"
                )
            parts.append(content)
            self.i += 1
        if len(parts) == 1:
            return _plain(text, number)
        return _plain(" ".join(_strip_comment(part) for part in parts), number)

    def block_scalar(self, indent: int, style: str) -> str:
        chunk: list[str] = []
        block_indent: int | None = None
        while self.i < len(self.lines):
            number, found, raw = self.lines[self.i]
            actual = len(raw) - len(raw.lstrip(" "))
            if not raw.strip():
                chunk.append("")
                self.i += 1
                continue
            if actual <= indent:
                break
            if block_indent is None:
                block_indent = actual
            if actual < block_indent:
                raise YamlError(f"line {number}: block text is indented less than its first line")
            chunk.append(raw[block_indent:].rstrip())
            self.i += 1
        while chunk and chunk[-1] == "":
            chunk.pop()
        if style.startswith("|"):
            body = "\n".join(chunk)
        else:
            paragraphs: list[str] = []
            current: list[str] = []
            for line in chunk:
                if line:
                    current.append(line)
                else:
                    paragraphs.append(" ".join(current))
                    current = []
            paragraphs.append(" ".join(current))
            body = "\n".join(paragraphs)
        return body if style.endswith("-") or not body else body + "\n"


def _strip_comment(text: str) -> str:
    cut = text.find(" #")
    return (text if cut == -1 else text[:cut]).strip()


def parse_yaml(text: str) -> Any:
    """Parse the supported YAML subset. Raises YamlError outside it."""
    return _Parser(text).document()


# ---------------------------------------------------------------------------
# Markdown helpers
# ---------------------------------------------------------------------------

_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_CODE_SPAN_RE = re.compile(r"(`+)(?:(?!\1).)+?\1", re.S)
_INLINE_LINK_RE = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
_REFERENCE_LINK_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_IMPORT_RE = re.compile(r"^@(\S+)\s*$")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


_LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def prose_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield (line number, line) for every line outside fenced code blocks."""
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), 1):
        match = _FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence is None:
            yield number, line


def strip_code_spans(line: str) -> str:
    return _CODE_SPAN_RE.sub("", line)


def code_spans(line: str) -> list[str]:
    return [match.group(0).strip("`").strip() for match in _CODE_SPAN_RE.finditer(line)]


def _blank(match: re.Match[str]) -> str:
    """Remove a match but keep its line breaks, so line numbers stay true."""
    return "\n" * match.group(0).count("\n")


def _link_blocks(text: str) -> list[tuple[int, str]]:
    """(first line number, text) of each run of lines a link may wrap across.

    Leaves out fenced and indented code. A list item, table row or heading
    starts a run of its own.
    """
    blocks: list[tuple[int, list[str]]] = []
    previous, in_list, in_code = 0, False, False
    after_blank = True
    for number, line in prose_lines(text):
        if not line.strip():
            after_blank = True
            continue
        indent = len(line) - len(line.lstrip(" "))
        item = bool(_LIST_ITEM_RE.match(line)) and (indent < 4 or in_list)
        if item:
            in_list = True
        elif indent == 0 and after_blank:
            in_list = False
        in_code = indent >= 4 and not in_list and (after_blank or in_code)
        if in_code:
            after_blank = False
            continue
        if item or after_blank or number != previous + 1 or line.lstrip()[0] in "|#>":
            blocks.append((number, []))
        blocks[-1][1].append(line)
        previous, after_blank = number, False
    return [(number, "\n".join(lines)) for number, lines in blocks]


def link_targets(text: str) -> list[tuple[int, str]]:
    """Every link and image target in the prose of a Markdown document."""
    lines = [""] * len(text.splitlines())
    starts = set()
    for first, block in _link_blocks(text):
        starts.add(first)
        # Code first: a comment marker inside `code` is not a comment.
        for offset, line in enumerate(_CODE_SPAN_RE.sub(_blank, block).split("\n")):
            lines[first - 1 + offset] = line
    lines = _COMMENT_RE.sub(_blank, "\n".join(lines)).split("\n")
    found: list[tuple[int, str]] = []
    for first in sorted(starts):
        end = first
        while end < len(lines) and end + 1 not in starts and lines[end].strip():
            end += 1
        run = []
        for number in range(first, end + 1):
            reference = _REFERENCE_LINK_RE.match(lines[number - 1])
            if reference:
                found.append((number, reference.group(1).strip("<>")))
            run.append("" if reference else lines[number - 1])
        block = "\n".join(run)
        for match in _INLINE_LINK_RE.finditer(block):
            found.append((first + block.count("\n", 0, match.start(1)), match.group(1).strip("<>")))
    return sorted(found, key=lambda item: item[0])


def headings(text: str, level: int | None = None) -> list[tuple[int, int, str]]:
    """(line number, level, title) for each heading outside code fences."""
    found = []
    for number, line in prose_lines(text):
        match = _HEADING_RE.match(line)
        if match and (level is None or len(match.group(1)) == level):
            found.append((number, len(match.group(1)), match.group(2).strip()))
    return found


def heading_slugs(text: str) -> set[str]:
    """The anchors GitHub generates for a document's headings."""
    counts: dict[str, int] = {}
    slugs: set[str] = set()
    for _, _, title in headings(text):
        title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", title)
        title = re.sub(r"[`*]", "", title).strip().lower()
        slug = re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
        seen = counts.get(slug, 0)
        counts[slug] = seen + 1
        slugs.add(slug if seen == 0 else f"{slug}-{seen}")
    return slugs


def parse_front_matter(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Return (front matter or None, error message or None)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            try:
                data = parse_yaml("\n".join(lines[1:index]))
            except YamlError as exc:
                return None, f"front matter: {exc}"
            if data is None:
                return {}, None
            if not isinstance(data, dict):
                return None, "front matter must be 'key: value' lines"
            return data, None
    return None, "front matter is opened with '---' but never closed"


# ---------------------------------------------------------------------------
# Findings and shared helpers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Finding:
    level: str  # "error" or "warning"
    code: str
    path: str  # repository-relative; "" for the repository as a whole
    line: int  # 0 when the finding is not about one line
    message: str

    def render(self) -> str:
        where = self.path + (f":{self.line}" if self.line else "") if self.path else "(repository)"
        return f"{self.level:<7} [{self.code}] {where}  {self.message}"


def find_root(start: Path) -> Path | None:
    """The nearest directory at or above `start` that holds .skills/config.yaml."""
    start = start.resolve()
    for candidate in [start, *start.parents]:
        if (candidate / CONFIG_PATH).is_file():
            return candidate
    return None


def load_config(root: Path) -> dict[str, Any]:
    """Parse .skills/config.yaml. Raises OSError or YamlError."""
    try:
        text = (root / CONFIG_PATH).read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise YamlError("the file is not UTF-8 text") from exc
    data = parse_yaml(text)
    if not isinstance(data, dict):
        raise YamlError("the file must be 'key: value' lines at the top level")
    return data


def _skipped(relative: Path) -> bool:
    return bool(set(relative.parts) & SKIP_DIRS) or relative.name in SKIP_FILES


def leaves_repository(relative: str) -> bool:
    """True for a configured path that is absolute or climbs out with '..'."""
    return Path(relative).is_absolute() or ".." in Path(relative).parts


def unsafe_destination(root: Path, path: Path) -> str:
    """Why a copy must not be written to or deleted at `path`, or '' when it is safe."""
    resolved_root = root.resolve()
    parent = path.parent.resolve()
    if path.is_symlink():
        return "it is a link"
    if parent != resolved_root and resolved_root not in parent.parents:
        return "it is outside the repository"
    if path.exists() and not path.is_file():
        return "it is not a regular file"
    for folder in path.parents:
        if folder == root:
            break
        if (folder.is_symlink() or folder.exists()) and not folder.is_dir():
            return f"{folder.name} is not a folder"
    return ""


def mirror_pairs(root: Path, config: dict[str, Any]) -> list[tuple[Path, Path]]:
    """(source, copy) for every skill and agent file an assistant needs mirrored.

    Assistants discover skills and agents only in their own directories, so the
    canonical files under .skills/ are copied there. sync.py writes the copies;
    the validator checks they are current.
    """
    registry = config.get("registry")
    assistants = config.get("assistants")
    if not isinstance(registry, dict) or not isinstance(assistants, dict):
        return []
    pairs: dict[Path, Path] = {}
    for settings in assistants.values():
        if not isinstance(settings, dict) or settings.get("enabled") is not True:
            continue
        skills_dir = settings.get("skills_dir")
        agents_dir = settings.get("agents_dir")
        skills, agents = registry.get("skills"), registry.get("agents")
        if isinstance(skills_dir, str) and skills_dir and isinstance(skills, list):
            for relative in skills:
                if not isinstance(relative, str):
                    continue
                source_dir = root / relative
                if not source_dir.is_dir():
                    continue
                for source in sorted(source_dir.rglob("*")):
                    inside = source.relative_to(source_dir)
                    if source.is_file() and not _skipped(inside):
                        pairs[root / skills_dir / source_dir.name / inside] = source
        if isinstance(agents_dir, str) and agents_dir and isinstance(agents, list):
            for relative in agents:
                if isinstance(relative, str) and (root / relative).is_file():
                    pairs[root / agents_dir / Path(relative).name] = root / relative
    return [(source, copy) for copy, source in sorted(pairs.items())]


def mirrored_skill_dirs(root: Path, config: dict[str, Any]) -> list[Path]:
    """Every <skills_dir>/<skill name> folder that sync.py owns outright."""
    owned = set()
    for _, copy in mirror_pairs(root, config):
        parts = _skill_root_parts(root, config, copy)
        if parts:
            owned.add(root.joinpath(*parts))
    return sorted(owned)


def _skill_root_parts(root: Path, config: dict[str, Any], copy: Path) -> tuple[str, ...]:
    """Parts of <skills_dir>/<skill name> for a mirrored skill file, else ()."""
    assistants = config.get("assistants")
    if not isinstance(assistants, dict):
        return ()
    relative = copy.relative_to(root).parts
    for settings in assistants.values():
        if not isinstance(settings, dict):
            continue
        skills_dir = settings.get("skills_dir")
        if isinstance(skills_dir, str) and skills_dir:
            base = Path(skills_dir).parts
            if relative[: len(base)] == base and len(relative) > len(base) + 1:
                return relative[: len(base) + 1]
    return ()


# ---------------------------------------------------------------------------
# The validator
# ---------------------------------------------------------------------------


class Validator:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.findings: list[Finding] = []
        self.config: dict[str, Any] = {}
        self.mode = "template"
        self.entry_point = "SKILLS.md"
        self.placeholders: dict[str, Any] = {}
        self.rules: list[tuple[str, str]] = []
        self.agents: list[str] = []
        self.prompts: list[str] = []
        self.skills: list[str] = []
        self.docs: list[str] = []
        self.assistants: dict[str, dict[str, Any]] = {}
        self.commands: dict[str, str] = {}
        self.gates: list[str] = []
        self.protected: list[dict[str, Any]] = []
        self.credential_env_vars: list[str] = []
        self.max_lines = dict(DEFAULT_MAX_LINES)
        self.changelog_format = "keep-a-changelog"
        self._texts: dict[Path, str | None] = {}
        self._managed: list[Path] | None = None

    # -- reporting ---------------------------------------------------------

    def _rel(self, path: Path | str) -> str:
        if isinstance(path, str):
            return path
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return str(path)

    def error(self, code: str, path: Path | str, message: str, line: int = 0) -> None:
        self.findings.append(Finding("error", code, self._rel(path), line, message))

    def warn(self, code: str, path: Path | str, message: str, line: int = 0) -> None:
        self.findings.append(Finding("warning", code, self._rel(path), line, message))

    def read(self, path: Path) -> str | None:
        if path not in self._texts:
            try:
                self._texts[path] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                self._texts[path] = None
        return self._texts[path]

    # -- running -----------------------------------------------------------

    def run(self) -> list[Finding]:
        if self.load():
            for check in (
                self.check_registry,
                self.check_entry_point,
                self.check_rules,
                self.check_agents,
                self.check_prompts,
                self.check_skills,
                self.check_adapters,
                self.check_adrs,
                self.check_handoffs,
                self.check_changelog,
                self.check_commands,
                self.check_protected,
                self.check_markers,
                self.check_links,
                self.check_secrets,
            ):
                check()
        self.findings.sort(key=lambda f: (f.level != "error", f.path, f.line, f.code, f.message))
        return self.findings

    # -- CFG: the config file ----------------------------------------------

    def load(self) -> bool:
        try:
            self.config = load_config(self.root)
        except OSError:
            self.error("CFG", CONFIG_PATH, "missing or unreadable")
            return False
        except YamlError as exc:
            self.error("CFG", CONFIG_PATH, f"outside the supported YAML subset: {exc}")
            return False

        before = len(self.findings)
        config = self.config

        def bad(message: str) -> None:
            self.error("CFG", CONFIG_PATH, message)

        def section(name: str) -> dict[str, Any]:
            value = config.get(name)
            if not isinstance(value, dict):
                bad(f"'{name}' must be a section of 'key: value' lines")
                return {}
            return value

        def strings(value: Any, name: str) -> list[str]:
            if value is None:
                return []
            if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
                bad(f"'{name}' must be a list of non-empty strings")
                return []
            return list(value)

        if config.get("schema_version") != SCHEMA_VERSION:
            # A config from another version has different sections throughout.
            # One message that says what to do beats a dozen that each
            # describe a symptom.
            bad(
                f"'schema_version' must be {SCHEMA_VERSION}. If this file comes from an earlier version of the "
                "scaffold, start again from the scaffold's .skills/config.yaml and carry this project's "
                "values across (adopt-scaffold skill, 'Updating a project that already has the scaffold')"
            )
            return False

        scaffold = section("scaffold")
        mode = scaffold.get("mode")
        if mode in MODES:
            self.mode = mode
        else:
            bad("'scaffold.mode' must be 'template' or 'adopted'")
        placeholders = scaffold.get("placeholders")
        if placeholders is None:
            placeholders = {}
        if isinstance(placeholders, dict) and all(
            isinstance(name, str) and re.fullmatch(r"[A-Z][A-Z0-9_]*", name) and isinstance(text, str) and text
            for name, text in placeholders.items()
        ):
            self.placeholders = placeholders
        else:
            bad("'scaffold.placeholders' must map UPPER_SNAKE names to a description")

        workspace = section("workspace")
        entry_point = workspace.get("entry_point")
        if isinstance(entry_point, str) and entry_point:
            self.entry_point = entry_point
        else:
            bad("'workspace.entry_point' must name the entry-point file")
        if not isinstance(workspace.get("default_branch"), str) or not workspace.get("default_branch"):
            bad("'workspace.default_branch' must name a branch")

        assistants = section("assistants")
        for name, settings in assistants.items():
            if not isinstance(settings, dict) or not isinstance(settings.get("enabled"), bool):
                bad(f"'assistants.{name}' needs 'enabled: true' or 'enabled: false'")
                continue
            for key in ("adapter", "skills_dir", "agents_dir"):
                if key in settings and not (isinstance(settings[key], str) and settings[key]):
                    bad(f"'assistants.{name}.{key}' must be a path")
                elif key in settings and leaves_repository(settings[key]):
                    bad(f"'assistants.{name}.{key}' must stay inside the repository: {settings[key]}")
            if settings["enabled"] and not isinstance(settings.get("adapter"), str):
                bad(f"'assistants.{name}' is enabled and needs an 'adapter' file")
            self.assistants[str(name)] = settings

        api = config.get("api")
        if api is not None:
            if isinstance(api, dict):
                self.credential_env_vars = strings(api.get("credential_env_vars"), "api.credential_env_vars")
                for name in self.credential_env_vars:
                    if not re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
                        bad(f"'api.credential_env_vars': '{name}' is not an environment variable NAME")
            else:
                bad("'api' must be a section of 'key: value' lines")

        registry = section("registry")
        rules = registry.get("rules")
        if isinstance(rules, list) and all(
            isinstance(rule, dict) and isinstance(rule.get("path"), str) and isinstance(rule.get("prefix"), str)
            for rule in rules
        ):
            self.rules = [(rule["path"], rule["prefix"]) for rule in rules]
        else:
            bad("'registry.rules' must be a list of entries with 'path' and 'prefix'")
        self.agents = strings(registry.get("agents"), "registry.agents")
        self.prompts = strings(registry.get("prompts"), "registry.prompts")
        self.skills = strings(registry.get("skills"), "registry.skills")
        self.docs = strings(registry.get("docs"), "registry.docs")

        commands = section("commands")
        if all(isinstance(key, str) and isinstance(value, str) for key, value in commands.items()):
            self.commands = commands
        else:
            bad("'commands' must map a name to a command line (use \"\" when there is none)")
        self.gates = strings(config.get("gates"), "gates")

        protected = config.get("protected")
        if protected is None:
            protected = []
        if isinstance(protected, list) and all(
            isinstance(entry, dict)
            and isinstance(entry.get("path"), str) and entry.get("path")
            and isinstance(entry.get("rule"), str) and entry.get("rule")
            for entry in protected
        ):
            self.protected = protected
        else:
            bad("'protected' must be a list of entries with a 'path' and a 'rule'")

        validation = config.get("validation")
        if validation is not None:
            if not isinstance(validation, dict):
                bad("'validation' must be a section of 'key: value' lines")
            else:
                limits = validation.get("max_lines")
                if limits is not None:
                    if isinstance(limits, dict) and all(
                        key in DEFAULT_MAX_LINES and isinstance(value, int) and not isinstance(value, bool) and value > 0
                        for key, value in limits.items()
                    ):
                        self.max_lines.update(limits)
                    else:
                        bad("'validation.max_lines' keys are " + ", ".join(DEFAULT_MAX_LINES) + " with positive numbers")
                changelog = validation.get("changelog", self.changelog_format)
                if changelog in ("keep-a-changelog", "none"):
                    self.changelog_format = changelog
                else:
                    bad("'validation.changelog' must be 'keep-a-changelog' or 'none'")
        return len(self.findings) == before

    # -- shared ------------------------------------------------------------

    def managed_files(self) -> list[Path]:
        """The text files this system owns and checks."""
        if self._managed is None:
            found: set[Path] = set()
            singles = [self.entry_point, "README.md", "CONTRIBUTING.md", "CHANGELOG.md", ".env.example", WORKFLOW_PATH]
            singles += [s["adapter"] for s in self.assistants.values() if s.get("enabled") and isinstance(s.get("adapter"), str)]
            for relative in singles:
                if (self.root / relative).is_file():
                    found.add(self.root / relative)
            for top in (".skills", "docs"):
                base = self.root / top
                if not base.is_dir():
                    continue
                for path in base.rglob("*"):
                    if path.is_file() and not _skipped(path.relative_to(self.root)) and path.suffix in TEXT_SUFFIXES:
                        found.add(path)
            self._managed = sorted(found)
        return self._managed

    def resolve_target(self, source: Path, target: str) -> tuple[Path | None, str]:
        """Resolve a link target. Returns (path or None for external links, anchor)."""
        if _SCHEME_RE.match(target) or target.startswith("//"):
            return None, ""
        path_part, _, anchor = target.partition("#")
        path_part = urllib.parse.unquote(path_part.split("?")[0])
        if not path_part:
            return source, anchor
        base = self.root if path_part.startswith("/") else source.parent
        return (base / path_part.lstrip("/")).resolve(), anchor

    def linked_paths(self, source: Path, text: str) -> set[Path]:
        paths = set()
        for _, target in link_targets(text):
            resolved, _ = self.resolve_target(source, target)
            if resolved is not None:
                paths.add(resolved)
        return paths

    def check_length(self, path: Path, text: str, kind: str) -> None:
        count = len(text.splitlines())
        limit = self.max_lines[kind]
        if count > limit:
            self.error("LEN", path, f"{count} lines; the limit for this kind of file is {limit}. Move detail into docs/ and link to it")

    def require_sections(self, code: str, path: Path, text: str, wanted: tuple[str, ...] | list[str]) -> None:
        present = {title for _, _, title in headings(text, level=2)}
        for title in wanted:
            if title not in present:
                self.error(code, path, f"missing section '## {title}'")

    def require_title(self, code: str, path: Path, text: str) -> None:
        top = headings(text, level=1)
        if len(top) != 1:
            self.error(code, path, f"needs exactly one '# ' title line (found {len(top)})")

    # -- REG: what the config says exists -----------------------------------

    def check_registry(self) -> None:
        seen: set[str] = set()

        def registered(relative: str, kind: str, want_dir: bool = False) -> None:
            if relative in seen:
                self.error("REG", CONFIG_PATH, f"{relative} is registered twice")
            seen.add(relative)
            path = self.root / relative
            if not (path.is_dir() if want_dir else path.is_file()):
                self.error("REG", CONFIG_PATH, f"registered {kind} not found: {relative}")

        for relative, _ in self.rules:
            registered(relative, "rule")
        for relative in self.agents:
            registered(relative, "agent")
        for relative in self.prompts:
            registered(relative, "prompt")
            if not relative.endswith(".prompt.md"):
                self.error("REG", CONFIG_PATH, f"{relative}: prompt files are named <name>.prompt.md")
        for relative in self.skills:
            registered(relative, "skill", want_dir=True)
        for relative in self.docs:
            if not (self.root / relative).exists():
                self.error("REG", CONFIG_PATH, f"registered doc not found: {relative}")

        def unregistered(directory: str, known: set[str], kind: str) -> None:
            base = self.root / directory
            if base.is_dir():
                for path in sorted(base.glob("*.md")):
                    if self._rel(path) not in known:
                        self.error("REG", path, f"this {kind} is not listed under registry in {CONFIG_PATH}")

        unregistered(RULES_DIR, {relative for relative, _ in self.rules}, "rule")
        unregistered(AGENTS_DIR, set(self.agents), "agent")
        unregistered(PROMPTS_DIR, set(self.prompts), "prompt")
        skills_base = self.root / SKILLS_DIR
        if skills_base.is_dir():
            for path in sorted(skills_base.iterdir()):
                if path.is_dir() and path.name not in SKIP_DIRS and self._rel(path) not in set(self.skills):
                    self.error("REG", path, f"this skill is not listed under registry in {CONFIG_PATH}")

    # -- ENT: the entry point is a complete table of contents ---------------

    def check_entry_point(self) -> None:
        path = self.root / self.entry_point
        text = self.read(path)
        if text is None:
            self.error("ENT", self.entry_point, "the entry point is missing")
            return
        self.require_title("ENT", path, text)
        self.check_length(path, text, "entry_point")
        linked = self.linked_paths(path, text)

        def must_link(relative: str, *alternatives: str) -> None:
            if not any((self.root / option).resolve() in linked for option in (relative, *alternatives)):
                self.error("ENT", path, f"does not link to {relative}")

        must_link(CONFIG_PATH)
        for relative, _ in self.rules:
            must_link(relative)
        for relative in self.agents + self.prompts:
            must_link(relative)
        for relative in self.skills:
            must_link(relative, relative + "/SKILL.md")
        for name in self.gates:
            command = self.commands.get(name, "")
            if command and command not in text:
                self.error("ENT", path, f"does not show the '{name}' gate command exactly as {CONFIG_PATH} has it: {command}")

    # -- RID: rule ids --------------------------------------------------------

    def check_rules(self) -> None:
        prefixes: dict[str, str] = {}
        defined: dict[str, tuple[Path, int]] = {}
        for relative, prefix in self.rules:
            if not PREFIX_RE.match(prefix):
                self.error("RID", CONFIG_PATH, f"{relative}: prefix '{prefix}' must be 2 to 4 capital letters")
                continue
            if prefix in prefixes:
                self.error("RID", CONFIG_PATH, f"prefix '{prefix}' is used by both {prefixes[prefix]} and {relative}")
                continue
            prefixes[prefix] = relative
        for relative, prefix in self.rules:
            path = self.root / relative
            text = self.read(path)
            if text is None or prefixes.get(prefix) != relative:
                continue
            self.require_title("RID", path, text)
            self.check_length(path, text, "rule")
            count = 0
            for number, line in prose_lines(text):
                match = RULE_DEF_RE.match(line)
                if not match:
                    continue
                rule_id = f"{match.group(1)}-{match.group(2)}"
                if match.group(1) != prefix:
                    self.error("RID", path, f"{rule_id} does not use this file's prefix '{prefix}'", number)
                    continue
                count += 1
                if rule_id in defined:
                    self.error("RID", path, f"{rule_id} is already defined at {self._rel(defined[rule_id][0])}:{defined[rule_id][1]}", number)
                else:
                    defined[rule_id] = (path, number)
            if count == 0:
                self.error("RID", path, f"defines no rules; a rule line starts with '- **{prefix}-01**'")
        for path in self.managed_files():
            if path.suffix != ".md":
                continue
            text = self.read(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if ALLOW_MARKER in line:
                    continue
                for match in RULE_REF_RE.finditer(line):
                    rule_id = f"{match.group(1)}-{match.group(2)}"
                    if match.group(1) in prefixes and rule_id not in defined:
                        self.error("RID", path, f"refers to rule {rule_id}, which is not defined", number)

    # -- AGT / PRM / SKL ------------------------------------------------------

    def check_identity(self, code: str, path: Path, text: str, expected: str) -> None:
        """Front matter with a name that matches the file and a description."""
        data, problem = parse_front_matter(text)
        if problem:
            self.error(code, path, problem)
            return
        if data is None:
            self.error(code, path, "needs front matter ('---' block) with 'name' and 'description'")
            return
        name = data.get("name")
        if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > NAME_MAX:
            self.error(code, path, f"'name' must be lowercase letters, digits and single hyphens, at most {NAME_MAX} characters")
        elif name != expected:
            self.error(code, path, f"'name' is '{name}' but the file or folder is called '{expected}'")
        description = data.get("description")
        if not isinstance(description, str) or not description.strip():
            self.error(code, path, "'description' must say what this is for and when to use it")
        elif len(description) > DESCRIPTION_MAX:
            self.error(code, path, f"'description' is {len(description)} characters; the limit is {DESCRIPTION_MAX}")

    def check_agents(self) -> None:
        for relative in self.agents:
            path = self.root / relative
            text = self.read(path)
            if text is None:
                continue
            self.check_identity("AGT", path, text, path.stem)
            self.require_title("AGT", path, text)
            self.require_sections("AGT", path, text, AGENT_SECTIONS)
            self.check_length(path, text, "agent")

    def check_prompts(self) -> None:
        for relative in self.prompts:
            path = self.root / relative
            text = self.read(path)
            if text is None:
                continue
            self.require_title("PRM", path, text)
            self.require_sections("PRM", path, text, PROMPT_SECTIONS)
            self.check_length(path, text, "prompt")

    def check_skills(self) -> None:
        for relative in self.skills:
            folder = self.root / relative
            if not folder.is_dir():
                continue
            path = folder / "SKILL.md"
            text = self.read(path)
            if text is None:
                self.error("SKL", folder, "a skill is a folder with a SKILL.md file in it")
                continue
            self.check_identity("SKL", path, text, folder.name)
            self.require_title("SKL", path, text)
            self.check_length(path, text, "skill")
            for document in sorted(folder.rglob("*.md")):
                body = self.read(document)
                if body is None or _skipped(document.relative_to(folder)):
                    continue
                for number, target in link_targets(body):
                    resolved, _ = self.resolve_target(document, target)
                    if resolved is not None and folder.resolve() not in (resolved, *resolved.parents):
                        self.error("SKL", document, f"link leaves the skill folder ({target}); a skill is copied to other places, so name repository files by path in `code` instead", number)
                for number, line in prose_lines(body):
                    for span in code_spans(line):
                        if re.fullmatch(r"scripts/[\w./\-]+", span) and not (folder / span).exists():
                            self.error("SKL", document, f"mentions {span}, which is not in this skill", number)

    # -- ADP: assistant adapters and mirrored copies --------------------------

    def check_adapters(self) -> None:
        for name, settings in self.assistants.items():
            if not settings.get("enabled"):
                continue
            adapter = settings.get("adapter")
            if not isinstance(adapter, str):
                continue
            path = self.root / adapter
            text = self.read(path)
            if text is None:
                self.error("ADP", adapter, f"adapter for '{name}' is missing")
                continue
            if self.entry_point not in text:
                self.error("ADP", path, f"must point the assistant at {self.entry_point}")
            # The first rule file holds how an assistant must behave. The
            # entry point says when to read the others.
            if self.rules and self.rules[0][0] not in text:
                self.error("ADP", path, f"must load {self.rules[0][0]}, the rules that always apply")
            for number, line in prose_lines(text):
                match = _IMPORT_RE.match(line)
                if match and not (path.parent / match.group(1)).is_file():
                    self.error("ADP", path, f"imports {match.group(1)}, which does not exist", number)

        expected: set[Path] = set()
        for source, copy in mirror_pairs(self.root, self.config):
            expected.add(copy)
            if not copy.is_file():
                self.error("ADP", copy, f"copy of {self._rel(source)} is missing; run: python3 .skills/scripts/sync.py")
            elif copy.read_bytes() != source.read_bytes():
                self.error("ADP", copy, f"differs from {self._rel(source)}; edit the original, then run: python3 .skills/scripts/sync.py")
        for folder in mirrored_skill_dirs(self.root, self.config):
            for path in sorted(folder.rglob("*")):
                if path.is_file() and not _skipped(path.relative_to(folder)) and path not in expected:
                    self.error("ADP", path, "not in the original skill; delete it or run: python3 .skills/scripts/sync.py")
        mirrored_names = {Path(relative).name for relative in self.skills}
        for settings in self.assistants.values():
            skills_dir = settings.get("skills_dir")
            if not settings.get("enabled") or not isinstance(skills_dir, str):
                continue
            base = self.root / skills_dir
            if base.is_dir():
                for folder in sorted(base.iterdir()):
                    if folder.is_dir() and folder.name not in mirrored_names and (folder / "SKILL.md").is_file():
                        self.warn("ADP", folder, f"skill is not in {SKILLS_DIR}; move it there and register it, or delete it")

            agents_dir = settings.get("agents_dir")
            if isinstance(agents_dir, str) and (self.root / agents_dir).is_dir():
                for path in sorted((self.root / agents_dir).glob("*.md")):
                    if path.name not in {Path(relative).name for relative in self.agents}:
                        self.warn("ADP", path, f"agent is not in {AGENTS_DIR}; move it there and register it, or delete it")

    # -- ADR ------------------------------------------------------------------

    def check_adrs(self) -> None:
        base = self.root / ADR_DIR
        if not base.is_dir():
            self.error("ADR", ADR_DIR, "the decision-record folder is missing")
            return
        index_path = base / "README.md"
        template_path = base / "template.md"
        index = self.read(index_path)
        template = self.read(template_path)
        if index is None:
            self.error("ADR", index_path, "the index of decision records is missing")
        if template is None:
            self.error("ADR", template_path, "the decision-record template is missing")
        wanted = [title for _, _, title in headings(template, level=2)] if template else []

        records: dict[int, tuple[Path, str]] = {}
        for path in sorted(base.glob("*.md")):
            if path.name in ("README.md", "template.md"):
                continue
            match = ADR_FILE_RE.match(path.name)
            if not match:
                self.error("ADR", path, "decision records are named NNNN-short-title.md (four digits, lowercase, hyphens)")
                continue
            number = int(match.group(1))
            if number in records:
                self.error("ADR", path, f"number {number:04d} is already used by {records[number][0].name}")
                continue
            text = self.read(path) or ""
            status = self.check_adr(path, text, number, wanted)
            records[number] = (path, status)
        if index is None:
            return
        linked = self.linked_paths(index_path, index)
        rows = {}
        for line in index.splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            found = re.search(r"\]\((\d{4})-[^)]*\)", cells[0]) if line.lstrip().startswith("|") and cells else None
            if found:
                rows[int(found.group(1))] = cells[-1]
        for number, (path, status) in sorted(records.items()):
            if path.resolve() not in linked:
                self.error("ADR", index_path, f"does not list {path.name}")
            elif status and number in rows and not rows[number].startswith(status):
                self.error("ADR", index_path, f"says {path.name} is '{rows[number]}' but the record says '{status}'")

    def check_adr(self, path: Path, text: str, number: int, wanted: list[str]) -> str:
        title = next((line for _, line in prose_lines(text) if line.startswith("# ")), "")
        match = ADR_TITLE_RE.match(title)
        if not match:
            self.error("ADR", path, f"the title line must read '# {number:04d}. Title'")
        elif int(match.group(1)) != number:
            self.error("ADR", path, f"the title says {match.group(1)} but the file name says {number:04d}")
        status = ""
        status_line = re.search(r"^- Status:\s*(.+?)\s*$", text, re.MULTILINE)
        if not status_line or not status_line.group(1).startswith(ADR_STATUSES):
            self.error("ADR", path, "needs a line '- Status: ' followed by one of: " + ", ".join(ADR_STATUSES))
        else:
            status = next(word for word in ADR_STATUSES if status_line.group(1).startswith(word))
            if status == "Superseded" and not re.search(r"\]\(\d{4}-[^)]+\.md\)", status_line.group(1)):
                self.error("ADR", path, "a superseded record links to the record that replaced it")
        date_line = re.search(r"^- Date:\s*(\S+)\s*$", text, re.MULTILINE)
        if not date_line or not _is_date(date_line.group(1)):
            self.error("ADR", path, "needs a line '- Date: YYYY-MM-DD'")
        self.require_sections("ADR", path, text, wanted)
        return status

    # -- HND: handoffs ----------------------------------------------------------

    def check_handoffs(self) -> None:
        base = self.root / HANDOFFS_DIR
        template_path = base / "template.md"
        template = self.read(template_path)
        if template is None:
            self.error("HND", template_path, "the handoff template is missing")
            return
        wanted = [title for _, _, title in headings(template, level=2)]
        for path in sorted(base.glob("*.md")):
            if path.name in ("README.md", "template.md"):
                continue
            match = HANDOFF_FILE_RE.match(path.name)
            if not match or not _is_date(match.group(1)):
                self.error("HND", path, "handoffs are named YYYY-MM-DD-short-title.md")
                continue
            self.require_sections("HND", path, self.read(path) or "", wanted)

    # -- CHG: changelog -----------------------------------------------------------

    def check_changelog(self) -> None:
        if self.changelog_format == "none":
            return
        path = self.root / "CHANGELOG.md"
        text = self.read(path)
        if text is None:
            self.error("CHG", "CHANGELOG.md", "missing")
            return
        seen_unreleased = False
        for number, line in prose_lines(text):
            if not line.startswith("## "):
                continue
            if line.strip() == "## [Unreleased]":
                seen_unreleased = True
                continue
            release = CHANGELOG_RELEASE_RE.match(line)
            if not release or not _is_date(release.group(2)):
                self.error("CHG", path, "release headings read '## [1.2.3] - YYYY-MM-DD'", number)
        if not seen_unreleased:
            self.error("CHG", path, "needs a '## [Unreleased]' section at the top for changes not yet released")

    # -- CMD / PRT ------------------------------------------------------------------

    def check_commands(self) -> None:
        if not self.gates:
            self.error("CMD", CONFIG_PATH, "'gates' is empty; name at least one command that must pass before a change is submitted")
        for name in self.gates:
            if name not in self.commands:
                self.error("CMD", CONFIG_PATH, f"gate '{name}' is not defined under 'commands'")
            elif not self.commands[name].strip():
                self.error("CMD", CONFIG_PATH, f"gate '{name}' has an empty command; fill it in or remove the gate")

    def check_protected(self) -> None:
        if self.mode != "adopted":
            return
        for entry in self.protected:
            relative = entry["path"]
            if leaves_repository(relative):
                self.error("PRT", CONFIG_PATH, f"protected path must stay inside the repository: {relative}")
            elif any(ch in relative for ch in "*?["):
                if not list(self.root.glob(relative)):
                    self.error("PRT", CONFIG_PATH, f"protected path matches nothing: {relative}")
            elif not (self.root / relative).exists():
                self.error("PRT", CONFIG_PATH, f"protected path does not exist: {relative}")

    # -- PLH / EXM / TDO: adoption markers ---------------------------------------------

    def check_markers(self) -> None:
        used: set[str] = set()
        for path in self.managed_files():
            if path.suffix == ".py":
                continue
            text = self.read(path)
            if text is None:
                continue
            open_since = 0
            for number, line in enumerate(text.splitlines(), 1):
                if ALLOW_MARKER in line:
                    continue
                for match in PLACEHOLDER_RE.finditer(line):
                    name = match.group(1)
                    used.add(name)
                    if self.mode == "adopted":
                        self.error("PLH", path, f"placeholder {match.group(0)} was never filled in", number)
                    elif name not in self.placeholders:
                        self.error("PLH", path, f"placeholder {match.group(0)} is not declared under scaffold.placeholders", number)
                if EXAMPLE_MARKER in line:
                    if EXAMPLE_MARKER + ":end" in line:
                        if not open_since:
                            self.error("EXM", path, "example block is closed but was never opened", number)
                        open_since = 0
                        continue
                    if EXAMPLE_MARKER + ":start" in line:
                        if open_since:
                            self.error("EXM", path, f"example block opened inside the one from line {open_since}", number)
                        open_since = number
                    if self.mode == "adopted":
                        self.error("EXM", path, "scaffold example still in place: replace it with this project's real content or delete it, then remove the marker", number)
                if TODO_RE.search(line):
                    self.warn("TDO", path, "TODO(owner): waiting for the owner's answer", number)
            if open_since:
                self.error("EXM", path, "example block is never closed", open_since)
        if self.mode == "template":
            for name in self.placeholders:
                if name not in used:
                    self.error("PLH", CONFIG_PATH, f"placeholder {name} is declared but never used")

    # -- LNK: links -----------------------------------------------------------------------

    def check_links(self) -> None:
        for path in self.managed_files():
            if path.suffix != ".md":
                continue
            text = self.read(path)
            if text is None:
                self.error("LNK", path, "not readable as UTF-8 text")
                continue
            for number, target in link_targets(text):
                if PLACEHOLDER_RE.search(target):
                    continue  # reported by PLH once adopted
                resolved, anchor = self.resolve_target(path, target)
                if resolved is None:
                    continue
                if self.root not in (resolved, *resolved.parents):
                    self.error("LNK", path, f"link points outside the repository: {target}", number)
                elif not resolved.exists():
                    self.error("LNK", path, f"link target not found: {target}", number)
                elif anchor and resolved.is_file() and resolved.suffix == ".md":
                    body = self.read(resolved)
                    if body is not None and anchor.lower() not in heading_slugs(body):
                        self.error("LNK", path, f"no heading matches the anchor in: {target}", number)

    # -- SCR: secrets -------------------------------------------------------------------------

    def check_secrets(self) -> None:
        for path in self.managed_files():
            text = self.read(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                for label, pattern in SECRET_PATTERNS:
                    if pattern.search(line):
                        self.error("SCR", path, f"looks like a real {label}; remove it, and treat it as leaked", number)
        env_example = self.root / ".env.example"
        text = self.read(env_example)
        if text is None:
            if self.credential_env_vars:
                self.error("SCR", ".env.example", "missing; it lists every environment variable NAME with an empty value")
        else:
            names = set()
            for number, line in enumerate(text.splitlines(), 1):
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                name, separator, value = stripped.partition("=")
                name = name.replace("export ", "", 1).strip()
                if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                    self.error("SCR", env_example, "each line is NAME=value, a comment or blank", number)
                    continue
                names.add(name)
                value = value.strip().strip("\"'")
                if OPAQUE_VALUE_RE.match(value):
                    self.error("SCR", env_example, f"{name} has a value that looks like a credential; leave it empty", number)
                elif URL_PASSWORD_RE.search(value) or (
                    value and CREDENTIAL_NAME_RE.search(name) and not PLACEHOLDER_VALUE_RE.search(value)
                ):
                    self.error("SCR", env_example, f"{name} holds a credential; leave its value empty", number)
            for name in self.credential_env_vars:
                if name not in names:
                    self.error("SCR", env_example, f"does not list {name}, which {CONFIG_PATH} names under api.credential_env_vars")
        for tracked in _git_tracked_env_files(self.root):
            self.error("SCR", tracked, "an environment file is committed to git; remove it from the repository and rotate what it held")


def _is_date(text: str) -> bool:
    try:
        _dt.date.fromisoformat(text)
    except ValueError:
        return False
    return len(text) == 10


def _git_tracked_env_files(root: Path) -> list[str]:
    """Environment files git tracks, or [] when git cannot say."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files"], capture_output=True, text=True, timeout=20, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if result.returncode != 0:
        return []
    return [
        name for name in result.stdout.splitlines()
        if ENV_FILE_RE.search(name) and not name.endswith(ENV_SAFE_SUFFIXES)
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the repository's agent system (.skills/, SKILLS.md, docs/).")
    parser.add_argument("--root", type=Path, help="repository root (default: found from this script's location)")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    args = parser.parse_args(argv)

    root = args.root.resolve() if args.root else find_root(Path(__file__).parent) or find_root(Path.cwd())
    if root is None or not (root / CONFIG_PATH).is_file():
        print(f"validate: no {CONFIG_PATH} found; pass --root <repository>", file=sys.stderr)
        return 2

    validator = Validator(root)
    findings = validator.run()
    errors = sum(1 for finding in findings if finding.level == "error")
    warnings = len(findings) - errors
    if args.json:
        print(json.dumps({
            "root": str(root), "mode": validator.mode, "errors": errors, "warnings": warnings,
            "findings": [asdict(finding) for finding in findings],
        }, indent=2))
    else:
        for finding in findings:
            print(finding.render())
        if findings:
            print()
        print(f"{root.name}: {errors} error(s), {warnings} warning(s) [{validator.mode} mode]")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
