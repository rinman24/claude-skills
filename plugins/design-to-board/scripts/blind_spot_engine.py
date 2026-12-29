"""What the required check can't see in a delivered map's changes (T2-D37 (2)). Pure: the Manager reads the changes."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence

from contracts import BlindSpot, ChangedFile

# An added line holding one of these, in any case, is an entry. To add a pattern, add it here and to its test.
PATTERNS = ("noqa", "#!", "importlib")

OUTSIDE = "outside the package"
UNREADABLE = "added lines not readable"

_HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)")


class BlindSpotEngine:
    def blind_spots(self, package: str, changes: Sequence[ChangedFile]) -> tuple[BlindSpot, ...]:
        """Every changed path not under `package`, both sides of a rename; every added line with a pattern, in any file;
        and every file whose added lines can't all be read."""
        return tuple(entry for change in changes for entry in _entries(package, change))


def _entries(package: str, change: ChangedFile) -> Iterator[BlindSpot]:
    for path in (change.path, change.previous_path):
        if path is not None and not path.startswith(f"{package}/"):
            yield BlindSpot(path, change.pr, OUTSIDE)
    if change.patch is None:
        yield BlindSpot(change.path, change.pr, UNREADABLE)
        return
    for number, line in _added_lines(change.patch):
        for pattern in PATTERNS:
            if pattern in line.lower():
                yield BlindSpot(change.path, change.pr, f"added line {number} has `{pattern}`")


def _added_lines(patch: str) -> Iterator[tuple[int, str]]:
    """Each added line with its number in the new file."""
    number = 0
    for line in patch.split("\n"):
        if hunk := _HUNK.match(line):
            number = int(hunk[1])
        elif line.startswith("+"):
            yield number, line[1:]
            number += 1
        elif line.startswith(" "):
            number += 1
