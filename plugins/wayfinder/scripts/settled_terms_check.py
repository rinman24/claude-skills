"""Check 4's comparison (DESIGN-FORMAT, "From the map"; T2-D25): given a context the model chose, the
`GLOSSARY-SETTLED.md` rows of that context and the texts to check, report every `rejected-form(→ term)` hit and every
collision in the vocabulary. Hyphens read as spaces and case is ignored, in the settled forms and in the texts.

Rows are read as domain-modeling's Lookup reads them: only `settled` and `reopened` rows. A hit on a `settled` row's
Rejected form fails; a hit on a `reopened` row's is reported as `reopened` and passes (the question is open). Choosing
the context stays with the model.

    python3 -B settled_terms_check.py --context "Service decomposition" --settled GLOSSARY-SETTLED.md TEXT [TEXT ...]

With no TEXT, the texts are read from stdin, one per line. Exit 0: pass. Exit 1: a hit or a collision. Exit 2: bad
input (no settled table, an unknown column layout, a missing file).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_BAD_INPUT = 2

HEADER = ("Term", "Rejected", "Context", "Ruling", "Status", "Settled", "Ref")
READ_STATUSES = ("settled", "reopened")


class BadInput(Exception):
    """The settled file can't be read as SETTLED-FORMAT describes it."""


@dataclass(frozen=True)
class Row:
    terms: tuple[str, ...]
    rejected: tuple[str, ...]
    status: str


@dataclass(frozen=True)
class Hit:
    form: str
    term: str
    text: str
    status: str


@dataclass(frozen=True)
class Collision:
    first: str
    second: str
    reading: str


def normalize(text: str) -> str:
    """Read every hyphen as a space, ignore case, and collapse runs of whitespace."""
    return " ".join(text.replace("-", " ").casefold().split())


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _forms(cell: str) -> tuple[str, ...]:
    return tuple(form.strip() for form in cell.split(",") if form.strip())


def read_rows(settled_text: str, context: str) -> list[Row]:
    """The `settled` and `reopened` rows of `context` (case-insensitive), in file order."""
    lines = settled_text.splitlines()
    start = next((i for i, line in enumerate(lines) if tuple(_cells(line)) == HEADER), None)
    if start is None:
        raise BadInput(f"no settled table with the header | {' | '.join(HEADER)} |")
    rows = []
    for line in lines[start + 2 :]:
        if not line.lstrip().startswith("|"):
            break
        cells = _cells(line)
        if len(cells) != len(HEADER):
            raise BadInput(f"a row has {len(cells)} cells, not {len(HEADER)}: {line.strip()}")
        term, rejected, row_context, _ruling, status = cells[:5]
        if row_context.casefold() == context.casefold() and status in READ_STATUSES:
            rows.append(Row(terms=_forms(term), rejected=_forms(rejected), status=status))
    return rows


def _contains(text: str, form: str) -> bool:
    """`form` occurs in `text` as whole words; both are already normalized."""
    return re.search(rf"(?<![a-z0-9]){re.escape(form)}(?![a-z0-9])", text) is not None


def find_hits(rows: list[Row], texts: list[str]) -> list[Hit]:
    """Each Rejected form that occurs in a text, with the row's Term and status."""
    hits = []
    for text in texts:
        read = normalize(text)
        for row in rows:
            for form in row.rejected:
                if _contains(read, normalize(form)):
                    hits.append(Hit(form=form, term=", ".join(row.terms), text=text, status=row.status))
    return hits


def find_collisions(rows: list[Row]) -> list[Collision]:
    """Two different Terms that read the same, or a Term that reads as a Rejected form (its own row's or another's)."""
    terms: dict[str, str] = {}
    collisions = []
    for row in rows:
        for term in row.terms:
            reading = normalize(term)
            seen = terms.setdefault(reading, term)
            if seen.casefold() != term.casefold():
                collisions.append(Collision(first=seen, second=term, reading=reading))
    for row in rows:
        for form in row.rejected:
            reading = normalize(form)
            if reading in terms:
                collisions.append(Collision(first=terms[reading], second=f"{form} (rejected)", reading=reading))
    return collisions


def report(context: str, rows: list[Row], hits: list[Hit], collisions: list[Collision]) -> tuple[list[str], int]:
    lines = [f"Context: {context} ({len(rows)} settled or reopened rows read)"]
    if not rows:
        lines.append("No settled or reopened row in this context: no row applies.")
    failing = [hit for hit in hits if hit.status == "settled"]
    for hit in hits:
        label = f"rejected-form(→ {hit.term})" if hit.status == "settled" else f"reopened({hit.term})"
        lines.append(f'{label}: "{hit.form}" in "{hit.text}"')
    for collision in collisions:
        lines.append(f'collision: "{collision.first}" and "{collision.second}" both read "{collision.reading}"')
    failed = bool(failing or collisions)
    lines.append(f"Check 4: {'fail' if failed else 'pass'} ({len(failing)} hits, {len(collisions)} collisions)")
    return lines, EXIT_FAIL if failed else EXIT_PASS


def run(context: str, settled_path: Path, texts: list[str]) -> tuple[list[str], int]:
    try:
        rows = read_rows(settled_path.read_text(encoding="utf-8"), context)
    except (OSError, BadInput) as error:
        return [f"Check 4 can't read {settled_path}: {error}"], EXIT_BAD_INPUT
    return report(context, rows, find_hits(rows, texts), find_collisions(rows))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check 4's comparison against GLOSSARY-SETTLED.md.")
    parser.add_argument("--context", required=True, help="the GLOSSARY-MAP.md context the model chose")
    parser.add_argument("--settled", required=True, type=Path, help="path to GLOSSARY-SETTLED.md")
    parser.add_argument("texts", nargs="*", help="increment names, behaviours, operations and Engine names")
    args = parser.parse_args(argv)
    texts = args.texts or [line for line in sys.stdin.read().splitlines() if line.strip()]
    lines, code = run(args.context, args.settled, texts)
    print("\n".join(lines), file=sys.stdout if code != EXIT_BAD_INPUT else sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
