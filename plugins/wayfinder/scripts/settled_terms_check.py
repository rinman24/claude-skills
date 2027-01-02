"""Check 4's comparison (DESIGN-FORMAT, "From the map"; T2-D25): given a context the model chose, the
`GLOSSARY-SETTLED.md` rows of that context and the texts to check, report every `rejected-form(→ term)` hit and every
collision in the vocabulary. Hyphens read as spaces and case is ignored, in the settled forms and in the texts. A form
matches as whole words, its last word singular or plural; a Rejected form inside a longer settled Term in the text
(`milestone` in `pulse milestone`) is that Term, not a hit.

Engine names are a separate input (`--engine`), read under DESIGN-FORMAT's Engine-name rule: CapWords words, the last
one `Engine`, read as spaced lowercase words (`ApiGatewayEngine` is `api gateway engine`). A hit whose span is only the
`engine` suffix is the layer's word, not the domain's, and doesn't count; a name that doesn't follow the rule fails.
Prose texts are read as they are, with no mask.

A text and the forms and Terms it is compared with are always read the same way: prose with `normalize`, a name split
into words with `words`, which reads the forms and Terms split as written, unsplit and with one capital to a word
(`GitHub` is `git hub` and `github`, so it is found in `GitHubSyncEngine` and `GithubSyncEngine`).

Rows are read as domain-modeling's Lookup reads them: only `settled` and `reopened` rows. A hit on a `settled` row's
Rejected form fails; a hit on a `reopened` row's is reported as `reopened` and passes (the question is open). Choosing
the context stays with the model.

    python3 -B settled_terms_check.py --context "Service decomposition" --settled GLOSSARY-SETTLED.md \
        [--engine PricingEngine ...] TEXT [TEXT ...]

With no TEXT, the texts are read from stdin, one per line. Exit 0: pass. Exit 1: a hit or a collision. Exit 2: bad
input (a missing file, no settled table, a row with the wrong cell count or an unknown status, a context no row
carries, no texts on a terminal).
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

# The shared surface: goldfish's rejected_forms_in_diff.py imports these through a symlink, and
# tests/test_shared_surface.py pins them. Change one only together with goldfish, and raise both plugins' versions.
__all__ = [
    "EXIT_BAD_INPUT",
    "EXIT_FAIL",
    "EXIT_PASS",
    "BadInput",
    "Row",
    "Text",
    "find_hits",
    "normalize",
    "read_rows",
    "words",
]

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_BAD_INPUT = 2

HEADER = ("Term", "Rejected", "Context", "Ruling", "Status", "Settled", "Ref")
ENGINE_NAME = re.compile(r"(?:[A-Z][a-z0-9]+)+Engine")
# The middle branch splits an all-caps run before its last capital when a word follows (`HTTPServer`), but not before a
# plural `s` (`userIDs`, `getURLsFor`), which would split the acronym itself.
WORD_BREAK = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])(?![A-Z]s(?![a-z]))|(?<=[A-Za-z])(?=\d)")
READ_STATUSES = ("settled", "reopened")
STATUSES = (*READ_STATUSES, "superseded", "withdrawn")


class BadInput(Exception):
    """The settled file can't be read as SETTLED-FORMAT describes it."""


@dataclass(frozen=True)
class Row:
    terms: tuple[str, ...]
    rejected: tuple[str, ...]
    status: str
    line: int = 0  # the row's line in GLOSSARY-SETTLED.md, counted from 1; 0 for a row not read from a file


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
    first_line: int = 0
    second_line: int = 0


@dataclass(frozen=True)
class Text:
    """One text to check: as written, as read, and the span (if any) that is the layer's suffix, not a form."""

    written: str
    read: str
    mask: tuple[int, int] | None = None


def normalize(text: str) -> str:
    """Read every hyphen as a space, ignore case, and collapse runs of whitespace."""
    return " ".join(text.replace("-", " ").casefold().split())


def words(text: str) -> str:
    """`normalize`, after splitting code names into words at case breaks and before digits (`verticalSliceId`,
    `HTTPVerticalSlice2`, `GitHub`, `userIDs`; `ApiV2` is `api v 2`). Forms are read the same way, so `V2` is `v 2`."""
    return normalize(WORD_BREAK.sub(" ", text))


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _forms(cell: str) -> tuple[str, ...]:
    return tuple(form.strip() for form in cell.split(",") if form.strip())


def read_rows(settled_text: str, context: str) -> list[Row]:
    """The `settled` and `reopened` rows of `context`, in file order. Contexts compare as forms do (`normalize`). A
    context that no row carries, of any status, is bad input: most likely a misspelling, and never a silent pass."""
    lines = settled_text.splitlines()
    start = next((i for i, line in enumerate(lines) if tuple(_cells(line)) == HEADER), None)
    if start is None:
        raise BadInput(f"no settled table with the header | {' | '.join(HEADER)} |")
    rows = []
    carried = False
    for number, line in enumerate(lines[start + 2 :], start=start + 3):
        if not line.lstrip().startswith("|"):
            break
        cells = _cells(line)
        if len(cells) != len(HEADER):
            raise BadInput(f"a row has {len(cells)} cells, not {len(HEADER)}: {line.strip()}")
        term, rejected, row_context, _ruling, status = cells[:5]
        status = status.strip("` ").casefold()
        if status not in STATUSES:
            raise BadInput(f"a row has the status {status!r}, not one of {', '.join(STATUSES)}: {line.strip()}")
        if normalize(row_context) != normalize(context):
            continue
        carried = True
        if status in READ_STATUSES:
            rows.append(Row(terms=_forms(term), rejected=_forms(rejected), status=status, line=number))
    if not carried:
        raise BadInput(
            f"no row carries the context {context!r}. Check its spelling against GLOSSARY-MAP.md. A listed context "
            "with no row has nothing to check: say so and pass without this script"
        )
    return rows


def _spans(text: str, form: str) -> list[tuple[int, int]]:
    """Where `form` occurs in `text` as whole words, its last word singular or plural (`wave`/`waves`,
    `dependency`/`dependencies`, `key`/`keys`), with a number allowed between its words (`id 2 card` is `id card`). Both are already
    normalized."""
    if not form.split():
        return []
    head, last = form.split()[:-1], form.split()[-1]
    consonant_y = re.search(r"[^aeiou]y$", last) is not None
    stem = rf"{re.escape(last[:-1])}(?:y|ies)" if consonant_y else rf"{re.escape(last)}(?:e?s)?"
    stem = "".join(rf"{re.escape(word)} (?:\d+ )?" for word in head) + stem
    return [match.span() for match in re.finditer(rf"(?<![a-z0-9]){stem}(?![a-z0-9])", text)]


def _covered(span: tuple[int, int], covers: list[tuple[int, int]]) -> bool:
    """`span` lies inside a longer span: a settled Term that contains the Rejected form (`pulse milestone`)."""
    return any(start <= span[0] and span[1] <= end and end - start > span[1] - span[0] for start, end in covers)


def prose(written: str) -> Text:
    return Text(written=written, read=normalize(written))


def engine(name: str) -> Text | None:
    """An Engine name read as spaced lowercase words, its `engine` suffix masked; None if it breaks the rule."""
    if ENGINE_NAME.fullmatch(name) is None:
        return None
    read = words(name)
    return Text(written=name, read=read, mask=(len(read) - len("engine"), len(read)))


def _readings(form: str, read: Callable[[str], str]) -> set[str]:
    """How `form` may appear in a text read with `read`. Prose (`normalize`) has one reading. A name split into words
    may write a form's inner capital or drop it (`GitHub`, `Github`; `IPv4`, `Ipv4`), so a form split into words is
    read as written, unsplit, and with each word given one capital."""
    if read is normalize:
        return {normalize(form)}
    one_capital = " ".join(word.capitalize() for word in form.replace("-", " ").split())
    return {read(form), normalize(form), read(one_capital)}


def find_hits(rows: list[Row], texts: list[Text], read: Callable[[str], str] = normalize) -> list[Hit]:
    """Each Rejected form that occurs in a text outside a longer settled Term and outside the text's mask, with the
    row's Term and status. `read` is how the texts were read; the forms and Terms are read the same way, in each of
    their readings (`_readings`)."""
    terms = {reading for row in rows for term in row.terms for reading in _readings(term, read)}
    hits = []
    for text in texts:
        covers = [span for term in terms for span in _spans(text.read, term)]
        for row in rows:
            for form in row.rejected:
                spans = [
                    span for reading in _readings(form, read) for span in _spans(text.read, reading) if span != text.mask
                ]
                if any(not _covered(span, covers) for span in spans):
                    hits.append(Hit(form=form, term=", ".join(row.terms), text=text.written, status=row.status))
    return hits


def find_collisions(rows: list[Row]) -> list[Collision]:
    """Breaches of SETTLED-FORMAT.md § Rules: two Terms that are the same form, on one row or on two (the same Term
    settled twice included), or a Term that is the same form as a Rejected form, its own row's or another's. A Rejected
    form may repeat across rows. Every Term on every live row counts on its own, however it is spelled. "The same form"
    is SETTLED-FORMAT.md's § Readings, which is the definition; `_readings` with `words` implements it, and
    `test_settled_readings_table.py` checks the section's table against this function."""
    Cell = tuple[str, int, int]  # ("term" or "rejected", row number, number of the form within its cell)
    terms: dict[str, tuple[Cell, str, int]] = {}
    collisions = []
    pairs: set[tuple[Cell, Cell]] = set()

    def collide(first: tuple[Cell, str, int], second: tuple[Cell, str, int], reading: str) -> None:
        if (first[0], second[0]) not in pairs:
            pairs.add((first[0], second[0]))
            collisions.append(
                Collision(first=first[1], second=second[1], reading=reading, first_line=first[2], second_line=second[2])
            )

    for row_number, row in enumerate(rows):
        for term_number, term in enumerate(row.terms):
            at: Cell = ("term", row_number, term_number)
            for reading in sorted(_readings(term, words)):
                seen = terms.setdefault(reading, (at, term, row.line))
                if seen[0] != at:
                    collide(seen, (at, term, row.line), reading)
    for row_number, row in enumerate(rows):
        for form_number, form in enumerate(row.rejected):
            at = ("rejected", row_number, form_number)
            for reading in sorted(_readings(form, words)):
                if reading in terms:
                    collide(terms[reading], (at, f"{form} (rejected)", row.line), reading)
    return collisions


def report(
    context: str, rows: list[Row], hits: list[Hit], collisions: list[Collision], bad_names: list[str]
) -> tuple[list[str], int]:
    lines = [f"Context: {context} ({len(rows)} settled or reopened rows read)"]
    if not rows:
        lines.append("No settled or reopened row in this context (only superseded or withdrawn): no row applies.")
    failing = [hit for hit in hits if hit.status == "settled"]
    for hit in hits:
        label = f"rejected-form(→ {hit.term})" if hit.status == "settled" else f"reopened({hit.term})"
        lines.append(f'{label}: "{hit.form}" in "{hit.text}"')
    for collision in collisions:
        lines.append(
            f'collision: "{collision.first}" (line {collision.first_line}) and "{collision.second}" '
            f'(line {collision.second_line}) both read "{collision.reading}"'
        )
    for name in bad_names:
        lines.append(f'engine-name: "{name}" breaks the Engine-name rule (CapWords words, the last one Engine)')
    failed = bool(failing or collisions or bad_names)
    lines.append(
        f"Check 4: {'fail' if failed else 'pass'} "
        f"({len(failing)} hits, {len(collisions)} collisions, {len(bad_names)} bad Engine names)"
    )
    return lines, EXIT_FAIL if failed else EXIT_PASS


def run(
    context: str, settled_path: Path, texts: list[str], engines: tuple[str, ...] = ()
) -> tuple[list[str], int]:
    try:
        rows = read_rows(settled_path.read_text(encoding="utf-8"), context)
    except (OSError, BadInput) as error:
        return [f"Check 4 can't read {settled_path}: {error}"], EXIT_BAD_INPUT
    read_engines = {name: engine(name) for name in engines}
    named = [text for text in read_engines.values() if text is not None]
    bad_names = [name for name, text in read_engines.items() if text is None]
    hits = find_hits(rows, [prose(text) for text in texts]) + find_hits(rows, named, read=words)
    return report(context, rows, hits, find_collisions(rows), bad_names)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check 4's comparison against GLOSSARY-SETTLED.md.")
    parser.add_argument("--context", required=True, help="the GLOSSARY-MAP.md context the model chose")
    parser.add_argument("--settled", required=True, type=Path, help="path to GLOSSARY-SETTLED.md")
    parser.add_argument(
        "--engine", action="append", default=[], metavar="NAME", help="an Engine's name in Services (repeatable)"
    )
    parser.add_argument("texts", nargs="*", help="increment names, behaviours and operations")
    args = parser.parse_args(argv)
    if not args.texts and not args.engine and sys.stdin.isatty():
        parser.error("give the texts as arguments or on stdin, one per line")
    texts = args.texts or ([] if sys.stdin.isatty() else [line for line in sys.stdin.read().splitlines() if line.strip()])
    lines, code = run(args.context, args.settled, texts, tuple(args.engine))
    print("\n".join(lines), file=sys.stdout if code != EXIT_BAD_INPUT else sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
