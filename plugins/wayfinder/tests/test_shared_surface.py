"""The shared surface of `settled_terms_check.py`: what another plugin imports from it through a symlink.

goldfish's `rejected_forms_in_diff.py` imports every name in `__all__` and reads the fields of `Row`, `Text` and `Hit`.
These tests fail on wayfinder's side when a change would break it. Change the surface only together with goldfish,
run every suite (`uvx pytest` at the repo root) and raise both plugins' versions.
"""

import inspect
from collections.abc import Callable
from dataclasses import fields
from pathlib import Path

import pytest
import settled_terms_check
from settled_terms_check import EXIT_BAD_INPUT, EXIT_FAIL, EXIT_PASS, BadInput, Hit, Row, Text, find_hits, normalize
from settled_terms_check import read_rows, words

SHARED = {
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
}


def test_shared_names_are_declared() -> None:
    assert set(settled_terms_check.__all__) == SHARED


def test_exit_codes_keep_their_meaning() -> None:
    assert (EXIT_PASS, EXIT_FAIL, EXIT_BAD_INPUT) == (0, 1, 2)


def test_find_hits_takes_the_reading_of_its_texts() -> None:
    parameters = inspect.signature(find_hits).parameters

    assert list(parameters) == ["rows", "texts", "read"]
    assert parameters["read"].default is normalize


def test_fields_a_caller_reads_are_kept() -> None:
    assert [field.name for field in fields(Row)] == ["terms", "rejected", "status", "line"]
    assert [field.name for field in fields(Text)] == ["written", "read", "mask"]
    assert {"form", "term", "status"} <= {field.name for field in fields(Hit)}


def test_split_reading_finds_a_form_with_a_capital_inside() -> None:
    rows = [Row(terms=("Forge",), rejected=("GitHub",), status="settled")]
    written = "class GitHubClient:"

    hits = find_hits(rows, [Text(written=written, read=words(written))], read=words)

    assert [(hit.form, hit.term, hit.status) for hit in hits] == [("GitHub", "Forge", "settled")]


def test_read_rows_refuses_a_context_no_row_carries(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Forge", "GitHub", "Fleet", "settled"))

    with pytest.raises(BadInput):
        read_rows(path.read_text(encoding="utf-8"), "Fleat")


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("userIDs = load()", "user ids = load()"),
        ("listAPIs", "list apis"),
        ("getURLsFor", "get urls for"),
        ("HTTPServer", "http server"),
        ("APIStatus", "api status"),
    ],
)
def test_split_reading_keeps_an_acronym_with_its_plural(written: str, read: str) -> None:
    assert words(written) == read


@pytest.mark.parametrize("written", ["userIDs = load()", "listAPIs", "getURLsFor(x)"])
def test_split_reading_finds_an_acronym_with_its_plural(written: str) -> None:
    rows = [Row(terms=("Key",), rejected=("ID", "API", "URL"), status="settled")]

    hits = find_hits(rows, [Text(written=written, read=words(written))], read=words)

    assert len(hits) == 1
