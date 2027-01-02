import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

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
    assert lines[-1] == "Check 4: pass (0 hits, 0 collisions, 0 bad Engine names)"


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

    _, code = run("Sales", path, ["rapid order intake", "apiary"])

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


def test_context_no_row_carries_is_bad_input(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "settled"))

    lines, code = run("Sails", path, ["record purchase"])

    assert code == EXIT_BAD_INPUT
    assert "no row carries the context 'Sails'" in lines[0]


def test_context_with_only_history_rows_passes_and_says_so(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "withdrawn"))

    lines, code = run("Sales", path, ["record purchase"])

    assert code == EXIT_PASS
    assert "No settled or reopened row in this context (only superseded or withdrawn): no row applies." in lines


def test_context_reads_hyphens_as_spaces(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Transcribe", "Publish, Sync", "design-to-board", "settled"))

    _, code = run("design to board", path, ["sync the board"])

    assert code == EXIT_FAIL


def test_plural_of_rejected_form_hits(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Pulse", "Wave", "Wayfinder", "settled"), ("Call edge", "Dependency", "Wayfinder", "settled"))

    lines, code = run("Wayfinder", path, ["plan waves", "check dependencies"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Pulse): "Wave" in "plan waves"' in lines
    assert 'rejected-form(→ Call edge): "Dependency" in "check dependencies"' in lines


def test_plural_of_rejected_form_ending_in_vowel_y_hits(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Token", "Key", "Wayfinder", "settled"), ("Proxy", "Gateway", "Wayfinder", "settled"))

    lines, code = run("Wayfinder", path, ["rotate api keys", "route through gateways"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Token): "Key" in "rotate api keys"' in lines
    assert 'rejected-form(→ Proxy): "Gateway" in "route through gateways"' in lines


def test_plural_of_settled_term_ending_in_vowel_y_covers_its_form(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Survey day", "", "Svc", "settled"), ("Session", "Day", "Svc", "settled"))

    _, passing = run("Svc", path, ["schedule two survey days"])
    lines, failing = run("Svc", path, ["schedule two days"])

    assert passing == EXIT_PASS
    assert failing == EXIT_FAIL
    assert 'rejected-form(→ Session): "Day" in "schedule two days"' in lines


def test_plural_of_rejected_form_ending_in_vowel_y_hits_in_an_engine_name(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Token", "Key", "Svc", "settled"), ("Survey day", "", "Svc", "settled"))

    lines, failing = run("Svc", path, [], engines=("ApiKeysEngine",))
    _, passing = run("Svc", path, [], engines=("SurveyDaysEngine",))

    assert failing == EXIT_FAIL
    assert 'rejected-form(→ Token): "Key" in "ApiKeysEngine"' in lines
    assert passing == EXIT_PASS


def test_rejected_form_inside_a_longer_settled_term_is_that_term(make_settled: Callable[..., Path]) -> None:
    path = make_settled(
        ("Pulse milestone", "Gate, Milestone", "Wayfinder", "settled"),
        ("Pulse", "Phase", "Wayfinder", "settled"),
    )

    _, passing = run("Wayfinder", path, ["close pulse 1 with its pulse milestones"])
    lines, failing = run("Wayfinder", path, ["close pulse 1 with its milestone"])

    assert passing == EXIT_PASS
    assert failing == EXIT_FAIL
    assert 'rejected-form(→ Pulse milestone): "Milestone" in "close pulse 1 with its milestone"' in lines


def test_status_is_read_case_insensitively(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "`Settled`"))

    _, code = run("Sales", path, ["record purchase"])

    assert code == EXIT_FAIL


def test_unknown_status_is_bad_input(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Order", "Purchase", "Sales", "agreed"))

    lines, code = run("Sales", path, [])

    assert code == EXIT_BAD_INPUT
    assert "the status 'agreed'" in lines[0]


# Engine names (T2-D26).


def test_engine_name_is_read_as_words(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Pricing", "Costing", "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=("CostingEngine",))

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Pricing): "Costing" in "CostingEngine"' in lines


def test_engine_suffix_alone_is_not_a_hit(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Genset", "Engine", "Generation", "settled"))

    _, code = run("Generation", path, [], engines=("PricingEngine",))

    assert code == EXIT_PASS


def test_rejected_form_spanning_prefix_and_suffix_hits(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Policy", "Rules engine", "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=("RulesEngine",))

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Policy): "Rules engine" in "RulesEngine"' in lines


def test_engine_name_that_breaks_the_rule_fails(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Contract", "API", "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=("APIEngine", "Pricing_Engine", "PricingManager", "Engine"))

    assert code == EXIT_FAIL
    for name in ("APIEngine", "Pricing_Engine", "PricingManager", "Engine"):
        assert f'engine-name: "{name}" breaks the Engine-name rule (CapWords words, the last one Engine)' in lines


def test_engine_in_prose_is_not_masked(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Genset", "Engine", "Generation", "settled"))

    lines, code = run("Generation", path, ["trip the engine on low oil pressure"])

    assert code == EXIT_FAIL
    assert 'rejected-form(→ Genset): "Engine" in "trip the engine on low oil pressure"' in lines



@pytest.mark.parametrize(
    ("term", "form", "name"),
    [
        ("Forge", "GitHub", "GitHubSyncEngine"),
        ("Forge", "GitHub", "GithubSyncEngine"),
        ("Network", "IPv4", "Ipv4GatewayEngine"),
    ],
)
def test_form_with_a_capital_inside_is_found_in_an_engine_name(
    make_settled: Callable[..., Path], term: str, form: str, name: str
) -> None:
    path = make_settled((term, form, "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=(name,))

    assert code == EXIT_FAIL
    assert f'rejected-form(→ {term}): "{form}" in "{name}"' in lines


@pytest.mark.parametrize("name", ["ApiV2Engine", "ApiV2GatewayEngine"])
def test_short_form_with_a_digit_is_found_after_a_case_break(make_settled: Callable[..., Path], name: str) -> None:
    path = make_settled(("Next", "V2", "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=(name,))

    assert code == EXIT_FAIL
    assert f'rejected-form(→ Next): "V2" in "{name}"' in lines


@pytest.mark.parametrize(("form", "name"), [("Db", "UserDb2Engine"), ("Id", "UserId2Engine")])
def test_short_form_followed_by_a_digit_is_found(make_settled: Callable[..., Path], form: str, name: str) -> None:
    path = make_settled(("Key", form, "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=(name,))

    assert code == EXIT_FAIL
    assert f'rejected-form(→ Key): "{form}" in "{name}"' in lines


@pytest.mark.parametrize(
    ("term", "form", "name"),
    [("HTTP2", "HTTP1", "Http11ProxyEngine"), ("V3", "V2", "ApiV22Engine"), ("Db2", "Db", "UserDb2Engine")],
)
def test_digits_are_read_whole(make_settled: Callable[..., Path], term: str, form: str, name: str) -> None:
    path = make_settled((term, form, "Svc", "settled"))

    _, code = run("Svc", path, [], engines=(name,))

    assert code == EXIT_PASS


def test_term_ending_in_a_digit_does_not_cover_a_longer_number(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("API V2", "Api", "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=("ApiV22Engine",))

    assert code == EXIT_FAIL
    assert 'rejected-form(→ API V2): "Api" in "ApiV22Engine"' in lines


@pytest.mark.parametrize(
    ("term", "form", "name", "expected"),
    [("ID card", "Id", "Id2CardEngine", EXIT_PASS), ("User", "DB user", "Db2UserEngine", EXIT_FAIL)],
)
def test_digit_between_the_words_of_a_form(
    make_settled: Callable[..., Path], term: str, form: str, name: str, expected: int
) -> None:
    path = make_settled((term, form, "Svc", "settled"))

    _, code = run("Svc", path, [], engines=(name,))

    assert code == expected


def test_form_that_reads_as_nothing_matches_nothing(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Contract module", "-", "Svc", "settled"))

    _, code = run("Svc", path, ["a contract module"], engines=("ContractModuleEngine",))

    assert code == EXIT_PASS


@pytest.mark.parametrize("name", ["GitHubPagesEngine", "GithubPagesEngine"])
def test_term_with_a_capital_inside_still_covers_its_form_in_an_engine_name(
    make_settled: Callable[..., Path], name: str
) -> None:
    path = make_settled(("GitHub Pages", "Pages", "Svc", "settled"))

    _, code = run("Svc", path, [], engines=(name,))

    assert code == EXIT_PASS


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
    assert 'collision: "Import rule" (line 7) and "Import-rule" (line 8) both read "import rule"' in lines


def test_term_that_reads_as_another_rows_rejected_form_collides(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Edge rule", "", "Svc", "settled"), ("Import rule", "Edge-rule", "Svc", "reopened"))

    lines, code = run("Svc", path, [])

    assert code == EXIT_FAIL
    assert 'collision: "Edge rule" (line 7) and "Edge-rule (rejected)" (line 8) both read "edge rule"' in lines


def test_rejected_form_that_reads_as_its_term_in_a_split_name_collides(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("GitHub", "Git hub", "Svc", "settled"))

    lines, code = run("Svc", path, [], engines=("GitHubSyncEngine",))

    assert code == EXIT_FAIL
    assert 'collision: "GitHub" (line 7) and "Git hub (rejected)" (line 7) both read "git hub"' in lines


def test_terms_that_read_the_same_only_in_a_split_name_collide(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("GitHub", "", "Svc", "settled"), ("Git hub", "", "Svc", "settled"))

    lines, code = run("Svc", path, [])

    assert code == EXIT_FAIL
    assert 'collision: "GitHub" (line 7) and "Git hub" (line 8) both read "git hub"' in lines


def test_spelling_only_ruling_collides_even_in_prose(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Wi-Fi", "WiFi", "Net", "settled"))

    lines, code = run("Net", path, ["connect over Wi-Fi"])

    assert code == EXIT_FAIL
    assert 'collision: "Wi-Fi" (line 7) and "WiFi (rejected)" (line 7) both read "wi fi"' in lines


def test_distinction_row_terms_do_not_collide(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Site, Campus", "", "Generation", "settled"))

    _, code = run("Generation", path, [])

    assert code == EXIT_PASS


def test_term_of_a_distinction_row_settled_again_on_another_row_collides(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Site, Campus", "", "Generation", "settled"), ("Site", "Location", "Generation", "settled"))

    lines, code = run("Generation", path, [])

    assert code == EXIT_FAIL
    assert 'collision: "Site" (line 7) and "Site" (line 8) both read "site"' in lines


def test_same_term_on_two_live_rows_collides(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Pulse", "Phase", "Wayfinder", "settled"), ("pulse", "Wave", "Wayfinder", "reopened"))

    lines, code = run("Wayfinder", path, [])

    assert code == EXIT_FAIL
    assert 'collision: "Pulse" (line 7) and "pulse" (line 8) both read "pulse"' in lines


def test_each_repeat_of_a_term_is_its_own_collision(make_settled: Callable[..., Path]) -> None:
    path = make_settled(
        ("Site", "", "Generation", "settled"), ("Site", "", "Generation", "settled"), ("Site", "", "Generation", "settled")
    )

    lines, code = run("Generation", path, [])

    assert code == EXIT_FAIL
    assert lines[-1] == "Check 4: fail (0 hits, 2 collisions, 0 bad Engine names)"


def test_rejected_form_may_repeat_across_rows(make_settled: Callable[..., Path]) -> None:
    path = make_settled(
        ("Not checked", "Coverage", "Service decomposition", "settled"),
        ("Unread file", "Coverage", "Service decomposition", "settled"),
    )

    _, code = run("Service decomposition", path, [])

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


def test_command_line_takes_engine_names(make_settled: Callable[..., Path]) -> None:
    path = make_settled(("Pricing", "Costing", "Svc", "settled"))
    script = Path(__file__).resolve().parent.parent / "scripts" / "settled_terms_check.py"

    result = subprocess.run(
        [shutil.which("python3") or "python3", "-B", str(script), "--context", "Svc", "--settled", str(path),
         "--engine", "CostingEngine", "--engine", "PricingEngine"],
        input="",
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == EXIT_FAIL, result.stderr
    assert 'rejected-form(→ Pricing): "Costing" in "CostingEngine"' in result.stdout
