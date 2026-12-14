import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from settled_terms_check import EXIT_BAD_INPUT, EXIT_FAIL, EXIT_PASS, run

# default_settled_path, make_settled
# are provided by plugins/wayfinder/tests/conftest.py

SERVICE_DECOMPOSITION = "Service decomposition"


# Eric's T2-opname cases, on the repo's own glossary.


def test_import_linter_contract_fails_as_rejected_form_of_import_rule(default_settled_path: Path) -> None:
    lines, code = run(SERVICE_DECOMPOSITION, default_settled_path, ["generate import linter contract"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Import rule): "import-linter contract" in "generate import linter contract"' in lines


def test_import_direction_check_passes(default_settled_path: Path) -> None:
    lines, code = run(SERVICE_DECOMPOSITION, default_settled_path, ["run import direction check"])

    assert code == EXIT_PASS
    assert lines[-1] == "Check 4: pass (0 hits, 0 collisions)"


def test_repo_glossary_has_no_collision_in_any_context(default_settled_path: Path) -> None:
    for context in ("Wayfinder", "design-to-board", SERVICE_DECOMPOSITION):
        _, code = run(context, default_settled_path, [])
        assert code == EXIT_PASS, context


def test_publish_names_the_context_it_read(default_settled_path: Path) -> None:
    lines, _ = run(SERVICE_DECOMPOSITION, default_settled_path, [])

    assert lines[0].startswith(f"Context: {SERVICE_DECOMPOSITION} (")


# The comparison.


def test_hyphen_in_text_reads_as_space(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Pulse", "Sub-pulse", "Wayfinder", "settled"))

    lines, code = run("Wayfinder", path, ["plan each Sub Pulse"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Pulse): "Sub-pulse" in "plan each Sub Pulse"' in lines


def test_rejected_form_matches_whole_words_only(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "API", "Sales", "settled"))

    _, code = run("Sales", path, ["rapid order intake", "apis"])

    assert code == EXIT_PASS


def test_context_is_matched_case_insensitively_and_other_contexts_ignored(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "settled"), ("Buy", "Order", "Billing", "settled"))

    lines, code = run("sales", path, ["record purchase"])

    assert code == EXIT_FAIL
    assert lines[0] == "Context: sales (1 settled or reopened rows read)"


def test_superseded_and_withdrawn_rows_are_not_read(make_settled: Callable[..., Path]) -> None:
    path = make_settled(
        ("Exemption", "Baseline", "Svc", "superseded"),
        ("Pulse", "Wave", "Svc", "withdrawn"),
    )

    _, code = run("Svc", path, ["record baseline", "next wave"])

    assert code == EXIT_PASS


def test_reopened_row_reports_but_passes(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Module", "Unit", "Generation", "reopened"))

    lines, code = run("Generation", path, ["swap unit"])

    assert code == EXIT_PASS
    assert 'reopened(Module): "Unit" in "swap unit"' in lines


def test_no_rows_in_context_passes_and_says_so(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "settled"))

    lines, code = run("Nowhere", path, ["record purchase"])

    assert code == EXIT_PASS
    assert "No settled or reopened row in this context: no row applies." in lines


# Collisions.


def test_superseded_row_and_its_settled_successor_do_not_collide(make_settled: Callable[..., Path]) -> None:
    path = make_settled(
        ("Pulse", "Phase, Wave", "Wayfinder", "superseded"),
        ("Pulse", "Phase, Wave, Sub-pulse", "Wayfinder", "settled"),
    )

    _, code = run("Wayfinder", path, [])

    assert code == EXIT_PASS


def test_two_terms_that_read_the_same_collide(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Import rule", "", "Svc", "settled"), ("Import-rule", "", "Svc", "settled"))

    lines, code = run("Svc", path, [])

    assert code == EXIT_FAIL
    assert 'collision: "Import rule" and "Import-rule" both read "import rule"' in lines


def test_term_that_reads_as_another_rows_rejected_form_collides(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Edge rule", "", "Svc", "settled"), ("Import rule", "Edge-rule", "Svc", "reopened"))

    lines, code = run("Svc", path, [])

    assert code == EXIT_FAIL
    assert 'collision: "Edge rule" and "Edge-rule (rejected)" both read "edge rule"' in lines


def test_distinction_row_terms_do_not_collide(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Site, Campus", "", "Generation", "settled"), ("Site", "Location", "Generation", "settled"))

    _, code = run("Generation", path, [])

    assert code == EXIT_PASS


# Input.


def test_file_without_settled_table_is_bad_input(tmp_path: Path) -> None:
    path = tmp_path / "GLOSSARY-SETTLED.md"
    path.write_text("# Settled terms\n\nNo table.\n", encoding="utf-8")

    lines, code = run("Svc", path, [])

    assert code == EXIT_BAD_INPUT
    assert "no settled table" in lines[0]


def test_missing_file_is_bad_input(tmp_path: Path) -> None:
    _, code = run("Svc", tmp_path / "absent.md", [])

    assert code == EXIT_BAD_INPUT


def test_command_line_runs_on_path_python3_and_reads_stdin(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "settled"))
    script = Path(__file__).resolve().parent.parent / "scripts" / "settled_terms_check.py"

    result = subprocess.run(
        [shutil.which("python3") or "python3", "-B", str(script), "--context", "Sales", "--settled", str(path)],
        input="take order\nrecord purchase\n",
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == EXIT_FAIL
    assert 'rejected-form(→ Order): "Purchase" in "record purchase"' in result.stdout
