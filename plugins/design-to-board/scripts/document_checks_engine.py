"""DESIGN-FORMAT's checks 6–23 on a read document, and its warnings. Pure; every failure is collected (DB-D6).

Checks 7–14 judge live rows, except where a check is about withdrawn rows.
Same-map `Depends on` edges only: a `<map>:<ID>` predecessor is a board check.
"Depends on" is the transitive relation: a row depends on every row it can
reach through `Depends on` edges, which is check 9's and check 21's path.
Warnings block nothing; they are report lines.
"""

from __future__ import annotations

import re
from collections import defaultdict

from contracts import (
    CLIENT,
    ENGINE,
    FORMAT,
    MANAGER,
    RESOURCE_ACCESS,
    TYPE_PAIRS_BY_LAYER,
    UTILITY,
    Call,
    DesignDocument,
    Failure,
    FrontMatter,
    IncrementRow,
    Service,
    TypePair,
)

MISSED_BY_PUBLISH = "wayfinder's Publish checks missed this"
VERTICAL = re.compile(r"vertical \((B[1-9]\d*)\)")
FOUNDATION = re.compile(r"foundation → (I[1-9]\d*(?:, I[1-9]\d*)*)")

WARNING = "warning"
WARNING_FIX = "consider revising the map in wayfinder; this blocks nothing"
OPERATIONS_GUIDELINE = "3–5"
OPERATIONS_WARN_AT = 12
OPERATIONS_WARN_AGAIN_AT = 20
# DB-D19's "business verbs, not CRUD": an operation whose first word is one of these.
CRUD_VERBS = frozenset({"create", "read", "update", "delete", "insert", "upsert", "select", "get", "set", "put", "patch"})
# The leading word: an all-caps run before a capitalised word, `_`, a digit or the end (`GETInvoice`, `UPDATE_ORDER`),
# else a letter and its lower-case run (`createInvoice`, `Create`).
FIRST_WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z]|_|\d|$)|[A-Za-z][a-z]*")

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
        """Checks 7–23, in check order, rows in table order."""
        rows = {row.id: row for row in document.increments}
        live = [row for row in document.increments if row.live]
        reach = _reachability(rows)
        failures: list[Failure] = []
        failures += self._check_7(document.increments)
        failures += self._check_8(document)
        failures += self._check_9(document, rows, live, reach)
        failures += self._check_10(live, reach)
        failures += self._check_11(document, live)
        failures += self._check_12(rows, live, reach)
        failures += self._check_13(rows, live)
        failures += self._check_14(rows, live)
        failures += self._check_15(document, rows)
        services = {service.name: service for service in document.services}
        failures += self._check_16(document, services)
        failures += self._check_17(document)
        failures += self._check_18_19(document)
        failures += self._check_20(document, services)
        failures += self._check_21(document, services, live, reach)
        failures += self._check_22(document)
        failures += self._check_23(document, services)
        return failures

    def warnings(self, document: DesignDocument) -> list[str]:
        """Operation count per contract, CRUD verbs, and the all-Query→Result Manager; report lines, in that order."""
        lines: list[str] = []
        by_contract: dict[tuple[str, str], int] = defaultdict(int)
        for operation in document.operations:
            by_contract[(operation.service, operation.contract)] += 1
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
        return lines

    def _check_16(self, document: DesignDocument, services: dict[str, Service]) -> list[Failure]:
        return [
            _failure(16, service.name, f"Calls names `{call.callee}`, which has no Services row")
            for service in document.services
            for call in service.calls or ()
            if call.callee not in services
        ]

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
                if callee is None or not service.layer or not callee.layer:
                    continue  # checks 16 and 17
                reason = _composition_breach(service.layer, callee.layer, call)
                if reason:
                    failures.append(_failure(20, service.name, f"calls `{call.callee}`: {reason}", "composition rules"))
        return failures

    def _check_21(self, document: DesignDocument, services, live, reach) -> list[Failure]:
        failures: list[Failure] = []
        for caller in document.services:
            for call in caller.calls or ():
                callee = services.get(call.callee)
                introducer = callee.introduced_in if callee else None
                if introducer is None:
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
        failures: list[Failure] = []
        with_operations = {operation.service for operation in document.operations}
        for service in document.services:
            if service.introduced_in is not None and service.name not in with_operations:
                failures.append(_failure(22, service.name, f"is new (Introduced in {service.introduced_in}) but has no Contracts rows"))
        declaring = {service.name for service in document.services if document.declaring(service)}
        reported: set[str] = set()
        for operation in document.operations:
            name = operation.service
            if name not in declaring and name not in reported:
                reported.add(name)
                failures.append(_failure(22, name, "has Contracts rows but no declaring row in Services"))
        return failures

    def _check_23(self, document: DesignDocument, services: dict[str, Service]) -> list[Failure]:
        failures: list[Failure] = []
        for operation in document.operations:
            service = services.get(operation.service)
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
            if row is None or not row.live or service.name not in row.touches:
                failures.append(_failure(
                    9, introducer,
                    f"`{service.name}` is Introduced in {introducer}, which isn't a live row touching it",
                ))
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
