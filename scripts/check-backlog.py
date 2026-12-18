#!/usr/bin/env python3
"""Mechanical invariants for Memory Bank backlog files.

A project can keep its backlog in the default single file
(memory-bank/backlog.md), or split it into memory-bank/backlog/*.md files
with memory-bank/backlog.md as an index. The checker validates all of them.

    scripts/check-backlog.py ~/projects/ster-hotels
    scripts/check-backlog.py --quiet ~/projects/profmed   # exit code only, for CI

Exit 0 = clean, 1 = violations found, 2 = usage/IO error.

Reports only what the files themselves prove. It does not edit anything: moving
an entry into closed history needs the full record merged, which is a judgement
call for ARCHIVE.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Top-level entries only: a nested "- **ID**" inside another item is a cross-reference,
# not a second record. Queue sections legitimately reference IDs owned elsewhere.
# One record may close several items: "TD-169 + TD-171", "TD-141/TD-142", "TD-151 / TD-208".
ENTRY = re.compile(r"^- \*\*([A-Z]{1,6}-\d+(?:\s*[+/]\s*[A-Z]{1,6}-\d+)*)\*\*(.*)$")
ID = re.compile(r"[A-Z]{1,6}-\d+")
SECTION = re.compile(r"^## (.+)$")
# A completion marker, not any mention of the words. Three traps found on real data:
#   "_Closed: TD-051_" in a discovery footer is provenance, not a status;
#   "was not done (authenticating is out of scope)" is the opposite of done;
#   "Partially done" / "Word-часть ✅ исправлена … PDF-часть = FI-…" is still open work.
# So: require a ✅ or an explicit Done(…) status, then reject negation and partials.
DONE_MARK = re.compile(r"✅|resolved-as-stale|\bDone\s*\(|\*\*Done\*\*|—\s*Done\b", re.I)
NOT_DONE = re.compile(
    r"not\s+done|wasn't\s+done|still\s+pending|partially\s+done|partial\b|"
    r"не\s+завершён|частично|остаётся|ещё\s+не|pending\b",
    re.I,
)
# A pointer sends the reader elsewhere instead of carrying the body: either ## Closed
# or the task's own archive file. Both are legitimate resting places for the record.
POINTER = re.compile(r"(see|см\.?)\s*`?(?:##\s*Closed|(?:\.\./)*archive/[^`\s]+\.md)", re.I)
# Archive links are relative to memory-bank/ in the single-file layout, or usually
# ../archive/... in a split file. Resolve both forms below.
ARCHIVE_PTR = re.compile(r"see\s*`([^`\s]*archive/[^`]+\.md)`", re.I)


def parse(text: str) -> tuple[dict[str, list[tuple[str, int, str]]], dict[str, int]]:
    """Return {section: [(id, line_no, whole_entry_block)]} and section start lines.

    The block runs to the next top-level entry or section heading, because a marker or
    a pointer often sits several lines below the ID — reading only the first line both
    misses done items and misreads wrapped pointers as missing ones.
    """
    sections: dict[str, list[tuple[str, int, str]]] = {}
    starts: dict[str, int] = {}
    current = "(before first section)"
    sections[current] = []
    pending: tuple[str, int, list[str]] | None = None
    bucket = sections[current]

    def flush() -> None:
        nonlocal pending
        if pending is not None:
            ident, line, body = pending
            text = "\n".join(body)
            # "TD-169 + TD-171" is one record closing both items.
            for one in ID.findall(ident):
                bucket.append((one, line, text))
            pending = None

    for n, line in enumerate(text.splitlines(), 1):
        heading = SECTION.match(line)
        if heading:
            flush()
            current = heading.group(1).strip()
            sections.setdefault(current, [])
            bucket = sections[current]
            starts[current] = n
            continue
        entry = ENTRY.match(line)
        if entry:
            flush()
            pending = (entry.group(1), n, [entry.group(2)])  # IDs split at flush
            continue
        if pending is not None:
            pending[2].append(line)
    flush()
    return sections, starts


def is_closed_section(name: str) -> bool:
    return name.strip().lower().startswith("closed")


def is_done(block: str) -> bool:
    """True only for a finished record.

    The marker must appear in the entry's own status clause — the text before the first
    blank line or metadata footer — not anywhere in the body: an open item may quote
    "TD-NNN — ✅" as an example, or say a sibling task is still pending.
    """
    lines = block.strip().splitlines()
    if not lines:
        return False
    head = lines[0]
    # A quoted example (`TD-NNN — ✅`) is not this entry's status.
    stripped = re.sub(r"`[^`]*`", "", head)
    if not DONE_MARK.search(stripped):
        return False
    return not NOT_DONE.search(stripped)


def backlog_files(project: Path) -> list[Path]:
    """Return the single backlog file or every file of the split backlog.

    Single-file projects keep memory-bank/backlog.md with no backlog/ directory.
    Large projects use memory-bank/backlog/*.md (open streams plus closed history)
    and keep memory-bank/backlog.md as a small index.
    """
    memory_bank = project / "memory-bank"
    files: list[Path] = []
    index = memory_bank / "backlog.md"
    if index.is_file():
        files.append(index)
    split_dir = memory_bank / "backlog"
    if split_dir.is_dir():
        files.extend(sorted(p for p in split_dir.rglob("*.md") if p.is_file()))
    if not files:
        raise FileNotFoundError(memory_bank / "backlog.md")
    return files


def check_files(files: list[Path], memory_bank: Path) -> list[str]:
    problems: list[str] = []
    records: list[tuple[Path, str, str, int, str]] = []
    closed_ids: set[str] = set()

    for path in files:
        text = path.read_text(encoding="utf-8")
        sections, starts = parse(text)
        lines = text.splitlines()
        is_closed_file = path.name.lower() == "closed.md"
        if is_closed_file:
            closed_ids.update(ID.findall(text))
            # A closed history file is never an open-work record, even if a heading
            # was omitted; its content is still scanned for IDs above.
            continue
        for name, start in starts.items():
            if not is_closed_section(name):
                continue
            end = min((s for s in starts.values() if s > start), default=len(lines) + 1)
            closed_ids.update(ID.findall("\n".join(lines[start - 1 : end - 1])))
        for name, entries in sections.items():
            if is_closed_section(name):
                continue
            for ident, line, block in entries:
                records.append((path, name, ident, line, block))

    seen_open: dict[tuple[str, str], tuple[Path, int, str]] = {}
    for path, name, ident, line, block in records:
        key = (name, ident)
        if key in seen_open:
            first_path, first_line, first_section = seen_open[key]
            problems.append(
                f"{path}:{line}: {ident} has a second open record in '{name}' "
                f"(first at {first_path}:{first_line} in '{first_section}')."
            )
            continue
        seen_open[key] = (path, line, name)
        if not is_done(block):
            continue
        # What matters is pointer-vs-body, not the section's name: a grouped bug
        # list keeps pointers just like a phased queue does.
        if POINTER.search(block):
            arch = ARCHIVE_PTR.search(block)
            if arch:
                rel = arch.group(1)
                if not ((path.parent / rel).is_file() or (memory_bank / rel).is_file()):
                    problems.append(
                        f"{path}:{line}: {ident} points at {rel}, which does not exist."
                    )
            elif ident not in closed_ids:
                problems.append(
                    f"{path}:{line}: {ident} points at ## Closed but has no record "
                    f"there — the pointer is broken."
                )
            continue
        if ident in closed_ids:
            problems.append(
                f"{path}:{line}: {ident} is closed and recorded in ## Closed, but this "
                f"entry under '{name}' still carries the body — reduce it to a pointer."
            )
        else:
            problems.append(
                f"{path}:{line}: {ident} marked done under '{name}' with no record in "
                f"## Closed — move the full record there, then leave a pointer or delete it."
            )

    return problems


def check(path: Path) -> list[str]:
    """Compatibility wrapper for checking one explicit backlog file."""
    return check_files([path], path.parent)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projects", nargs="+", help="project roots containing memory-bank/backlog.md or backlog/")
    ap.add_argument("--quiet", action="store_true", help="print nothing; rely on the exit code")
    args = ap.parse_args()

    total = 0
    for root in args.projects:
        project = Path(root).expanduser()
        memory_bank = project / "memory-bank"
        try:
            files = backlog_files(project)
            problems = check_files(files, memory_bank)
        except (OSError, FileNotFoundError) as exc:
            print(f"!! {exc}: not found", file=sys.stderr)
            return 2
        total += len(problems)
        if not args.quiet:
            print(f"== {project.name}: {len(problems)} violation(s)")
            for p in problems:
                print(f"   {p}")

    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
