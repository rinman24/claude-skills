"""DESIGN-FORMAT's checks 5–29 and 31 on a read document, and its warnings. Pure; every failure is collected (DB-D6).

Checks 5 and 7–14 judge live rows, except where a check is about withdrawn rows.
The pulse checks 24–29 judge live pulsed rows: not on the proving path and not
published before `v2-from`; those rows are skipped as `Depends on` targets too.
Same-map `Depends on` edges only: a `<map>:<ID>` predecessor is a board check.
"Depends on" is the transitive relation: a row depends on every row it can
reach through `Depends on` edges, which is check 9's and check 21's path.
Warnings block nothing; they are report lines.
"""

from __future__ import annotations

import re
from collections import defaultdict

from contracts import (
    BEHAVIOURS,
    CLIENT,
    ENGINE,
    FORMAT,
    MANAGER,
    PULSE_TOUCHES,
    PULSES,
    RESOURCE_ACCESS,
    TYPE_PAIRS_BY_LAYER,
    UTILITY,
    Call,
    DesignDocument,
    Failure,
    FrontMatter,
    IncrementRow,
    Operation,
    Service,
    TypePair,
)

MISSED_BY_PUBLISH = "wayfinder's Publish checks missed this"
VERTICAL = re.compile(r"vertical \((B[1-9]\d*)\)")
FOUNDATION = re.compile(r"foundation → (I[1-9]\d*(?:, I[1-9]\d*)*)")

WARNING = "warning"
WARNING_FIX = "consider revising the map in wayfinder; this blocks nothing"
CONTRACTS_GUIDELINE = "one or two"
CONTRACTS_WARN_AT = 3
OPERATIONS_GUIDELINE = "3–5"
OPERATIONS_WARN_AT = 12
OPERATIONS_WARN_AGAIN_AT = 20
# DB-D19's "business verbs, not CRUD": an operation whose first word is one of these.
CRUD_VERBS = frozenset({"create", "read", "update", "delete", "insert", "upsert", "select", "get", "set", "put", "patch"})
# The leading word: an all-caps run before a capitalised word, `_`, a digit or the end (`GETInvoice`, `UPDATE_ORDER`),
# else a letter and its lower-case run (`createInvoice`, `Create`).
FIRST_WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z]|_|\d|$)|[A-Za-z][a-z]*")
# An operation name (check 31, T2-D21 (6)): words of a lowercase ASCII letter then lowercase letters or digits,
# separated by single spaces. It maps one-to-one to an identifier and back; the target language is plumb's concern.
OPERATION_NAME = re.compile(r"[a-z][a-z0-9]*(?: [a-z][a-z0-9]*)*")

EXECUTION_COMPLEXITY_LIMIT = 12
MANAGER_LIMIT = 3
SPLIT = "split the map per subsystem"
# A `Pulse` value: a layer pulse, numbered from 2 only on Utilities and Managers, or Behaviours (check 24).
PULSE = re.compile(r"(Utilities|Managers)(?: ([2-9]|[1-9]\d+))?|Resources|ResourceAccess|Engines|Clients|Behaviours")
NUMBERED_LAYERS = {"Utilities": UTILITY, "Managers": MANAGER}

# The callee Layers each caller Layer may call directly (check 20); a queued call is Manager→Manager only.
CALLABLE = {
    CLIENT: {MANAGER, UTILITY},
    MANAGER: {ENGINE, RESOURCE_ACCESS, UTILITY},
    ENGINE: {RESOURCE_ACCESS, UTILITY},
    RESOURCE_ACCESS: {UTILITY},
    UTILITY: {UTILITY},
}


def _fix(check: int) -> str:
    """Publish runs every check before `cleared`, so any failure here is one it missed."""
    return f"revise the map in wayfinder and Publish again ({MISSED_BY_PUBLISH})"


def _failure(check: int, row: str, reason: str, name: str | None = None) -> Failure:
    label = f"check {check}" + (f" ({name})" if name else "")
    return Failure(label, row, reason, _fix(check))


class DocumentChecksEngine:
    def check_front_matter(self, front_matter: FrontMatter) -> list[Failure]:
        """Check 6: `format` is known and `status` is `cleared`."""
        failures = []
        if front_matter.format != FORMAT:
            failures.append(_failure(6, "front matter", f"format `{front_matter.format}` is unknown; expected `{FORMAT}`"))
        if front_matter.status != "cleared":
            failures.append(_failure(6, "front matter", f"status is `{front_matter.status}`, not `cleared`"))
        return failures

    def check_document(self, document: DesignDocument) -> list[Failure]:
        """Checks 5, 7–29 and 31, in check order, rows in table order."""
        rows = {row.id: row for row in document.increments}
        live = [row for row in document.increments if row.live]
        reach = _reachability(rows)
        services = {service.name: service for service in document.services}
        failures: list[Failure] = []
        failures += self._check_5(live, services)
        failures += self._check_7(document.increments)
        failures += self._check_8(document)
        failures += self._check_9(document, rows, live, reach)
        failures += self._check_10(live, reach)
        failures += self._check_11(document, live)
        failures += self._check_12(rows, live, reach)
        failures += self._check_13(rows, live)
        failures += self._check_14(rows, live)
        failures += self._check_15(document, rows)
        failures += self._check_16(document, services)
        failures += self._check_17(document)
        failures += self._check_18_19(document)
        failures += self._check_20(document, services)
        failures += self._check_21(document, services, rows, live, reach)
        failures += self._check_22(document)
        failures += self._check_23(document, services)
        failures += _PulseChecks(document, services, live).failures()
        failures += self._check_31(document)
        return failures

    def _check_5(self, live: list[IncrementRow], services: dict[str, Service]) -> list[Failure]:
        """(a) Execution complexity over live rows, proving path and pre-v2 rows included; (b) Managers from live
        rows' `Touches` only: a Manager only a withdrawn row touches doesn't count (T2-D11 (2), T2-D12 (5))."""
        failures: list[Failure] = []
        complexity = execution_complexity(live)
        if complexity > EXECUTION_COMPLEXITY_LIMIT:
            failures.append(_failure(
                5, "Increments",
                f"the live rows' execution complexity is {complexity}; the limit is {EXECUTION_COMPLEXITY_LIMIT}: {SPLIT}",
                "execution complexity",
            ))
        managers = sorted({
            name for row in live for name in row.touches if name in services and services[name].layer == MANAGER
        })
        if len(managers) > MANAGER_LIMIT:
            failures.append(_failure(
                5, "Increments",
                f"the live rows touch {len(managers)} Managers ({', '.join(managers)}); the limit is {MANAGER_LIMIT}: {SPLIT}",
                "Managers",
            ))
        return failures

    def warnings(self, document: DesignDocument) -> list[str]:
        """Contract count per service (T2-D31 (2)), operation count per contract, CRUD verbs, the all-Query→Result Manager
        and stranded callees (T2-D16); report lines, in that order."""
        lines: list[str] = []
        by_contract: dict[tuple[str, str], int] = defaultdict(int)
        for operation in document.operations:
            by_contract[(operation.service, operation.contract)] += 1
        contracts: dict[str, list[str]] = defaultdict(list)
        for service, contract in by_contract:
            contracts[service].append(contract)
        for service, names in contracts.items():
            if len(names) >= CONTRACTS_WARN_AT:
                listed = ", ".join(f"`{name}`" for name in names)
                reason = f"has {len(names)} contracts ({listed}); the guideline is {CONTRACTS_GUIDELINE} per service"
                lines.append(Failure(f"{WARNING} (contract count)", service, reason, WARNING_FIX).line())
        for (service, contract), count in by_contract.items():
            if count >= OPERATIONS_WARN_AT:
                level = (f"{OPERATIONS_WARN_AGAIN_AT} or more" if count >= OPERATIONS_WARN_AGAIN_AT
                         else f"{OPERATIONS_WARN_AT}–{OPERATIONS_WARN_AGAIN_AT - 1}")
                reason = (f"contract `{contract}` has {count} operations ({level}); "
                          f"the guideline is {OPERATIONS_GUIDELINE} per contract")
                lines.append(Failure(f"{WARNING} (operation count)", service, reason, WARNING_FIX).line())
        for operation in document.operations:
            word = FIRST_WORD.match(operation.operation)
            if word and word.group(0).lower() in CRUD_VERBS:
                reason = f"operation `{operation.operation}` starts with the CRUD verb `{word.group(0)}`; name the business verb"
                lines.append(Failure(f"{WARNING} (CRUD verb)", operation.service, reason, WARNING_FIX).line())
        for service in document.services:
            pairs = [op.type_pair for op in document.operations if op.service == service.name]
            if service.layer == MANAGER and pairs and all(pair == TypePair.QUERY_TO_RESULT for pair in pairs):
                reason = (f"every operation is {TypePair.QUERY_TO_RESULT}: a Manager with no state change to sequence "
                          "is probably expendable, a pass-through to its ResourceAccess")
                lines.append(Failure(f"{WARNING} (expendable Manager)", service.name, reason, WARNING_FIX).line())
        lines += self._stranded_callees(document)
        return lines

    def _stranded_callees(self, document: DesignDocument) -> list[str]:
        """T2-D16: once per (caller, stranded callee) pair, when a live row touches the caller. The call holds only if
        the withdrawn introducer was delivered, which the document doesn't record (T2-D12 (7))."""
        rows = {row.id: row for row in document.increments}
        services = {service.name: service for service in document.services}
        lines: list[str] = []
        for caller in document.services:
            touching = [row.id for row in document.increments if row.live and caller.name in row.touches]
            if not touching:
                continue
            for call in caller.calls or ():
                callee = services.get(call.callee)
                introducer = callee.introduced_in if callee else None
                if introducer is None or introducer not in rows or rows[introducer].live:
                    continue
                reason = (f"calls `{call.callee}`, whose introducer {introducer} is withdrawn; live "
                          f"{', '.join(touching)} touch{'es' if len(touching) == 1 else ''} `{caller.name}`, "
                          f"so this holds only if {introducer} was delivered")
                lines.append(Failure(f"{WARNING} (stranded callee)", caller.name, reason, WARNING_FIX).line())
        return lines

    def _check_16(self, document: DesignDocument, services: dict[str, Service]) -> list[Failure]:
        """Every `Calls` entry resolves to another service. A self-named entry is a malformed declaration, not a call
        edge (T2-D31 (3)), so checks 20 and 28 skip it."""
        failures: list[Failure] = []
        for service in document.services:
            for call in service.calls or ():
                if call.callee == service.name:
                    failures.append(_failure(16, service.name, "Calls names the service itself; list only the other services it calls"))
                elif call.callee not in services:
                    failures.append(_failure(16, service.name, f"Calls names `{call.callee}`, which has no Services row"))
        return failures

    def _check_17(self, document: DesignDocument) -> list[Failure]:
        return [_failure(17, service.name, "has no Layer") for service in document.services if not service.layer]

    def _check_18_19(self, document: DesignDocument) -> list[Failure]:
        failures: list[Failure] = []
        for service in document.services:
            declaring = document.declaring(service)
            if declaring and service.calls is None:
                failures.append(_failure(
                    18, service.name, "is a declaring row with a blank Calls; write `none` if it calls nothing",
                ))
            elif not declaring and service.calls is not None:
                failures.append(_failure(
                    19, service.name, "is a referenced row (neither introduced nor touched) but its Calls isn't blank",
                ))
        return sorted(failures, key=lambda failure: failure.check)

    def _check_20(self, document: DesignDocument, services: dict[str, Service]) -> list[Failure]:
        failures: list[Failure] = []
        for service in document.services:
            for call in service.calls or ():
                callee = services.get(call.callee)
                if call.callee == service.name or callee is None or not service.layer or not callee.layer:
                    continue  # checks 16 and 17
                reason = _composition_breach(service.layer, callee.layer, call)
                if reason:
                    failures.append(_failure(20, service.name, f"calls `{call.callee}`: {reason}", "composition rules"))
        return failures

    def _check_21(self, document: DesignDocument, services, rows, live, reach) -> list[Failure]:
        """A stranded callee (its introducer withdrawn) asks for nothing (T2-D16): the dependency is either met by
        delivered history or impossible to meet, and the document can't tell which (T2-D12 (7)). A dependency on the
        withdrawn introducer would trip check 14. `warnings` reports the call instead when live work rests on it."""
        failures: list[Failure] = []
        for caller in document.services:
            for call in caller.calls or ():
                callee = services.get(call.callee)
                introducer = callee.introduced_in if callee else None
                if introducer is None or (introducer in rows and not rows[introducer].live):
                    continue
                for row in live:
                    if caller.name in row.touches and row.id != introducer and introducer not in reach[row.id]:
                        failures.append(_failure(
                            21, row.id,
                            f"touches `{caller.name}`, which calls new service `{call.callee}`, "
                            f"but doesn't depend on {introducer}, which introduces it",
                        ))
        return failures

    def _check_22(self, document: DesignDocument) -> list[Failure]:
        """A Client has no contracts, since no call edge reaches it (T2-D32): a new one needs no rows, and rows fail."""
        failures: list[Failure] = []
        with_operations = {operation.service for operation in document.operations}
        for service in document.services:
            if service.introduced_in is not None and service.layer != CLIENT and service.name not in with_operations:
                failures.append(_failure(22, service.name, f"is new (Introduced in {service.introduced_in}) but has no Contracts rows"))
        declaring = {service.name for service in document.services if document.declaring(service)}
        clients = {service.name for service in document.services if service.layer == CLIENT}
        for name in dict.fromkeys(operation.service for operation in document.operations):
            if name in clients:
                failures.append(_failure(22, name, "is a Client but has Contracts rows; a Client has no contracts"))
            elif name not in declaring:
                failures.append(_failure(22, name, "has Contracts rows but no declaring row in Services"))
        return failures

    def _check_23(self, document: DesignDocument, services: dict[str, Service]) -> list[Failure]:
        failures: list[Failure] = []
        for operation in document.operations:
            service = services.get(operation.service)
            if service is not None and service.layer == CLIENT:
                continue  # check 22
            where = f"{operation.service}.{operation.operation}"
            if service is not None and service.layer:
                allowed = TYPE_PAIRS_BY_LAYER[service.layer]
                if operation.type_pair is None and allowed:
                    pairs = " or ".join(allowed)
                    failures.append(_failure(23, where, f"has no Type pair; a {service.layer} operation is {pairs}"))
                elif operation.type_pair is not None and operation.type_pair not in allowed:
                    expected = " or ".join(allowed) if allowed else "blank"
                    failures.append(_failure(
                        23, where, f"Type pair {operation.type_pair} isn't one a {service.layer} allows ({expected})",
                    ))
            if (operation.type_pair == TypePair.SPEC) != (not operation.output):
                reason = "Output must be blank for a Spec write" if operation.output else "Output is blank, which only a Spec write allows"
                failures.append(_failure(23, where, reason))
        return failures

    def _check_31(self, document: DesignDocument) -> list[Failure]:
        """Each operation's name has the format's shape, and is unique per service (T2-D21 (5): one class per service)."""
        failures: list[Failure] = []
        # Keyed on the name with case, `_` and `-` folded, so a repeat is reported in the same pass as a bad shape (DB-D6).
        first: dict[tuple[str, str], Operation] = {}
        for operation in document.operations:
            where = f"{operation.service}.{operation.operation}"
            if not OPERATION_NAME.fullmatch(operation.operation):
                failures.append(_failure(31, where, "isn't lowercase ASCII words (a letter, then letters or digits) "
                                                    "separated by single spaces"))
            key = (operation.service, " ".join(re.split(r"[\s_-]+", operation.operation.lower())))
            earlier = first.setdefault(key, operation)
            if earlier is not operation:
                failures.append(_failure(31, where, f"on `{operation.contract}` repeats `{earlier.operation}` on "
                                                    f"`{earlier.contract}`; operation names are unique per service"))
        return failures

    def _check_7(self, increments: tuple[IncrementRow, ...]) -> list[Failure]:
        failures: list[Failure] = []
        seen: set[str] = set()
        for row in increments:
            if row.id in seen:
                failures.append(_failure(7, row.id, f"ID {row.id} appears more than once"))
            seen.add(row.id)
        numbers = {row.number for row in increments}
        for number in range(1, max(numbers, default=0) + 1):
            if number not in numbers:
                failures.append(_failure(7, f"I{number}", f"I{number} is missing; a withdrawn row stays in the table"))
        for row in increments:
            for target in row.same_map_depends_on:
                if target not in seen:
                    failures.append(_failure(7, row.id, f"Depends on names {target}, which isn't in the table"))
        return failures

    def _check_8(self, document: DesignDocument) -> list[Failure]:
        """Withdrawn rows too: a service in any `Touches` has a declaring row (T2-D11 (1))."""
        declared = {service.name for service in document.services}
        return [
            _failure(8, row.id, f"Touches names `{name}`, which Services doesn't declare")
            for row in document.increments
            for name in row.touches
            if name not in declared
        ]

    def _check_9(self, document, rows, live, reach) -> list[Failure]:
        failures: list[Failure] = []
        for service in document.services:
            introducer = service.introduced_in
            if introducer is None:
                continue
            row = rows.get(introducer)
            if row is None or service.name not in row.touches:
                failures.append(_failure(
                    9, introducer,
                    f"`{service.name}` is Introduced in {introducer}, which isn't a row listing it in Touches",
                ))
                continue
            if not row.live:
                failures += [
                    _failure(
                        9, other.id,
                        f"touches `{service.name}`, which is stranded: its introducer {introducer} is withdrawn",
                    )
                    for other in live
                    if service.name in other.touches
                ]
                continue
            for other in live:
                if other.id != introducer and service.name in other.touches and introducer not in reach[other.id]:
                    failures.append(_failure(
                        9, other.id,
                        f"touches new service `{service.name}` but doesn't depend on {introducer}, which introduces it",
                    ))
        return failures

    def _check_10(self, live, reach) -> list[Failure]:
        failures: list[Failure] = []
        for i, first in enumerate(live):
            for second in live[i + 1:]:
                shared = sorted(set(first.touches) & set(second.touches))
                if shared and second.id not in reach[first.id] and first.id not in reach[second.id]:
                    failures.append(_failure(
                        10, f"{first.id}, {second.id}",
                        f"both touch `{shared[0]}` with no Depends on path between them",
                    ))
        return failures

    def _check_11(self, document: DesignDocument, live) -> list[Failure]:
        limit = document.max_changed_services
        return [
            _failure(11, row.id, f"touches {len(row.touches)} services; the rule allows at most {limit}")
            for row in live
            if len(row.touches) > limit
        ]

    def _check_12(self, rows, live, reach) -> list[Failure]:
        failures: list[Failure] = []
        for row in live:
            match = FOUNDATION.fullmatch(row.kind)
            if not match:
                continue
            for target in match.group(1).split(", "):
                named = rows.get(target)
                if named is not None and named.live and row.id not in reach[target]:
                    failures.append(_failure(12, row.id, f"is a foundation for {target}, which doesn't depend on it"))
        return failures

    def _check_13(self, rows, live) -> list[Failure]:
        failures: list[Failure] = []
        for row in live:
            for target in row.same_map_depends_on:
                dependency = rows.get(target)
                if dependency is not None and dependency.live and dependency.order >= row.order:
                    failures.append(_failure(
                        13, row.id,
                        f"Order {row.order} isn't after {target}'s Order {dependency.order}, which it depends on",
                    ))
        return failures

    def _check_14(self, rows, live) -> list[Failure]:
        return [
            _failure(14, row.id, f"depends on {target}, which is withdrawn")
            for row in live
            for target in row.same_map_depends_on
            if target in rows and not rows[target].live
        ]

    def _check_15(self, document: DesignDocument, rows) -> list[Failure]:
        """Every row's Kind; a withdrawn row's behaviour may have left Destination since it was published."""
        failures: list[Failure] = []
        for row in document.increments:
            kind = row.kind
            if not kind:
                continue
            vertical = VERTICAL.fullmatch(kind)
            foundation = FOUNDATION.fullmatch(kind)
            if vertical:
                if row.live and vertical.group(1) not in document.behaviours:
                    reason = f"`{kind}`: unknown behaviour {vertical.group(1)}; Destination doesn't list it"
                    failures.append(_failure(15, row.id, reason, "malformed Kind"))
            elif foundation:
                for target in foundation.group(1).split(", "):
                    if target not in rows:
                        reason = f"`{kind}`: unknown row {target}; the table doesn't list it"
                        failures.append(_failure(15, row.id, reason, "malformed Kind"))
            else:
                reason = f"`{kind}`: form isn't blank, `vertical (B<n>)` or `foundation → I<n>, …`"
                failures.append(_failure(15, row.id, reason, "malformed Kind"))
        return failures


def _composition_breach(caller: str, callee: str, call: Call) -> str | None:
    """Why the call edge breaks the composition rules, or None when it obeys them."""
    if call.queued:
        return None if caller == callee == MANAGER else "only a Manager→Manager call may be queued"
    if caller == callee == MANAGER:
        return "a Manager calls a Manager only queued"
    if callee in CALLABLE[caller]:
        return None
    if caller == CLIENT:
        return "Clients call only Managers and Utilities"
    if caller == callee:
        return f"no {caller}→{callee} call"
    return f"{caller}→{callee} is a call up or sideways"


def execution_complexity(live: list[IncrementRow]) -> int:
    """E − N + 2 over the live rows and their `Depends on` edges, with a virtual start feeding every row with no
    predecessor and a virtual end fed by every row with no successor (DESIGN-FORMAT, Pulses)."""
    if not live:
        return 0
    ids = {row.id for row in live}
    edges = {(row.id, target) for row in live for target in row.same_map_depends_on if target in ids}
    sources = sum(1 for row in live if not any(edge[0] == row.id for edge in edges))
    sinks = sum(1 for row in live if not any(edge[1] == row.id for edge in edges))
    return len(edges) + sources + sinks - (len(live) + 2) + 2


class _PulseChecks:
    """Checks 24–29 on one document: live pulsed rows, grouped by valid `Pulse`, in build order."""

    def __init__(self, document: DesignDocument, services: dict[str, Service], live: list[IncrementRow]) -> None:
        v2_from = document.front_matter.v2_from
        self.document = document
        self.services = services
        self.proving = set(document.proving_path)
        self.live = live
        self.pulsed = [
            row for row in live
            if row.id not in self.proving and (v2_from is None or row.published_in >= v2_from)
        ]
        groups: dict[str, list[IncrementRow]] = defaultdict(list)
        for row in self.pulsed:
            if PULSE.fullmatch(row.pulse):
                groups[row.pulse].append(row)
        self.groups = dict(groups)
        self.order = sorted(self.groups, key=_pulse_key)
        # Rows with a valid Pulse; check 24 reports the rest, and check 27 skips them as Kind entries and targets.
        self.grouped_ids = {row.id for rows in self.groups.values() for row in rows}

    def failures(self) -> list[Failure]:
        return (self._check_24() + self._check_25() + self._check_26() + self._check_27() + self._check_28()
                + self._check_29())

    def _milestones(self, pulse: str) -> list[IncrementRow]:
        return [row for row in self.groups[pulse] if _is_milestone(row)]

    def _check_24(self) -> list[Failure]:
        failures = [
            _failure(24, row.id, f"Pulse `{row.pulse}` isn't one DESIGN-FORMAT lists (a number only on Utilities or "
                                 "Managers, never 1)" if row.pulse else "has a blank Pulse")
            for row in self.pulsed
            if not PULSE.fullmatch(row.pulse)
        ]
        failures += [
            _failure(24, row.id, f"is on the proving path but has Pulse `{row.pulse}`; a proving-path row's is blank")
            for row in self.document.increments
            if row.id in self.proving and row.pulse
        ]
        return sorted(failures, key=lambda failure: _row_number(failure.row))

    def _check_25(self) -> list[Failure]:
        failures: list[Failure] = []
        for row in self.pulsed:
            if row.pulse not in self.groups or _is_milestone(row):
                continue
            layers = [self.services[name].layer if name in self.services else "" for name in row.touches]
            if not all(layers):
                continue  # checks 8 and 17
            layer, needs_one = PULSE_TOUCHES[_pulse_base(row.pulse)]
            allowed = len(layers) <= 1 and all(found == layer for found in layers) and (bool(layers) or not needs_one)
            if not allowed:
                wants = f"one {layer}" if needs_one else (f"at most one {layer}" if layer else "no service")
                touched = ", ".join(row.touches)
                failures.append(_failure(25, row.id, f"is in pulse {row.pulse}, whose rows touch {wants}, but touches {touched or 'nothing'}"))
        return failures

    def _check_26(self) -> list[Failure]:
        failures: list[Failure] = []
        for row in self.pulsed:
            if row.pulse not in self.groups or _is_milestone(row):
                continue
            same = {other.id for other in self.groups[row.pulse]}
            failures += [
                _failure(26, row.id, f"depends on {target}, which is in its own pulse {row.pulse}")
                for target in row.same_map_depends_on
                if target in same
            ]
        return failures

    def _check_27(self) -> list[Failure]:
        failures: list[Failure] = []
        for index, pulse in enumerate(self.order):
            rows = self.groups[pulse]
            if pulse == BEHAVIOURS:
                failures += self._behaviours_rows(rows)
            else:
                following = self.order[index + 1] if index + 1 < len(self.order) else None
                failures += self._layer_milestone(pulse, rows, following)
            previous = self._milestones(self.order[index - 1]) if index else []
            if index and len(previous) != 1:
                continue  # the previous pulse's milestone count is already reported
            allowed = {previous[0].id} if previous else set()
            own = {row.id for row in rows}  # check 26's
            for row in rows:
                extra = [
                    target for target in row.same_map_depends_on
                    if target in self.grouped_ids and target not in allowed and target not in own
                ]
                if extra:
                    wants = f"{previous[0].id}, the previous pulse's milestone" if previous else "proving-path rows"
                    failures.append(_failure(
                        27, row.id, f"is in pulse {pulse} and depends on {', '.join(extra)}; it may depend only on {wants}",
                    ))
        return failures

    def _behaviours_rows(self, rows: list[IncrementRow]) -> list[Failure]:
        failures: list[Failure] = []
        for row in rows:
            if row.name.startswith(f"{BEHAVIOURS} complete:"):
                failures.append(_failure(27, row.id, "is named as a pulse milestone, but the Behaviours pulse has none"))
            elif not VERTICAL.fullmatch(row.kind):
                failures.append(_failure(27, row.id, f"is a Behaviours row with Kind `{row.kind}`; it must be `vertical (B<n>)`"))
        return failures

    def _layer_milestone(self, pulse: str, rows: list[IncrementRow], following: str | None) -> list[Failure]:
        milestones = [row for row in rows if _is_milestone(row)]
        if len(milestones) != 1:
            named = ", ".join(row.id for row in milestones) or "none"
            return [_failure(27, pulse, f"has {len(milestones)} pulse milestones ({named}); a layer pulse has "
                                        f"exactly one, named `{pulse} complete: …`")]
        milestone = milestones[0]
        failures: list[Failure] = []
        if milestone.touches:
            failures.append(_failure(27, milestone.id, f"is a pulse milestone but touches {', '.join(milestone.touches)}"))
        missing = [row.id for row in rows if row is not milestone and row.id not in milestone.same_map_depends_on]
        if missing:
            failures.append(_failure(27, milestone.id, f"is {pulse}'s pulse milestone but doesn't depend on {', '.join(missing)}"))
        if following is None:
            if milestone.kind:  # the last layer pulse with no Behaviours rows: blank, and no layer milestone carries a behaviour
                failures.append(_failure(27, milestone.id, f"has Kind `{milestone.kind}`; it must be blank, since no pulse follows"))
            return failures
        foundation = FOUNDATION.fullmatch(milestone.kind)
        named = set(foundation.group(1).split(", ")) if foundation else set()
        expected = {row.id for row in self.groups[following] if not _is_milestone(row)}
        if named & self.grouped_ids != expected:
            wants = f"every increment of {following} ({', '.join(sorted(expected, key=_row_number))})"
            failures.append(_failure(27, milestone.id, f"has Kind `{milestone.kind}`; it must name {wants}"))
        return failures

    def _check_28(self) -> list[Failure]:
        failures: list[Failure] = []
        for base, layer in NUMBERED_LAYERS.items():
            numbers = {_pulse_key(pulse)[1] for pulse in self.order if _pulse_base(pulse) == base}
            failures += [
                _failure(28, _pulse_name(base, number), f"is skipped; {base} pulses are numbered in turn")
                for number in range(1, max(numbers, default=0) + 1)
                if number not in numbers
            ]
            for pulse in self.order:
                number = _pulse_key(pulse)[1]
                if _pulse_base(pulse) != base or number == 1:
                    continue
                earlier = _pulse_name(base, number - 1)
                failures += [
                    _failure(28, row.id, f"is in {pulse} but touches no {layer} that calls a {layer} new in {earlier}")
                    for row in self.groups[pulse]
                    if not _is_milestone(row) and not self._justified(row, layer, earlier)
                ]
        return failures + self._same_layer_cycles()

    def _justified(self, row: IncrementRow, layer: str, earlier: str) -> bool:
        introducers = {other.id for other in self.groups.get(earlier, ())}
        for name in row.touches:
            service = self.services.get(name)
            if service is None or service.layer != layer:
                continue
            for call in service.calls or ():
                callee = self.services.get(call.callee)
                if callee is not None and callee.layer == layer and callee.introduced_in in introducers:
                    return True
        return False

    def _same_layer_cycles(self) -> list[Failure]:
        """A cycle among new Utilities' or new Managers' same-layer calls has no pulse order. New means introduced by a
        pulsed row: a stranded service, or one a proving-path or pre-v2 row introduces, is in no pulse, so a cycle
        through it orders nothing (T2-D16). A self-named entry is check 16's, not a cycle (T2-D31 (3)). One failure per
        strongly connected group, naming all its services."""
        new = {name: service for name, service in self.services.items()
               if service.introduced_in in self.grouped_ids and service.layer in NUMBERED_LAYERS.values()}
        edges = {name: [call.callee for call in service.calls or ()
                        if call.callee != name and call.callee in new and new[call.callee].layer == service.layer]
                 for name, service in new.items()}
        return [
            _failure(28, group[0], f"new same-layer calls form a cycle among {', '.join(group)}, so no pulse order exists")
            for group in cyclic_groups(edges)
        ]

    def _check_29(self) -> list[Failure]:
        behaviours_rows = {
            match.group(1): row.id for row in self.groups.get(BEHAVIOURS, ()) if (match := VERTICAL.fullmatch(row.kind))
        }
        proving = {
            match.group(1): row.id
            for row in self.live
            if row.id in self.proving and (match := VERTICAL.fullmatch(row.kind))
        }
        return [
            _failure(29, behaviours_rows[behaviour],
                     f"is a Behaviours row for {behaviour}, which the proving path's {proving[behaviour]} already carries")
            for behaviour in sorted(behaviours_rows.keys() & proving.keys())
        ]


def _pulse_base(pulse: str) -> str:
    match = PULSE.fullmatch(pulse)
    return match.group(1) or match.group(0)


def _pulse_key(pulse: str) -> tuple[int, int]:
    """A valid `Pulse` value's place in the build order: its layer, then its number (the first is 1)."""
    match = PULSE.fullmatch(pulse)
    return PULSES.index(_pulse_base(pulse)), int(match.group(2) or 1)


def _pulse_name(base: str, number: int) -> str:
    return base if number == 1 else f"{base} {number}"


def _is_milestone(row: IncrementRow) -> bool:
    """A layer pulse's milestone: the row whose Increment starts with `<Pulse> complete:`."""
    return row.pulse != BEHAVIOURS and row.name.startswith(f"{row.pulse} complete:")


def _row_number(row: str) -> int:
    return int(row[1:]) if re.fullmatch(r"I\d+", row) else 0


def cyclic_groups(edges: dict[str, list[str]]) -> list[list[str]]:
    """Every strongly connected group that holds a cycle (two or more names, or one that calls itself), by Tarjan.
    Names keep `edges`' order inside a group, and groups are ordered by their first name."""
    order = {name: position for position, name in enumerate(edges)}
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    groups: list[list[str]] = []

    def visit(name: str) -> None:
        index[name] = low[name] = len(index)
        stack.append(name)
        on_stack.add(name)
        for callee in edges[name]:
            if callee not in index:
                visit(callee)
                low[name] = min(low[name], low[callee])
            elif callee in on_stack:
                low[name] = min(low[name], index[callee])
        if low[name] == index[name]:
            group: list[str] = []
            while True:
                member = stack.pop()
                on_stack.discard(member)
                group.append(member)
                if member == name:
                    break
            if len(group) > 1 or name in edges[name]:
                groups.append(sorted(group, key=order.__getitem__))

    for name in edges:
        if name not in index:
            visit(name)
    return sorted(groups, key=lambda group: order[group[0]])


def _reachability(rows: dict[str, IncrementRow]) -> dict[str, set[str]]:
    """For each row, every row it reaches through same-map `Depends on` edges."""
    reach: dict[str, set[str]] = {}
    for start in rows:
        seen: set[str] = set()
        stack = list(rows[start].same_map_depends_on)
        while stack:
            target = stack.pop()
            if target in seen or target not in rows:
                continue
            seen.add(target)
            stack.extend(rows[target].same_map_depends_on)
        reach[start] = seen
    return reach
