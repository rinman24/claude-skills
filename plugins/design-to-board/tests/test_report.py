import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from contracts import DONE, QUEUED, Failure
from reconcile_engine import NOTE

# make_document, make_increment, make_fake_squadra
# are provided by tests/conftest.py

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "design_to_board.py"
GOLDEN = Path(__file__).resolve().parent / "fixtures" / "billing-r2.plan"
SKILL = Path(__file__).resolve().parent.parent / "skills" / "design-to-board" / "SKILL.md"
# DB-D16's note for the fixture's I2 (`r1, withdrawn r2`), delivered as item 102.
NOTE_I2 = (
    f"{NOTE} · I2 · billing:I2 (item 102) is delivered and its row is withdrawn in r2; withdrawing a row never undoes "
    "delivered work · nothing for design-to-board to do; check that any replacement builds on the delivered work, "
    "and undo it with a new increment in wayfinder if it's unwanted"
)


def _run(*args: str, env: dict[str, str] | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=cwd)


@pytest.fixture
def default_r2_board(make_increment) -> dict:
    """Billing after revision 1, I3's create lost to a crash (a partial item reads as absent): I1 delivered, I2 queued."""
    return {"billing:I1": make_increment(101, DONE), "billing:I2": make_increment(102)}


def test_report_line_is_check_row_reason_fix() -> None:
    failure = Failure("check 8", "I3", "Touches names `X`, which Services doesn't declare", "revise the map")

    assert failure.line() == "check 8 · I3 · Touches names `X`, which Services doesn't declare · revise the map"


def test_dry_run_prints_the_golden_plan_and_exits_0(make_document, make_fake_squadra, default_r2_board) -> None:
    """T1."""
    make_fake_squadra(default_r2_board)

    completed = _run(str(make_document()), "--dry-run")

    assert completed.returncode == 0
    assert completed.stdout == GOLDEN.read_text(encoding="utf-8")


def test_dry_run_output_is_byte_identical_across_environments(make_document, make_fake_squadra, default_r2_board, tmp_path: Path) -> None:
    """T3: hash seed, time zone, locale and working directory don't reach the plan."""
    make_fake_squadra(default_r2_board)
    path = str(make_document())
    outputs = []
    for seed, tz, locale, cwd in (("1", "UTC", "C", "a"), ("4242", "Asia/Kolkata", "en_US.UTF-8", "b")):
        (tmp_path / cwd).mkdir()
        env = {**os.environ, "PYTHONHASHSEED": seed, "TZ": tz, "LC_ALL": locale}
        outputs.append(_run(path, "--dry-run", env=env, cwd=tmp_path / cwd).stdout)

    assert outputs[0] == outputs[1] != ""


def test_board_already_matching_says_nothing_to_write(make_document, make_fake_squadra, make_increment) -> None:
    make_fake_squadra({f"billing:I{n}": make_increment(100 + n) for n in (1, 3, 4)})

    completed = _run(str(make_document()), "--dry-run")

    assert completed.stdout == (
        "design-to-board: dry run for map billing, revision 2, under parent 1: "
        "nothing to write; the board already matches the document.\n"
    )


@pytest.fixture
def delivered_i2_board(make_increment) -> dict:
    """Billing after revision 2's run, with the withdrawn I2 delivered before it (DB-D16)."""
    return {f"billing:I{n}": make_increment(100 + n, DONE if n == 2 else QUEUED) for n in (1, 2, 3, 4)}


def test_dry_run_prints_the_note_after_the_plan_and_exits_0(make_document, make_fake_squadra, delivered_i2_board) -> None:
    make_fake_squadra(delivered_i2_board)

    completed = _run(str(make_document()), "--dry-run")

    assert completed.returncode == 0
    assert completed.stdout == (
        "design-to-board: dry run for map billing, revision 2, under parent 1: "
        f"nothing to write; the board already matches the document.\n{NOTE_I2}\n"
    )


def test_the_note_survives_a_failed_partial_items_read(make_document, make_fake_squadra, delivered_i2_board) -> None:
    make_fake_squadra(delivered_i2_board, partial_exit=2)

    completed = _run(str(make_document()), "--dry-run")

    lines = completed.stdout.splitlines()
    assert completed.returncode == 1
    assert lines[1].startswith("board read · squadra board partial-items")
    assert lines[2:] == [NOTE_I2]


def test_failing_document_reports_document_and_parent_failures_and_exits_1(make_document, make_fake_squadra) -> None:
    make_fake_squadra({})
    path = make_document(("PortalClient | I1 | 3 |", "PortalClient | I1, I2 | 3 |"))

    completed = _run(str(path), "--dry-run")

    assert completed.returncode == 1
    assert completed.stdout.splitlines() == [
        f"design-to-board: failed, nothing written (2 failures in {path})",
        "check 14 · I3 · depends on I2, which is withdrawn · revise the map in wayfinder and Publish again (wayfinder's Publish checks missed this)",
        "--parent · map billing · --parent is required on the map's first run (no `billing:` Origin is on the board) "
        "· re-run with --parent <the parent item ID>",
    ]


@pytest.mark.parametrize(
    ("exit_code", "fix"),
    [
        (2, "fix squadra's configuration in the target repo (`squadra init --check`), then re-run design-to-board"),
        (3, "repair the board by hand in squadra, then re-run design-to-board"),
        (1, "check squadra's board provider, then re-run design-to-board"),
    ],
)
def test_board_read_failure_is_routed_by_squadra_exit_code(exit_code: int, fix: str, make_document, make_fake_squadra) -> None:
    make_fake_squadra(exit_code=exit_code, stderr="squadra board origins: it went wrong\n")

    completed = _run(str(make_document()), "--dry-run")

    assert completed.returncode == 1
    assert completed.stdout.splitlines()[1] == f"board read · squadra board origins · squadra board origins: it went wrong · {fix}"


def test_missing_file_fails_and_writes_nothing(tmp_path: Path) -> None:
    completed = _run(str(tmp_path / "nope.md"))

    assert completed.returncode == 1
    assert "input · " in completed.stdout


def _skill_command(*args: str) -> list[str]:
    """The SKILL's Run line, as the SKILL names it, with the plugin root and the arguments filled in."""
    block = re.search(r"## Run\n.*?```bash\n(.+?)\n```", SKILL.read_text(encoding="utf-8"), re.DOTALL)
    assert block, "SKILL.md has no bash block under ## Run"
    words = shlex.split(block.group(1).replace("${CLAUDE_PLUGIN_ROOT}", str(SCRIPT.parent.parent)))
    assert words[-1] == "$ARGUMENTS"
    return [*words[:-1], *args]


def _python_older_than_3_11() -> str | None:
    if shutil.which("uv") is None:
        return None
    found = subprocess.run(["uv", "python", "find", "<3.11"], capture_output=True, text=True)
    return found.stdout.strip() if found.returncode == 0 and found.stdout.strip() else None


def _assert_skill_run_line_prints_the_golden_plan(path: Path) -> None:
    completed = subprocess.run(_skill_command(str(path), "--dry-run"), capture_output=True, text=True)

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout == GOLDEN.read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("uv") is None, reason="the SKILL runs design-to-board through uv")
def test_skill_run_line_prints_the_golden_plan(make_document, make_fake_squadra, default_r2_board) -> None:
    """Run the script with the interpreter the SKILL names (T2-cmp lesson), not this test's interpreter."""
    make_fake_squadra(default_r2_board)

    _assert_skill_run_line_prints_the_golden_plan(make_document())


@pytest.mark.skipif(_python_older_than_3_11() is None, reason="no Python older than 3.11 on this machine")
def test_skill_run_line_works_with_an_old_python_first_on_path(
    make_document, make_fake_squadra, default_r2_board, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A Python older than 3.11 goes first on PATH as `python3` and `python`, as on macOS, so only a Run line that
    pins 3.11+ passes. Where no such Python exists, this test is skipped and the pin is not proved."""
    make_fake_squadra(default_r2_board)
    shadow = tmp_path / "old-python-bin"
    shadow.mkdir()
    for name in ("python3", "python"):
        (shadow / name).symlink_to(_python_older_than_3_11())
    monkeypatch.setenv("PATH", f"{shadow}{os.pathsep}{os.environ['PATH']}")

    _assert_skill_run_line_prints_the_golden_plan(make_document())


@pytest.mark.skipif(_python_older_than_3_11() is None, reason="no Python older than 3.11 on this machine")
def test_python_older_than_3_11_stops_with_a_message_and_exit_2() -> None:
    completed = subprocess.run([_python_older_than_3_11(), "-B", str(SCRIPT), "--help"], capture_output=True, text=True)

    assert completed.returncode == 2
    assert "design-to-board needs Python 3.11 or later" in completed.stderr
    assert f"python -B {SCRIPT} ..." in completed.stderr  # the command can be pasted as it is
    assert "Traceback" not in completed.stderr
