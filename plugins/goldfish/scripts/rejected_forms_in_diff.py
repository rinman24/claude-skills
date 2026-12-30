"""Report every rejected form in the lines a diff adds, code names included, for the Vocabulary goldfish to judge.

The comparison and the reading of `GLOSSARY-SETTLED.md` are wayfinder's (`settled_terms_check.py`, a symlink here), so a
form matches as it does at publish: whole words, last word singular or plural, and not inside a longer settled Term.
This script adds the reading of a diff:

- Only added lines are read, and the paths of added, renamed and copied files, empty and binary ones included.
- Each line is read twice: with `_` as a space, and with code names also split into words (`verticalSliceId`,
  `VerticalSlice2`). Each reading is compared with the forms read the same way, so `GitHub` is found in `github_client`
  and in `GitHubClient`. A form found either way is one hit.
- The glossary files, which list rejected forms on purpose, `LEDGER.md` files, which are history, and lock files are
  not read.

The diff must have git's `a/` and `b/` prefixes: the skill's `git diff` pins them, so a `diff.noprefix` setting can't
change what is read.

A hit is a place to look, not a finding: many rejected forms are ordinary words in another sense. A form split over two
lines is not found, and neither is one inside a name with no word breaks at all (`githubclient`).

    python3 -B rejected_forms_in_diff.py --diff diff.patch --settled GLOSSARY-SETTLED.md \
        --context "Service decomposition" [--context Wayfinder ...]

Exit 0: no hits. Exit 1: hits. Exit 2: bad input (a missing file, a file that isn't a diff, a context no row carries),
or the script couldn't run (the shared script won't load, or an unexpected error), so a crash is never read as hits.
Exit 0 and exit 1 always end the report with the line `<n> place(s) in <m> added lines`.
"""

from __future__ import annotations

import argparse
import re
import sys
import traceback
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

try:
    from settled_terms_check import (
        EXIT_BAD_INPUT,
        EXIT_FAIL,
        EXIT_PASS,
        BadInput,
        Row,
        Text,
        find_hits,
        normalize,
        read_rows,
        words,
    )
except Exception as error:  # Python's own exit code for this is 1, which means hits: never let a broken checkout say that.
    print(f"Can't load settled_terms_check.py (a symlink to wayfinder's script) beside this script: {error!r}", file=sys.stderr)
    sys.exit(2)

HUNK = re.compile(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
SKIPPED_NAMES = ("GLOSSARY.md", "GLOSSARY-MAP.md", "GLOSSARY-SETTLED.md", "LEDGER.md", "package-lock.json", "pnpm-lock.yaml")
SHOWN_CHARACTERS = 160


@dataclass(frozen=True)
class AddedLine:
    """One added line. Line 0 is the path itself, of a file the diff adds, renames or copies."""

    path: str
    number: int
    written: str


@dataclass(frozen=True)
class Place:
    context: str
    form: str
    term: str
    status: str
    line: AddedLine


def _path(field: str, prefix: str = "") -> str:
    """A path as a diff header writes it: maybe quoted with C escapes, maybe tab-ended, and with `prefix` (`b/`) taken
    off. `rename to` and `copy to` paths carry no prefix, so a path that starts `b/` there keeps it."""
    field = field.split("\t")[0] if not field.startswith('"') else field.rstrip("\t")
    if field.startswith('"') and field.endswith('"'):
        field = field[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape")
        field = field.encode("latin-1", "replace").decode("utf-8", "replace")
    return field[len(prefix) :] if prefix and field.startswith(prefix) else field


def _header_path(rest: str) -> str | None:
    """The path in `diff --git a/<path> b/<path>` when both halves name the same path, as they do for a new file. The
    halves are split in the middle, not at ` b/`, which a path can hold. Halves with no `a/` and `b/` (`diff.noprefix`)
    are read as they are."""
    middle = (len(rest) - 1) // 2
    old, new = _path(rest[:middle]), _path(rest[middle + 1 :])
    if rest[middle : middle + 1] != " ":
        return None
    if old.startswith("a/") and new.startswith("b/") and old[2:] == new[2:]:
        return new[2:]
    return new if old == new else None


def _skipped(path: str) -> bool:
    name = PurePosixPath(path).name
    return name in SKIPPED_NAMES or name.endswith(".lock")


def added_lines(diff: str) -> Iterator[AddedLine]:
    """Every added line of a unified diff, and the path of each added, renamed or copied file. Lines inside a hunk are
    counted, so an added line that looks like a header (`++ b/x`) stays a line.

    A file's path is decided once per file section (from one `diff --git` to the next): `rename to` or `copy to`, else
    the `+++` line, else the `diff --git` header, which is all an empty or binary new file has. It is given before the
    section's first hunk, or when the section ends."""
    path = ""
    header: str | None = None
    moved: str | None = None
    path_due = False
    number = old_left = new_left = 0

    def path_line() -> Iterator[AddedLine]:
        nonlocal path_due
        added = moved or path or header
        if path_due and added and not _skipped(added):
            yield AddedLine(path=added, number=0, written=added)
        path_due = False

    for line in diff.split("\n"):
        if old_left > 0 or new_left > 0:
            if line.startswith("+"):
                if not _skipped(path):
                    yield AddedLine(path=path, number=number, written=line[1:].rstrip("\r"))
                number += 1
                new_left -= 1
            elif line.startswith("-"):
                old_left -= 1
            elif not line.startswith("\\"):
                number += 1
                old_left -= 1
                new_left -= 1
            continue
        hunk = HUNK.match(line)
        if hunk:
            yield from path_line()
            old_left = int(hunk[1] or 1)
            number = int(hunk[2])
            new_left = int(hunk[3] or 1)
        elif line.startswith("diff --git "):
            yield from path_line()
            header = _header_path(line[len("diff --git ") :])
            path, moved = "", None
        elif line.startswith("new file mode"):
            path_due = True
        elif line.startswith(("rename to ", "copy to ")):
            moved = _path(line.split(" ", 2)[2])  # never prefixed
            path_due = True
        elif line.startswith("+++ "):
            path = _path(line[len("+++ ") :], prefix="b/")
    yield from path_line()


def find_places(context: str, rows: list[Row], lines: list[AddedLine]) -> list[Place]:
    """Each line with `_` as a space, read as it is and with code names split into words (`words`), each reading
    compared with the forms read the same way."""
    places = []
    for line in lines:
        spaced = line.written.replace("_", " ")
        found = find_hits(rows, [Text(written=line.written, read=normalize(spaced))])
        found += find_hits(rows, [Text(written=line.written, read=words(spaced))], read=words)
        hits = dict.fromkeys(found)
        places += [Place(context=context, form=h.form, term=h.term, status=h.status, line=line) for h in hits]
    return places


def report(rows_read: dict[str, int], line_count: int, places: list[Place]) -> list[str]:
    """The places, grouped by rejected form, so a reader can judge one word's uses together."""
    lines = [f"Context: {context} ({count} settled or reopened rows read)" for context, count in rows_read.items()]
    groups: dict[tuple[str, str, str, str], list[AddedLine]] = {}
    for place in places:
        groups.setdefault((place.context, place.status, place.form, place.term), []).append(place.line)
    for (context, status, form, term), found in groups.items():
        label = f"rejected-form(→ {term})" if status == "settled" else f"reopened({term})"
        lines += ["", f'{label}: "{form}" [{context}], {len(found)} place(s)']
        for line in found:
            where = f"{line.path}:{line.number}" if line.number else f"{line.path} (path)"
            text = line.written.strip()
            shown = text if len(text) <= SHOWN_CHARACTERS else f"{text[:SHOWN_CHARACTERS]}…"
            lines.append(f"  {where}: {shown}")
    lines += ["", f"{len(places)} place(s) in {line_count} added lines"]
    return lines


def run(diff_path: Path, settled_path: Path, contexts: list[str]) -> tuple[list[str], int]:
    try:
        # Bytes, not read_text: its universal newlines would split a line at a lone `\r` and throw off the hunk counts.
        diff = diff_path.read_bytes().decode("utf-8", "replace")
        settled = settled_path.read_text(encoding="utf-8")
        rows = {context: read_rows(settled, context) for context in contexts}
    except (OSError, BadInput) as error:
        return [f"Can't compare {diff_path} with {settled_path}: {error}"], EXIT_BAD_INPUT
    if diff.strip() and not re.search(r"^(diff --git |\+\+\+ )", diff, re.MULTILINE):
        return [f"{diff_path} isn't a unified diff"], EXIT_BAD_INPUT
    lines = list(added_lines(diff))
    places = [place for context in contexts for place in find_places(context, rows[context], lines)]
    counts = {context: len(rows[context]) for context in contexts}
    return report(counts, sum(1 for line in lines if line.number), places), EXIT_FAIL if places else EXIT_PASS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rejected forms in the lines a diff adds.")
    parser.add_argument("--diff", required=True, type=Path, help="a unified diff, as git diff writes it")
    parser.add_argument("--settled", required=True, type=Path, help="path to GLOSSARY-SETTLED.md")
    parser.add_argument("--context", required=True, action="append", help="a context in that file (repeatable)")
    args = parser.parse_args(argv)
    try:
        lines, code = run(args.diff, args.settled, list(dict.fromkeys(args.context)))
    except Exception:  # an exit code of 1 would read as hits
        traceback.print_exc()
        return EXIT_BAD_INPUT
    print("\n".join(lines), file=sys.stdout if code != EXIT_BAD_INPUT else sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
