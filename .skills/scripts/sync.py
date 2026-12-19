#!/usr/bin/env python3
"""Copy the skills and agents under .skills/ to where each assistant looks.

Assistants discover skills and agents only in their own folders (.claude/,
.agents/, ...). The originals live under .skills/; this script writes the
copies that .skills/config.yaml asks for under `assistants`.

    python3 .skills/scripts/sync.py            # write the copies
    python3 .skills/scripts/sync.py --check    # report differences, change nothing
    python3 .skills/scripts/sync.py --force    # also replace files it did not write

Edit the originals only. A file is replaced or deleted only when it is known to
be a copy: it matches what this script last wrote, or the original as last
committed. Anything else may be someone's own work, so the script stops before
changing anything and names it. It never writes outside the repository.

Exit status: 0 in sync (or made so), 1 out of sync with --check, 2 could not run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate import (  # noqa: E402
    CONFIG_PATH,
    YamlError,
    _skipped,
    find_root,
    load_config,
    mirror_pairs,
    mirrored_skill_dirs,
    unsafe_destination,
)

# Kept inside .git, so it is never committed and belongs to this clone only.
RECORD_NAME = "skills-sync.json"


def _git(root: Path, *args: str) -> bytes | None:
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=20, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _record_file(root: Path) -> Path | None:
    found = _git(root, "rev-parse", "--git-path", RECORD_NAME)
    return root / found.decode().strip() if found else None


def _read_record(root: Path) -> dict[str, str]:
    path = _record_file(root)
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def remember(root: Path, config: dict[str, Any]) -> None:
    """Record every copy that matches its original, so a later run knows it is a copy."""
    path = _record_file(root)
    if path is None:
        return
    record = {
        copy.relative_to(root).as_posix(): _digest(source.read_bytes())
        for source, copy in mirror_pairs(root, config)
        if copy.is_file() and copy.read_bytes() == source.read_bytes()
    }
    try:
        path.write_text(json.dumps(record, indent=1, sort_keys=True), encoding="utf-8")
    except OSError:
        pass  # the record only saves a --force later; the copies themselves are written


def _is_our_copy(root: Path, copy: Path, original: Path, record: dict[str, str]) -> bool:
    content = copy.read_bytes()
    if record.get(copy.relative_to(root).as_posix()) == _digest(content):
        return True
    return _git(root, "show", f"HEAD:./{original.relative_to(root).as_posix()}") == content


def plan(root: Path) -> tuple[list[tuple[Path, Path]], list[Path]]:
    """What sync would do: (source, copy) pairs to write and stale copies to delete."""
    config = load_config(root)
    pairs = mirror_pairs(root, config)
    expected = {copy for _, copy in pairs}
    to_write = [(source, copy) for source, copy in pairs if not copy.is_file() or copy.read_bytes() != source.read_bytes()]
    stale = [
        path
        for folder in mirrored_skill_dirs(root, config)
        for path in sorted(folder.rglob("*"))
        if path.is_file() and not _skipped(path.relative_to(folder)) and path not in expected
    ]
    return to_write, stale


def not_ours(root: Path, to_write: list[tuple[Path, Path]], stale: list[Path]) -> list[Path]:
    """Files the plan would replace or delete that are not known to be copies."""
    record = _read_record(root)
    sources = {Path(path).name: root / path for path in load_config(root)["registry"]["skills"] or []} if stale else {}
    foreign = [copy for source, copy in to_write if copy.is_file() and not _is_our_copy(root, copy, source, record)]
    for path in stale:
        folder = next(parent for parent in path.parents if parent.name in sources and not parent.is_relative_to(root / ".skills"))
        if not _is_our_copy(root, path, sources[folder.name] / path.relative_to(folder), record):
            foreign.append(path)
    return foreign


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Copy skills and agents to each assistant's folder.")
    parser.add_argument("--root", type=Path, help="repository root (default: found from this script's location)")
    parser.add_argument("--check", action="store_true", help="report what is out of date without changing anything")
    parser.add_argument("--force", action="store_true", help="replace or delete files that are not known to be copies")
    args = parser.parse_args(argv)

    root = args.root.resolve() if args.root else find_root(Path(__file__).parent) or find_root(Path.cwd())
    if root is None or not (root / CONFIG_PATH).is_file():
        print(f"sync: no {CONFIG_PATH} found; pass --root <repository>", file=sys.stderr)
        return 2
    try:
        config = load_config(root)
        outside = [
            (copy, reason) for _, copy in mirror_pairs(root, config) if (reason := unsafe_destination(root, copy))
        ]
        if not outside:
            to_write, stale = plan(root)
            outside = [(path, reason) for path in stale if (reason := unsafe_destination(root, path))]
    except (OSError, YamlError) as exc:
        print(f"sync: cannot read the skills system: {exc}", file=sys.stderr)
        return 2
    if outside:
        for path, reason in outside:
            print(f"sync: will not touch {path}: {reason}", file=sys.stderr)
        print("sync: nothing was changed", file=sys.stderr)
        return 2

    if not args.check and not args.force:
        foreign = not_ours(root, to_write, stale)
        if foreign:
            for path in foreign:
                print(f"sync: {path.relative_to(root)} is not a copy this script wrote", file=sys.stderr)
            print(
                "sync: nothing was changed. Move what you want to keep into .skills/ (and register it) or give it\n"
                "another name, then run this again. To replace these files instead, add --force.",
                file=sys.stderr,
            )
            return 2

    try:
        for source, copy in to_write:
            print(f"{'would write' if args.check else 'write'}  {copy.relative_to(root)}  <-  {source.relative_to(root)}")
            if not args.check:
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, copy)
                shutil.copymode(source, copy)
        for path in stale:
            print(f"{'would delete' if args.check else 'delete'}  {path.relative_to(root)}")
            if not args.check:
                path.unlink()
        if not args.check:
            remember(root, config)
    except OSError as exc:
        print(f"sync: stopped: {exc}. Fix the cause and run it again.", file=sys.stderr)
        return 2

    changes = len(to_write) + len(stale)
    if args.check and changes:
        print(f"\n{changes} file(s) out of date. Run: python3 .skills/scripts/sync.py")
        return 1
    print("in sync" if not changes else f"{changes} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
