from contracts import ValidationResult

import pytest

# default_document_text, make_document, validate
# are provided by tests/conftest.py

I1_KIND = "| foundation → I2, I3 |"
I3_TOUCHES = "| InvoiceAccess, PortalClient |"
I3_DEPENDS = "PortalClient | I1 | 3 |"
I4_ROW = "| I4 | Raise on delivery"
I4_ORDER = "OrderAccess | I1 | 2 | scratch:wayfinder/billing/03-invoice-trigger.md | r2 |"
STATUS = "status: cleared"
PROVING_PATH = "- Proving path: invoicing, I1–I4"
MANAGER_CALLS = "| I1 | InvoiceAccess, OrderAccess, Clock |"
PORTAL_ROW = "| PortalClient | Client | | | InvoiceManager |"
ORDER_ROW = "| OrderAccess | ResourceAccess | | | none |"
CLOCK_ROW = "| Clock | Utility | | | |"
RAISE = "| raise invoice | DeliveryCommand | InvoiceResult | Command→Result |"
STORE = "| store invoice | InvoiceSpec | | Spec |"
FIND = "| find invoices | InvoiceSpec | InvoiceRows | Spec→Rows |"
LIST = "| list invoices | InvoiceQuery | InvoiceListResult | Query→Result |"


def _checks(result: ValidationResult) -> set[str]:
    return {failure.check for failure in result.failures}


def test_valid_document_passes(make_document, validate) -> None:
    result = validate(make_document())

    assert result.valid
    assert result.warnings == ()
    assert [row.id for row in result.document.increments if row.live] == ["I1", "I3", "I4"]


# One failing document per check: each edit breaks that check and no other.
FAILING = {
    "check 6, version 1": (("format: wayfinder-design/2", "format: wayfinder-design/1"),),
    "check 6, revising": ((STATUS, "status: revising"),),
    "check 7, duplicate ID": ((I4_ROW, "| I3 | Raise on delivery"), (PROVING_PATH, "- Proving path: invoicing, I1–I3")),
    "check 7, missing row": ((I4_ROW, "| I5 | Raise on delivery"), (PROVING_PATH, "- Proving path: invoicing, I1–I3, I5")),
    "check 8": ((I3_TOUCHES, "| MobileClient, PortalClient |"),),
    "check 8, withdrawn row": ((
        "| I2 | Raise on order: an order raises an invoice | vertical (B1) | | InvoiceManager, OrderAccess |",
        "| I2 | Raise on order: an order raises an invoice | vertical (B1) | | InvoiceManager, LedgerAccess |",
    ),),
    "check 10": ((I3_TOUCHES, "| OrderAccess, PortalClient |"),),
    "check 11": (("at most 2 changed services", "at most 1 changed services"),),
    "check 12": (("| vertical (B2) |", "| foundation → I4 |"),),
    "check 13": ((I4_ORDER, I4_ORDER.replace("| I1 | 2 |", "| I1 | 1 |")),),
    "check 14": ((I3_DEPENDS, "PortalClient | I1, I2 | 3 |"),),
    "check 15 (malformed Kind), form": (("| vertical (B2) |", "| vertical B2 |"),),
    "check 15 (malformed Kind), unknown behaviour": (("| vertical (B2) |", "| vertical (B9) |"),),
    "check 15 (malformed Kind), unknown row": ((I1_KIND, "| foundation → I2, I3, I9 |"),),
    "check 15 (malformed Kind), cross-map foundation": ((I1_KIND, "| foundation → I2, billing:I3 |"),),
    "check 16": ((MANAGER_CALLS, "| I1 | InvoiceAccess, OrderAccess, Clock, TaxAccess |"),),
    "check 16, a service naming itself": ((ORDER_ROW, "| OrderAccess | ResourceAccess | | | OrderAccess |"),),
    "check 16, a Manager naming itself queued": ((MANAGER_CALLS, "| I1 | InvoiceAccess, OrderAccess, Clock, InvoiceManager (queued) |"),),
    "check 16, a Manager naming itself unqueued": ((MANAGER_CALLS, "| I1 | InvoiceAccess, OrderAccess, Clock, InvoiceManager |"),),
    "check 17": ((CLOCK_ROW, "| Clock | | | | |"),),
    "check 18": (("| OrderAccess | ResourceAccess | | | none |", "| OrderAccess | ResourceAccess | | | |"),),
    "check 19": ((CLOCK_ROW, "| Clock | Utility | | | none |"),),
    "check 20 (composition rules), Client calls ResourceAccess": ((PORTAL_ROW, "| PortalClient | Client | | | InvoiceAccess |"),),
    "check 20 (composition rules), call up": (("| where invoices are stored | I1 | none |", "| where invoices are stored | I1 | InvoiceManager |"),),
    "check 20 (composition rules), ResourceAccess sideways": (("| where invoices are stored | I1 | none |", "| where invoices are stored | I1 | OrderAccess |"),),
    "check 20 (composition rules), queued into ResourceAccess": ((MANAGER_CALLS, "| I1 | InvoiceAccess (queued), OrderAccess, Clock |"),),
    "check 20 (composition rules), Manager to Manager unqueued": ((CLOCK_ROW, "| Clock | Manager | | | |"),),
    "check 20 (composition rules), Utility calls Manager": ((CLOCK_ROW, "| Clock | Utility | | | InvoiceManager |"), ("| I4 | Raise on delivery: a delivery raises an invoice | vertical (B1) | | InvoiceManager, OrderAccess |", "| I4 | Raise on delivery: a delivery raises an invoice | vertical (B1) | | Clock, OrderAccess |")),
    "check 21": ((PORTAL_ROW, "| PortalClient | Client | | | InvoiceManager, Clock |"), (CLOCK_ROW, "| Clock | Utility | what time it is | I4 | none |"), (STORE, STORE + "\n| Clock | Time | now | | Instant | |"), ("| I4 | Raise on delivery: a delivery raises an invoice | vertical (B1) | | InvoiceManager, OrderAccess |", "| I4 | Raise on delivery: a delivery raises an invoice | vertical (B1) | | Clock, OrderAccess |")),
    "check 22, new service without operations": (("| InvoiceAccess | InvoiceStore " + STORE + "\n", ""), ("| InvoiceAccess | InvoiceStore " + FIND + "\n", "")),
    "check 22, operations on a referenced row": ((STORE, STORE + "\n| Clock | Time | now | | Instant | |"),),
    "check 22, operations on a Client": ((STORE, STORE + "\n| PortalClient | Portal | show invoices | InvoiceQuery | InvoicePage | |"),),
    "check 23, type pair the Layer doesn't allow": ((FIND, "| find invoices | InvoiceSpec | InvoiceRows | Facts→Plan |"),),
    "check 23, blank type pair on a Manager": ((RAISE, "| raise invoice | DeliveryCommand | InvoiceResult | |"),),
    "check 23, Spec with an Output": ((STORE, "| store invoice | InvoiceSpec | InvoiceRows | Spec |"),),
    "check 23, blank Output without Spec": ((FIND, "| find invoices | InvoiceSpec | | Spec→Rows |"),),
    "check 31, a capital": ((RAISE, RAISE.replace("raise", "Raise")),),
    "check 31, an underscore": ((STORE, STORE.replace("store invoice", "store_invoice")),),
    "check 31, a hyphen": ((FIND, FIND.replace("find invoices", "find-invoices")),),
    "check 31, two spaces": ((FIND, FIND.replace("find invoices", "find  invoices")),),
    "check 31, a word starting with a digit": ((FIND, FIND.replace("find invoices", "find 2invoices")),),
    "check 31, a name on two contracts of one service": ((RAISE, RAISE + "\n| InvoiceManager | Billing " + RAISE),),
}

# check 21 generalizes check 9 to callers: an introducer moved after its callers' rows breaks both.
FAILING_TOGETHER = {
    "check 9": ((("| how an invoice is raised | I1 |", "| how an invoice is raised | I4 |"),), {"check 9", "check 21"}),
}


@pytest.mark.parametrize("case", FAILING)
def test_each_check_fails_alone(case: str, make_document, validate) -> None:
    result = validate(make_document(*FAILING[case]))

    assert _checks(result) == {case.split(",")[0]}, [failure.line() for failure in result.failures]


@pytest.mark.parametrize("case", FAILING_TOGETHER)
def test_checks_that_fail_together(case: str, make_document, validate) -> None:
    edits, expected = FAILING_TOGETHER[case]

    assert _checks(validate(make_document(*edits))) == expected


def test_version_1_fails_back_to_wayfinder(make_document, validate) -> None:
    result = validate(make_document(*FAILING["check 6, version 1"]))

    assert [failure.reason for failure in result.failures] == [
        "format `wayfinder-design/1` is unknown; expected `wayfinder-design/2`"
    ]


def test_withdrawn_row_may_name_a_behaviour_no_longer_in_destination(make_document, validate) -> None:
    result = validate(make_document((
        "| vertical (B1) | | InvoiceManager, OrderAccess | I1 | 2 | scratch:wayfinder/billing/03-invoice-trigger.md | r1, withdrawn r2 |",
        "| vertical (B7) | | InvoiceManager, OrderAccess | I1 | 2 | scratch:wayfinder/billing/03-invoice-trigger.md | r1, withdrawn r2 |",
    )))

    assert result.valid


def test_a_service_touched_only_by_a_withdrawn_row_still_declares(make_document, validate) -> None:
    withdrawn = validate(make_document(("04-portal.md | r1 |", "04-portal.md | r1, withdrawn r2 |")))
    blank = validate(make_document(
        ("04-portal.md | r1 |", "04-portal.md | r1, withdrawn r2 |"), (PORTAL_ROW, "| PortalClient | Client | | | |"),
    ))

    assert withdrawn.valid
    assert [(f.check, f.row) for f in blank.failures] == [("check 18", "PortalClient")]


def test_queued_manager_to_manager_and_utility_to_utility_calls_are_legal(make_document, validate) -> None:
    result = validate(make_document(
        (MANAGER_CALLS, "| I1 | InvoiceAccess, OrderAccess, Clock, DunningManager (queued) |"),
        (CLOCK_ROW, CLOCK_ROW + "\n| DunningManager | Manager | | | |"),
    ))

    assert result.valid


def test_cross_map_dependency_is_left_to_the_board_checks(make_document, validate) -> None:
    result = validate(make_document((I3_DEPENDS, "PortalClient | I1, shipping:I2 | 3 |")))

    assert result.valid


def test_dependency_on_a_row_not_in_the_table_fails_check_7(make_document, validate) -> None:
    result = validate(make_document((I3_DEPENDS, "PortalClient | I1, I9 | 3 |")))

    assert [(f.check, f.row) for f in result.failures] == [("check 7", "I3")]


def test_several_defects_are_all_reported_in_check_order(make_document, validate) -> None:
    result = validate(make_document(
        (I3_DEPENDS, "PortalClient | I1, I2 | 3 |"),
        (I3_TOUCHES, "| MobileClient, PortalClient |"),
        (I4_ORDER, I4_ORDER.replace("| I1 | 2 |", "| I1 | 1 |")),
        ("| vertical (B2) |", "| vertical (B9) |"),
        (FIND, "| find invoices | InvoiceSpec | | Spec→Rows |"),
        (PORTAL_ROW, "| PortalClient | Client | | | InvoiceAccess |"),
    ))

    assert [(f.check, f.row) for f in result.failures] == [
        ("check 8", "I3"),
        ("check 13", "I4"),
        ("check 14", "I3"),
        ("check 15 (malformed Kind)", "I3"),
        ("check 20 (composition rules)", "PortalClient"),
        ("check 23", "InvoiceAccess.find invoices"),
    ]


def test_check_6_stops_before_the_body_is_read(make_document, validate) -> None:
    result = validate(make_document((STATUS, "status: revising"), ("## Services", "## Servicez")))

    assert _checks(result) == {"check 6"}


def test_fix_routes_document_defects_to_wayfinder(make_document, validate) -> None:
    for edit in (FAILING["check 8"], FAILING["check 14"], FAILING["check 23, Spec with an Output"]):
        failure = validate(make_document(*edit)).failures[0]

        assert failure.fix == "revise the map in wayfinder and Publish again (wayfinder's Publish checks missed this)"


def _operations(count: int) -> str:
    return "".join(f"\n| InvoiceAccess | InvoiceStore | file invoice v{n} | InvoiceSpec | | Spec |" for n in range(count))


@pytest.mark.parametrize(("extra", "expected"), [
    (9, []),
    (10, ["contract `InvoiceStore` has 12 operations (12–19)"]),
    (18, ["contract `InvoiceStore` has 20 operations (20 or more)"]),
])
def test_operation_count_warns_at_12_and_again_at_20(extra, expected, make_document, validate) -> None:
    result = validate(make_document((FIND, FIND + _operations(extra))))

    assert result.valid
    assert [line.split(" · ")[2].split(";")[0] for line in result.warnings] == expected
    assert all(line.startswith("warning (operation count) · InvoiceAccess · ") for line in result.warnings)


def _contracts(count: int) -> str:
    return "".join(f"\n| InvoiceAccess | Extra{n} | file invoice v{n} | InvoiceSpec | | Spec |" for n in range(count))


@pytest.mark.parametrize(("extra", "expected"), [
    (1, []),
    (2, ["has 3 contracts (`InvoiceStore`, `Extra0`, `Extra1`)"]),
    (3, ["has 4 contracts (`InvoiceStore`, `Extra0`, `Extra1`, `Extra2`)"]),
])
def test_contract_count_warns_at_3(extra, expected, make_document, validate) -> None:
    result = validate(make_document((FIND, FIND + _contracts(extra))))

    assert result.valid
    assert [line.split(" · ")[2].split(";")[0] for line in result.warnings] == expected
    assert all(line.startswith("warning (contract count) · InvoiceAccess · ") for line in result.warnings)


def test_crud_verb_warns(make_document, validate) -> None:
    result = validate(make_document((STORE, "| create invoice | InvoiceSpec | | Spec |"), (FIND, "| get invoices | InvoiceSpec | InvoiceRows | Spec→Rows |")))

    assert result.valid
    assert [line.split(" · ")[:2] for line in result.warnings] == [
        ["warning (CRUD verb)", "InvoiceAccess"], ["warning (CRUD verb)", "InvoiceAccess"],
    ]
    assert "`create`" in result.warnings[0]


def test_manager_with_only_query_operations_warns_as_expendable(make_document, validate) -> None:
    result = validate(make_document((RAISE, "| find raised | InvoiceQuery | InvoiceResult | Query→Result |")))

    assert result.valid
    assert [line.split(" · ")[:2] for line in result.warnings] == [["warning (expendable Manager)", "InvoiceManager"]]


def test_warnings_reach_the_report_without_blocking(make_document, make_fake_squadra) -> None:
    from design_to_board_manager import build_manager

    make_fake_squadra({})
    result = build_manager().dry_run(str(make_document((STORE, "| create invoice | InvoiceSpec | | Spec |"))), 1)

    assert result.failures == ()
    assert result.notes[0].startswith("warning (CRUD verb) · InvoiceAccess · ")


def test_check_22_reports_contracts_only_services_in_table_order(make_document, validate) -> None:
    result = validate(make_document(
        (STORE, STORE + "\n| Zeta | Z | settle z | ZSpec | | |\n| Alpha | A | settle a | ASpec | | |"),
        (CLOCK_ROW, CLOCK_ROW + "\n| Zeta | Utility | | | |\n| Alpha | Utility | | | |"),
    ))

    assert [(f.check, f.row) for f in result.failures if f.check == "check 22"] == [("check 22", "Zeta"), ("check 22", "Alpha")]


def test_a_new_client_needs_no_contracts_rows(make_document, validate) -> None:
    """T2-D32: a Client has no contracts, so check 22 asks a new one for none."""
    result = validate(make_document((PORTAL_ROW, "| PortalClient | Client | how invoices are shown | I3 | InvoiceManager |")))

    assert result.valid, [failure.line() for failure in result.failures]


def test_a_client_with_contracts_rows_fails_once(make_document, validate) -> None:
    """One finding however many rows there are; check 23 has no type pair to ask a Client for."""
    result = validate(make_document((STORE, STORE
        + "\n| PortalClient | Portal | show invoices | InvoiceQuery | InvoicePage | Query→Result |"
        + "\n| PortalClient | Portal | pay invoice | PayCommand | | |")))

    assert [(f.check, f.row, f.reason) for f in result.failures] == [
        ("check 22", "PortalClient", "is a Client but has Contracts rows; a Client has no contracts"),
    ]


@pytest.mark.parametrize("edit", [
    (ORDER_ROW, "| OrderAccess | ResourceAccess | | | OrderAccess |"),
    (MANAGER_CALLS, "| I1 | InvoiceAccess, OrderAccess, Clock, InvoiceManager |"),
])
def test_a_self_named_call_fails_exactly_once(edit, make_document, validate) -> None:
    """T2-D31 (3): a malformed declaration, not a call edge, so check 20 has nothing to add."""
    result = validate(make_document(edit))

    assert [f.check for f in result.failures] == ["check 16"]
    assert "names the service itself" in result.failures[0].reason


def test_check_20_names_the_call_up(make_document, validate) -> None:
    result = validate(make_document(*FAILING["check 20 (composition rules), call up"]))

    assert result.failures[0].reason == "calls `InvoiceManager`: ResourceAccess→Manager is a call up or sideways"


@pytest.mark.parametrize("name", ["update order", "get invoice", "create", "delete2 order"])
def test_crud_verb_warns_on_each_verb(name, make_document, validate) -> None:
    result = validate(make_document((STORE, f"| {name} | InvoiceSpec | | Spec |")))

    assert result.valid
    assert [line.split(" · ")[0] for line in result.warnings] == ["warning (CRUD verb)"]


@pytest.mark.parametrize("name", ["getter invoice", "settle invoice", "updater"])
def test_crud_verb_ignores_words_that_only_start_like_one(name, make_document, validate) -> None:
    assert validate(make_document((STORE, f"| {name} | InvoiceSpec | | Spec |"))).warnings == ()


def test_check_31_allows_digits_after_a_word_s_first_letter(make_document, validate) -> None:
    """T2-D21 (6): `capture co2` is a legal operation name; the target language is plumb's concern."""
    assert validate(make_document((FIND, FIND.replace("find invoices", "capture co2 v2")))).valid


def test_check_31_names_both_contracts_of_a_repeated_operation(make_document, validate) -> None:
    result = validate(make_document(*FAILING["check 31, a name on two contracts of one service"]))

    assert [(f.row, f.reason) for f in result.failures] == [
        ("InvoiceManager.raise invoice", "on `Billing` repeats `raise invoice` on `Invoicing`; operation names are unique per service"),
    ]


def test_check_31_reports_a_repeat_hidden_by_a_bad_shape_in_one_pass(make_document, validate) -> None:
    edit = (RAISE, RAISE + "\n| InvoiceManager | Billing " + RAISE.replace("raise invoice", "Raise_invoice"))
    result = validate(make_document(edit))

    assert [f.reason.split(";")[0] for f in result.failures] == [
        "isn't lowercase ASCII words (a letter, then letters or digits) separated by single spaces",
        "on `Billing` repeats `raise invoice` on `Invoicing`",
    ]
