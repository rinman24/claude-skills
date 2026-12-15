"""Checks 5 and 24–29 on the pulsed fixture, check 9 and 21 on stranded services (T2-D12), and a Behaviours body."""

from contracts import ValidationResult
from document_checks_engine import cyclic_groups, execution_complexity
from reconcile_engine import ReconcileEngine

import pytest

# make_pulsed_document, validate, read_document
# are provided by tests/conftest.py

I1_ROW = "| I1 | Order import: orders are read | | | OrderAccess |"
I2_ROW = "| I2 | Invoice store: invoices can be saved and found | vertical (B1) | |"
I14_ROW = "| I14 | Invoice list: customers list their invoices | vertical (B2) | Behaviours | | I13 | 14 | scratch:wayfinder/billing/05-layers.md | r2 |"
ORDER_ROW = "| OrderAccess | ResourceAccess | | | none |"
PRICING_ROW = "| PricingEngine | Engine | how a price is set | I7 | InvoiceAccess, Clock |"
REMINDER_ROW = "| ReminderManager | Manager | when a reminder goes out | I10 | InvoiceAccess, Clock |"
REMINDING = "| ReminderManager | Reminding | send reminders | ReminderCommand | ReminderResult | Command→Result |"
DECIDED = "scratch:wayfinder/billing/05-layers.md"


def _withdrawn_row(touches: str) -> tuple[str, str]:
    """Append I15, published r1 and withdrawn r2, touching `touches`."""
    return I14_ROW, I14_ROW + f"\n| I15 | Withdrawn work: it was planned | | | {touches} | | 15 | {DECIDED} | r1, withdrawn r2 |"


def _stranded(name: str, layer: str, contract_row: str, calls: str = "none") -> tuple[tuple[str, str], ...]:
    """Withdrawn I15 introduces and touches `name`, without replacement: a stranded service (T2-D12 (2))."""
    return (
        _withdrawn_row(name),
        (ORDER_ROW, ORDER_ROW + f"\n| {name} | {layer} | what it hides | I15 | {calls} |"),
        (REMINDING, REMINDING + "\n" + contract_row),
    )


STRANDED_ENGINE = _stranded("StrandedEngine", "Engine", "| StrandedEngine | Settling | settle | SettleFacts | SettlePlan | Facts→Plan |")
STRANDED_MANAGER = _stranded("DunningManager", "Manager", "| DunningManager | Dunning | dun | DunCommand | DunResult | Command→Result |")
LEDGER_MANAGER = (
    (I1_ROW, "| I1 | Order import: orders are read | | | OrderAccess, LedgerManager |"),
    (ORDER_ROW, ORDER_ROW + "\n| LedgerManager | Manager | | | none |"),
)
EXTRA_PARALLEL_ROWS = (I14_ROW, I14_ROW + "".join(
    f"\n| I{n} | Old work {n}: it was done before v2 | | | | | 1 | {DECIDED} | r1 |" for n in range(15, 25)
))


def _checks(result: ValidationResult) -> set[str]:
    return {failure.check for failure in result.failures}


def _lines(result: ValidationResult) -> list[str]:
    return [failure.line() for failure in result.failures]


def test_pulsed_document_passes(make_pulsed_document, validate) -> None:
    result = validate(make_pulsed_document())

    assert result.valid, _lines(result)
    assert result.warnings == ()


def test_execution_complexity_is_parallel_width_plus_one(make_pulsed_document, read_document) -> None:
    """Pre-v2 I1 beside proving-path I2 adds 1, the two-row Managers pulse adds 1: Σ(width − 1) + 1 = 3."""
    document = read_document(make_pulsed_document())

    assert execution_complexity([row for row in document.increments if row.live]) == 3


# One failing document per failure: each edit breaks that check and no other.
FAILING = {
    "check 5 (execution complexity)": (EXTRA_PARALLEL_ROWS,),
    "check 5 (Managers)": LEDGER_MANAGER + (
        (I2_ROW + " InvoiceAccess |", I2_ROW + " InvoiceAccess, DunningManager |"),
        (ORDER_ROW, "| DunningManager | Manager | | | none |\n" + ORDER_ROW),
    ),
    "check 9, stranded service touched by a live row": STRANDED_MANAGER + (
        (I1_ROW, "| I1 | Order import: orders are read | | | OrderAccess, DunningManager |"),
    ),
    "check 9, introducer doesn't list it": ((PRICING_ROW, PRICING_ROW.replace("| I7 |", "| I8 |")),),
    "check 24, proving-path row with a Pulse": ((I2_ROW, "| I2 | Invoice store: invoices can be saved and found | vertical (B1) | Resources |"),),
    "check 24, Managers 1": (("| | Managers | InvoiceManager |", "| | Managers 1 | InvoiceManager |"),),
    "check 24, blank Pulse": (("| | Clients | PortalClient |", "| | | PortalClient |"),),
    "check 25": (("| | Clients | PortalClient |", "| | Clients | PortalClient, OrderAccess |"),),
    "check 26": (("| ReminderManager | I8 | 10 |", "| ReminderManager | I8, I9 | 10 |"),),
    "check 27, milestone misses a row": (("| I9, I10 | 11 |", "| I9 | 11 |"),),
    "check 27, milestone Kind misses the next pulse": (("| foundation → I9, I10 |", "| foundation → I9 |"),),
    "check 27, last milestone Kind blank": (("| foundation → I14 | Clients |", "| | Clients |"),),
    "check 27, last milestone Kind not blank without Behaviours rows": (
        (I14_ROW + "\n", ""), ("| foundation → I14 | Clients |", "| vertical (B2) | Clients |"),
    ),
    "check 27, Behaviours row not vertical": (("| vertical (B2) | Behaviours |", "| | Behaviours |"),),
    "check 27, depends past the previous milestone": (("| PortalClient | I11 | 12 |", "| PortalClient | I11, I9 | 12 |"),),
    "check 28, unjustified number": (("| where audit lines go | I5 | Clock |", "| where audit lines go | I5 | none |"),),
    "check 28, skipped number": (
        ("| | Utilities 2 | AuditLog |", "| | Utilities 3 | AuditLog |"),
        ("| I6 | Utilities 2 complete: the audit log is integrated | foundation → I7 | Utilities 2 |",
         "| I6 | Utilities 3 complete: the audit log is integrated | foundation → I7 | Utilities 3 |"),
    ),
    "check 29": (("| vertical (B2) | Behaviours |", "| vertical (B1) | Behaviours |"),),
}

# Two new Managers calling each other: each touching row must depend on the other's introducer (check 21).
FAILING_TOGETHER = {
    "check 28, cycle": ((
        ("| InvoiceAccess, PricingEngine, AuditLog |", "| InvoiceAccess, PricingEngine, AuditLog, ReminderManager (queued) |"),
        (REMINDER_ROW, REMINDER_ROW.replace("| InvoiceAccess, Clock |", "| InvoiceAccess, Clock, InvoiceManager (queued) |")),
    ), {"check 28", "check 21"}),
}


@pytest.mark.parametrize("case", FAILING)
def test_each_check_fails_alone(case: str, make_pulsed_document, validate) -> None:
    result = validate(make_pulsed_document(*FAILING[case]))

    assert _checks(result) == {case.split(",")[0]}, _lines(result)


@pytest.mark.parametrize("case", FAILING_TOGETHER)
def test_checks_that_fail_together(case: str, make_pulsed_document, validate) -> None:
    edits, expected = FAILING_TOGETHER[case]
    result = validate(make_pulsed_document(*edits))

    assert _checks(result) == expected, _lines(result)


def test_last_milestone_with_no_behaviours_rows_is_blank(make_pulsed_document, validate) -> None:
    """Check 27: the last layer pulse's milestone names the Behaviours rows, and is blank only if there are none."""
    result = validate(make_pulsed_document((I14_ROW + "\n", ""), ("| foundation → I14 | Clients |", "| | Clients |")))

    assert result.valid, _lines(result)


def test_cycle_through_a_stranded_manager_is_not_check_28(make_pulsed_document, validate) -> None:
    """A stranded Manager is in no pulse, so a cycle through it orders nothing; the call warns instead (T2-D16)."""
    result = validate(make_pulsed_document(
        *_stranded("DunningManager", "Manager", "| DunningManager | Dunning | dun | DunCommand | DunResult | Command→Result |",
                   "InvoiceManager (queued)"),
        ("| InvoiceAccess, PricingEngine, AuditLog |", "| InvoiceAccess, PricingEngine, AuditLog, DunningManager (queued) |"),
    ))

    assert result.valid, _lines(result)
    assert [line.split(" · ")[:2] for line in result.warnings] == [["warning (stranded callee)", "InvoiceManager"]]


@pytest.mark.parametrize("edit", [
    ("| InvoiceAccess, PricingEngine, AuditLog |", "| InvoiceAccess, PricingEngine, AuditLog, InvoiceManager (queued) |"),
    ("| what time it is | I3 | none |", "| what time it is | I3 | Clock |"),
])
def test_a_new_pulsed_service_naming_itself_fails_exactly_once(edit, make_pulsed_document, validate) -> None:
    """T2-D31 (3): check 16 reports it; check 28 doesn't call a self-loop a cycle."""
    result = validate(make_pulsed_document(edit))

    assert [f.check for f in result.failures] == ["check 16"], _lines(result)


@pytest.mark.parametrize(("edges", "expected"), [
    ({"A": ["B"], "B": ["A", "C"], "C": ["B"]}, [["A", "B", "C"]]),
    ({"A": ["B"], "B": ["A"], "C": ["D"], "D": ["C"]}, [["A", "B"], ["C", "D"]]),
    ({"A": ["A"], "B": ["A"]}, [["A"]]),
    ({"A": ["B"], "B": []}, []),
])
def test_check_28_reports_every_cyclic_group(edges, expected) -> None:
    """Every service in a cycle is named, so one Publish shows them all."""
    assert cyclic_groups(edges) == expected


def test_rows_before_v2_from_skip_the_pulse_checks(make_pulsed_document, validate) -> None:
    """Without `v2-from`, I1's blank Pulse fails; with it, I1 is skipped as a row and as I3's `Depends on` target."""
    result = validate(make_pulsed_document(("v2-from: 2\n", "")))

    assert [(f.check, f.row) for f in result.failures] == [("check 24", "I1")]


def test_stranded_service_is_named_as_the_reason(make_pulsed_document, validate) -> None:
    result = validate(make_pulsed_document(*FAILING["check 9, stranded service touched by a live row"]))

    assert [failure.reason for failure in result.failures] == [
        "touches `DunningManager`, which is stranded: its introducer I15 is withdrawn"
    ]


# T2-D12 addendum fixtures (Juval, 2026-12-04 and 2026-12-05).

def test_withdrawn_introducer_passes_and_its_manager_does_not_count(make_pulsed_document, validate) -> None:
    """Fixture 1, and T2-D11 (2): three live Managers plus a stranded one is within check 5's limit."""
    result = validate(make_pulsed_document(*STRANDED_MANAGER, *LEDGER_MANAGER))

    assert result.valid, _lines(result)


def test_stranded_service_with_blank_encapsulates_fails(make_pulsed_document, validate) -> None:
    result = validate(make_pulsed_document(*STRANDED_ENGINE[:1], (ORDER_ROW, ORDER_ROW + "\n| StrandedEngine | Engine | | I15 | none |"), *STRANDED_ENGINE[2:]))

    assert [failure.reason for failure in result.failures] == ["`StrandedEngine` is new (Introduced in I15) but Encapsulates is blank"]


def test_stranded_service_without_contracts_fails_check_22(make_pulsed_document, validate) -> None:
    result = validate(make_pulsed_document(*STRANDED_ENGINE[:2]))

    assert [(f.check, f.row) for f in result.failures] == [("check 22", "StrandedEngine")]


def test_stranded_client_has_no_contracts_rows(make_pulsed_document, validate) -> None:
    """T2-D32: rows an earlier revision has for a Client are dropped, not kept as for other stranded services."""
    edits = _stranded("KioskClient", "Client", "| KioskClient | Kiosk | show invoices | InvoiceQuery | InvoicePage | |")
    kept = validate(make_pulsed_document(*edits))
    dropped = validate(make_pulsed_document(*edits[:2]))

    assert [(f.check, f.row) for f in kept.failures] == [("check 22", "KioskClient")], _lines(kept)
    assert dropped.valid, _lines(dropped)


def test_replacement_introducer_passes_beside_a_withdrawn_toucher(make_pulsed_document, validate) -> None:
    """Fixture 3: withdrawn I15 touches PricingEngine with no path to I7, which introduces it."""
    result = validate(make_pulsed_document(_withdrawn_row("PricingEngine")))

    assert result.valid, _lines(result)


def _reminder_calls(calls: str) -> tuple[str, str]:
    return REMINDER_ROW, REMINDER_ROW.replace("| InvoiceAccess, Clock |", f"| {calls} |")


def test_check_21_asks_nothing_when_no_caller_lists_the_stranded_service(make_pulsed_document, validate) -> None:
    """Fixture 5: no `Calls` lists the stranded service, so check 21 asks for nothing and nothing warns."""
    result = validate(make_pulsed_document(*STRANDED_ENGINE))

    assert result.valid, _lines(result)
    assert result.warnings == ()


def test_stranded_callee_of_live_work_warns_once(make_pulsed_document, validate) -> None:
    """T2-D16: check 21 skips a stranded callee (delivered history or never built; the document can't tell) and warns
    once per caller–callee pair when a live row touches the caller. Live I10 touches ReminderManager."""
    result = validate(make_pulsed_document(*STRANDED_ENGINE, _reminder_calls("InvoiceAccess, Clock, StrandedEngine")))

    assert result.valid, _lines(result)
    assert result.warnings == (
        "warning (stranded callee) · ReminderManager · calls `StrandedEngine`, whose introducer I15 is withdrawn; "
        "live I10 touches `ReminderManager`, so this holds only if I15 was delivered · "
        "consider revising the map in wayfinder; this blocks nothing",
    )


def test_stranded_callee_with_no_live_caller_is_quiet(make_pulsed_document, validate) -> None:
    """T2-D16: a caller no live row touches records history only; no planned work rests on the call."""
    result = validate(make_pulsed_document(
        _withdrawn_row("StrandedEngine, DunningManager"),
        (ORDER_ROW, ORDER_ROW
         + "\n| StrandedEngine | Engine | what it hides | I15 | none |"
         + "\n| DunningManager | Manager | when dunning runs | I15 | StrandedEngine |"),
        (REMINDING, REMINDING
         + "\n| StrandedEngine | Settling | settle | SettleFacts | SettlePlan | Facts→Plan |"
         + "\n| DunningManager | Dunning | dun | DunCommand | DunResult | Command→Result |"),
    ))

    assert result.valid, _lines(result)
    assert result.warnings == ()


def test_stranded_service_needs_a_calls_cell(make_pulsed_document, validate) -> None:
    """Fixture 6: `Calls: none` passes (above); blank fails check 18."""
    result = validate(make_pulsed_document(*_stranded(
        "StrandedEngine", "Engine", "| StrandedEngine | Settling | settle | SettleFacts | SettlePlan | Facts→Plan |", "",
    )))

    assert [(f.check, f.row) for f in result.failures] == [("check 18", "StrandedEngine")]


def test_behaviours_row_body_states_its_deliverable(make_pulsed_document, read_document) -> None:
    plan = ReconcileEngine().reconcile(read_document(make_pulsed_document()), {}, 1, True).plan
    bodies = {step.origin: step.body for step in plan.queues}

    assert bodies["billing:I14"] == (
        "Origin: billing:I14\n"
        "Increment: Invoice list: customers list their invoices\n"
        "Kind: vertical (B2)\n"
        "Deliverable: a committed end-to-end test for B2 that fires its trigger at its Client and checks the "
        "observable outcome over the real services, with no test double for any service in the map; the PR adds "
        "tests only and changes no service, and if the test can't pass without a service change, the map is revised\n"
        "Depends on: I13\n"
        f"Decided by: {DECIDED}\n"
    )
    assert "Deliverable" not in bodies["billing:I2"]
