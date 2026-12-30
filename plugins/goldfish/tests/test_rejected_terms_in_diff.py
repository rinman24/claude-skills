import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from rejected_terms_in_diff import EXIT_BAD_INPUT, EXIT_FAIL, EXIT_PASS, added_lines, run

# settled_path, make_diff
# are provided by plugins/goldfish/tests/conftest.py


@pytest.mark.parametrize(
    "line",
    [
        "vertical_slice = 1",
        "verticalSliceId = 1",
        "class VerticalSlice:",
        "VERTICAL_SLICE = 1",
        "class HTTPVerticalSlice2:",
        "# each vertical-slice ships alone",
        'log("vertical slices")',
    ],
)
def test_rejected_form_is_found_however_the_name_is_written(
    settled_path: Path, make_diff: Callable[..., Path], line: str
) -> None:
    lines, code = run(make_diff(line), settled_path, ["Fleet"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Increment): "Vertical slice" [Fleet], 1 place(s)' in lines
    assert f"  src/app.py:2: {line}" in lines


def test_removed_and_unchanged_lines_are_not_read(settled_path: Path, make_diff: Callable[..., Path]) -> None:
    lines, code = run(make_diff("increment = 1"), settled_path, ["Fleet"])

    assert code == EXIT_PASS
    assert lines[-1] == "0 place(s) in 1 added lines"


@pytest.mark.parametrize("line", ["pulse_milestone = 1", "class PulseMilestone:", "sliced = 1"])
def test_settled_term_and_part_of_a_word_are_not_hits(
    settled_path: Path, make_diff: Callable[..., Path], line: str
) -> None:
    _, code = run(make_diff(line), settled_path, ["Fleet"])

    assert code == EXIT_PASS


@pytest.mark.parametrize(
    "line", ["push to GitHub", "push to github", "github_client = 1", "class GitHubClient:", "gitHubToken = 1"]
)
def test_form_with_a_capital_inside_is_found_however_the_name_is_written(
    settled_path: Path, make_diff: Callable[..., Path], line: str
) -> None:
    lines, code = run(make_diff(line), settled_path, ["Fleet"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Forge): "GitHub" [Fleet], 1 place(s)' in lines


def test_name_with_no_word_breaks_is_not_split(settled_path: Path, make_diff: Callable[..., Path]) -> None:
    _, code = run(make_diff("githubclient = 1"), settled_path, ["Fleet"])

    assert code == EXIT_PASS


def test_reopened_row_is_labelled(settled_path: Path, make_diff: Callable[..., Path]) -> None:
    lines, _ = run(make_diff("make_worktree()"), settled_path, ["Fleet"])

    assert 'reopened(Workspace): "Worktree" [Fleet], 1 place(s)' in lines


def test_only_the_given_contexts_are_read(settled_path: Path, make_diff: Callable[..., Path]) -> None:
    diff = make_diff("purchase = 1")

    _, one = run(diff, settled_path, ["Fleet"])
    lines, both = run(diff, settled_path, ["Fleet", "Sales"])

    assert one == EXIT_PASS
    assert both == EXIT_FAIL
    assert 'rejected-form(→ Order): "Purchase" [Sales], 1 place(s)' in lines


def test_path_of_a_new_file_is_read(settled_path: Path, make_diff: Callable[..., Path]) -> None:
    lines, _ = run(make_diff("x = 1", path="src/vertical_slice.py", new_file=True), settled_path, ["Fleet"])

    assert "  src/vertical_slice.py (path): src/vertical_slice.py" in lines


def test_path_of_a_renamed_file_is_read() -> None:
    diff = "diff --git a/x.py b/slice.py\nsimilarity index 100%\nrename from x.py\nrename to slice.py\n"

    assert [(line.path, line.number) for line in added_lines(diff)] == [("slice.py", 0)]


@pytest.mark.parametrize("path", ["GLOSSARY.md", "docs/GLOSSARY-SETTLED.md", "docs/x/LEDGER.md", "uv.lock"])
def test_glossary_ledger_and_lock_files_are_not_read(settled_path: Path, make_diff: Callable[..., Path], path: str) -> None:
    _, code = run(make_diff("slice", path=path), settled_path, ["Fleet"])

    assert code == EXIT_PASS


def test_added_line_that_looks_like_a_header_stays_a_line() -> None:
    diff = "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -0,0 +1,2 @@\n+++ b/slice\n+second\n"

    assert [(line.path, line.number, line.written) for line in added_lines(diff)] == [
        ("x", 1, "++ b/slice"),
        ("x", 2, "second"),
    ]


def test_quoted_path_is_decoded() -> None:
    diff = 'diff --git "a/caf\\303\\251.py" "b/caf\\303\\251.py"\n--- "a/caf\\303\\251.py"\n+++ "b/caf\\303\\251.py"\n@@ -0,0 +1 @@\n+x\n'

    assert [line.path for line in added_lines(diff)] == ["café.py"]


def test_unknown_context_is_bad_input(settled_path: Path, make_diff: Callable[..., Path]) -> None:
    lines, code = run(make_diff("x"), settled_path, ["Fleat"])

    assert code == EXIT_BAD_INPUT
    assert "no row carries the context 'Fleat'" in lines[0]


def test_file_that_is_not_a_diff_is_bad_input(settled_path: Path, tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("a vertical slice\n", encoding="utf-8")

    _, code = run(path, settled_path, ["Fleet"])

    assert code == EXIT_BAD_INPUT


def test_command_line_runs_with_the_shared_script_beside_it(
    settled_path: Path, make_diff: Callable[..., Path]
) -> None:
    script = Path(__file__).resolve().parent.parent / "scripts" / "rejected_terms_in_diff.py"

    result = subprocess.run(
        [shutil.which("python3") or "python3", "-B", str(script), "--diff", str(make_diff("a slice")),
         "--settled", str(settled_path), "--context", "Fleet"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == EXIT_FAIL, result.stderr
    assert '"Slice" [Fleet]' in result.stdout


def test_shared_script_that_will_not_load_is_not_read_as_hits(
    tmp_path: Path, settled_path: Path, make_diff: Callable[..., Path]
) -> None:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy(Path(__file__).resolve().parent.parent / "scripts" / "rejected_terms_in_diff.py", scripts)
    # The symlink as a checkout without symlinks writes it: a text file holding the target.
    (scripts / "settled_terms_check.py").write_text("../../wayfinder/scripts/settled_terms_check.py\n", encoding="utf-8")

    result = subprocess.run(
        [shutil.which("python3") or "python3", "-B", str(scripts / "rejected_terms_in_diff.py"), "--diff",
         str(make_diff("a slice")), "--settled", str(settled_path), "--context", "Fleet"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == EXIT_BAD_INPUT
    assert result.stdout == ""
    assert "Can't load settled_terms_check.py" in result.stderr


def test_unexpected_error_is_not_read_as_hits(
    monkeypatch: pytest.MonkeyPatch, settled_path: Path, make_diff: Callable[..., Path]
) -> None:
    import rejected_terms_in_diff

    def broken(*_: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(rejected_terms_in_diff, "run", broken)

    code = rejected_terms_in_diff.main(["--diff", str(make_diff("x")), "--settled", str(settled_path), "--context", "Fleet"])

    assert code == EXIT_BAD_INPUT
