import pytest

# make_document, validate
# are provided by tests/conftest.py

# Each edit takes the document outside DESIGN-FORMAT's grammar.
GRAMMAR = {
    "no front matter": (("---\nformat", "format"),),
    "unknown front matter key": (("revision: 2", "revision: 2\nowner: rich"),),
    "missing front matter key": (("changed: [Increments]\n", ""),),
    "unknown status": (("status: cleared", "status: done"),),
    "changed names an unknown section": (("changed: [Increments]", "changed: [Tickets]"),),
    "changed on revision 1": (("revision: 2", "revision: 1"), ("| r1, withdrawn r2 |", "| r1 |"), ("| r2 |", "| r1 |")),
    "missing section": (("## Decisions", "## Notes"),),
    "sections out of order": (("## Services", "## Rulez"),),
    "text outside a section": (("# Billing", "# Billing\nstray text"),),
    "bad behaviour line": (("- B2: A customer", "- Behaviour 2: A customer"),),
    "unknown column": (("| ID | Increment | Kind |", "| ID | Increment | Type |"),),
    "row with too few cells": (("PortalClient | Client | | |", "PortalClient | Client | |"),),
    "unknown layer": (("| OrderAccess | ResourceAccess |", "| OrderAccess | Repository |"),),
    "new service without Encapsulates": (("| where invoices are stored | I1 |", "| | I1 |"),),
    "bad row ID": (("| I3 | Invoice list", "| 3 | Invoice list"),),
    "increment without intent": (("| Invoice list: customers list their invoices |", "| Invoice list |"),),
    "bad Depends on entry": (("PortalClient | I1 | 3 |", "PortalClient | step 1 | 3 |"),),
    "bad Order": (("PortalClient | I1 | 3 |", "PortalClient | I1 | third |"),),
    "Decided by not a scratch ref": (("| 3 | scratch:wayfinder/billing/04-portal.md |", "| 3 | 04-portal.md |"),),
    "blank Published": (("| scratch:wayfinder/billing/04-portal.md | r1 |", "| scratch:wayfinder/billing/04-portal.md | |"),),
    "Published after the revision": (("| scratch:wayfinder/billing/04-portal.md | r1 |", "| scratch:wayfinder/billing/04-portal.md | r3 |"),),
    "no integration rule": (("- Rule: at most 2 changed services (new or modified) per increment.\n", ""),),
    "rules line that is neither": (("- Assumption: at most 2", "- at most 2"),),
    "version-1 Services header": (("| Introduced in | Calls |", "| Introduced in |"),),
    "missing Contracts": (("## Contracts", "## Operations"),),
    "Calls entry with a bad mark": (("| I1 | InvoiceAccess, OrderAccess, Clock |", "| I1 | InvoiceAccess, OrderAccess (async), Clock |"),),
    "Calls names a callee twice": (("| I1 | InvoiceAccess, OrderAccess, Clock |", "| I1 | InvoiceAccess, OrderAccess, InvoiceAccess |"),),
    "unknown type pair": (("| InvoiceRows | Spec→Rows |", "| InvoiceRows | Spec→Plan |"),),
    "Contracts row without an operation": (("| find_invoices |", "| |"),),
    "repeated operation": (("| find_invoices |", "| store_invoice |"), ("| InvoiceRows | Spec→Rows |", "| | Spec |")),
    "v2-from not after revision 1": (("revision: 2", "revision: 2\nv2-from: 1"),),
    "v2-from after the revision": (("revision: 2", "revision: 2\nv2-from: 3"),),
    "Proving path without IDs": (("- Proving path: invoicing, I1–I4", "- Proving path: invoicing"),),
    "Proving path with a backwards range": (("- Proving path: invoicing, I1–I4", "- Proving path: invoicing, I4–I1"),),
    "two Proving path lines": (("- Proving path: invoicing, I1–I4", "- Proving path: invoicing, I1–I4\n- Proving path: portal, I3"),),
}


def test_v2_fields_are_read(make_document, read_document) -> None:
    document = read_document(make_document(("revision: 2", "revision: 2\nv2-from: 2")))

    assert document.front_matter.v2_from == 2
    assert document.proving_path == ("I1", "I2", "I3", "I4")
    manager = document.services[0]
    assert [(call.callee, call.queued) for call in manager.calls] == [("InvoiceAccess", False), ("OrderAccess", False), ("Clock", False)]
    assert document.services[1].calls == ()
    assert document.services[4].calls is None
    assert [(op.operation, op.type_pair, op.output) for op in document.operations[2:]] == [
        ("store_invoice", "Spec", ""), ("find_invoices", "Spec→Rows", "InvoiceRows"),
    ]
    assert {row.pulse for row in document.increments} == {""}


def test_blank_layer_is_left_to_check_17(make_document, validate) -> None:
    result = validate(make_document(("| Clock | Utility | | | |", "| Clock | | | | |")))

    assert [failure.check for failure in result.failures] == ["check 17"]


@pytest.mark.parametrize("case", GRAMMAR)
def test_reader_rejects_anything_outside_the_grammar(case: str, make_document, validate) -> None:
    result = validate(make_document(*GRAMMAR[case]))

    assert result.failures
    assert {failure.check for failure in result.failures} == {"grammar"}


def test_grammar_failures_are_all_collected(make_document, validate) -> None:
    result = validate(make_document(*GRAMMAR["unknown layer"], *GRAMMAR["bad Order"], *GRAMMAR["blank Published"]))

    assert [f.row for f in result.failures] == ["line 29", "line 48", "line 48"]


def test_proving_path_naming_a_row_not_in_increments_fails(make_document, validate) -> None:
    result = validate(make_document(("- Proving path: invoicing, I1–I4", "- Proving path: invoicing, I1–I4, I9")))

    assert [(f.check, f.reason) for f in result.failures] == [
        ("grammar", "the proving path names I9, which isn't in Increments"),
    ]


def test_proving_path_failure_is_collected_with_other_grammar_failures(make_document, validate) -> None:
    result = validate(make_document(
        *GRAMMAR["unknown layer"], ("- Proving path: invoicing, I1–I4", "- Proving path: invoicing, I1–I4, I9"),
    ))

    reasons = [f.reason for f in result.failures]
    assert len(reasons) == 2
    assert "the proving path names I9, which isn't in Increments" in reasons
