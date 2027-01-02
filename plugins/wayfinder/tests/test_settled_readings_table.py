"""SETTLED-FORMAT.md's § Readings defines when two forms are the same form; `settled_terms_check.py` implements it.

This reads the section's table and checks the readings and the collision check agree with every row. Where they disagree the
format is the definition, so the script is wrong.
"""

import re
from pathlib import Path

import pytest
from settled_terms_check import Row, _readings, find_collisions, words

FORMAT = Path(__file__).resolve().parents[3] / "plugins/domain-modeling/skills/domain-modeling/SETTLED-FORMAT.md"


def _table_lines() -> list[str]:
    """The table's body lines in § Readings: every line that starts with `|`, less the header and separator."""
    text = FORMAT.read_text(encoding="utf-8")
    section = re.search(r"^## Readings\n(.*?)^## ", text, re.M | re.S)
    assert section, "SETTLED-FORMAT.md has no § Readings"
    table = [line for line in section.group(1).splitlines() if line.lstrip().startswith("|")]
    assert len(table) > 2, "§ Readings has no table"
    return table[2:]


def _pairs() -> list[tuple[str, str, bool, str]]:
    pairs = []
    for line in _table_lines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[1] not in ("yes", "no"):
            continue
        forms = re.findall(r"`([^`]+)`", cells[0])
        reading = re.findall(r"`([^`]+)`", cells[2])
        assert len(forms) == 2, line
        pairs.append((forms[0], forms[1], cells[1] == "yes", reading[0] if reading else ""))
    return pairs


def test_every_table_line_is_read() -> None:
    """A line the parser skips would go unchecked, so every body line must parse into a pair."""
    assert len(_pairs()) == len(_table_lines())


@pytest.mark.parametrize(("first", "second", "same", "reading"), _pairs())
def test_script_agrees_with_the_readings_table(first: str, second: str, same: bool, reading: str) -> None:
    shared = _readings(first, words) & _readings(second, words)

    assert bool(shared) == same
    if same:
        assert reading in shared


@pytest.mark.parametrize(("first", "second", "same", "reading"), _pairs())
def test_collision_check_agrees_with_the_readings_table(first: str, second: str, same: bool, reading: str) -> None:
    """What acts on the table is find_collisions: two live one-Term rows collide exactly when the table says same."""
    rows = [Row(terms=(first,), rejected=(), status="settled"), Row(terms=(second,), rejected=(), status="settled")]

    assert bool(find_collisions(rows)) == same
