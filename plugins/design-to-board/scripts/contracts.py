"""Contracts between design-to-board's layers: the read design document, the board snapshot, the plan and the failure report."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

FORMAT = "wayfinder-design/2"
SECTIONS = (
    "Destination",
    "Decisions",
    "Services",
    "Contracts",
    "Increments",
    "Rules and planning assumptions",
)
MANAGER, ENGINE, RESOURCE_ACCESS, CLIENT, UTILITY = "Manager", "Engine", "ResourceAccess", "Client", "Utility"
LAYERS = (MANAGER, ENGINE, RESOURCE_ACCESS, CLIENT, UTILITY)


BEHAVIOURS = "Behaviours"
# The pulses in build order (numbered Utilities and Managers pulses sit at their layer's place), and what a row in
# each touches apart from a pulse milestone: (the Layer, or "" for no service; whether exactly one is required).
PULSES = ("Utilities", "Resources", "ResourceAccess", "Engines", "Managers", "Clients", BEHAVIOURS)
PULSE_TOUCHES: Mapping[str, tuple[str, bool]] = {
    "Utilities": (UTILITY, False),
    "Resources": ("", False),
    "ResourceAccess": (RESOURCE_ACCESS, True),
    "Engines": (ENGINE, True),
    "Managers": (MANAGER, True),
    "Clients": (CLIENT, True),
    BEHAVIOURS: ("", False),
}


class TypePair(StrEnum):
    """A contract operation's type pair. Always qualified in code: a bare `Plan` is the reconcile's Plan."""

    COMMAND_TO_RESULT = "Command→Result"
    QUERY_TO_RESULT = "Query→Result"
    FACTS_TO_PLAN = "Facts→Plan"
    SPEC_TO_ROWS = "Spec→Rows"
    SPEC = "Spec"


# The type pairs each Layer allows (DESIGN-FORMAT, Sections, Contracts); Utility and Client leave it blank.
# No Client: it has no contracts, so check 22 fails its Contracts rows (T2-D32).
TYPE_PAIRS_BY_LAYER: Mapping[str, tuple[TypePair, ...]] = {
    MANAGER: (TypePair.COMMAND_TO_RESULT, TypePair.QUERY_TO_RESULT),
    ENGINE: (TypePair.FACTS_TO_PLAN,),
    RESOURCE_ACCESS: (TypePair.SPEC_TO_ROWS, TypePair.SPEC),
    UTILITY: (),
}

EXIT_VALID = 0
EXIT_FAILED_NOTHING_WRITTEN = 1
# 2 is usage (argparse). Any stop once writing began: some writes may have landed, a re-run completes the rest.
EXIT_STOPPED_PARTWAY = 3

# squadra's Lifecycle buckets as `squadra board origins` spells them; ABSENT is an Origin no Increment carries.
ABSENT = "absent"
QUEUED = "queued"
ACTIVE = "active"
DONE = "done"
WITHDRAWN = "withdrawn"
LIFECYCLES = (ABSENT, QUEUED, ACTIVE, DONE, WITHDRAWN)


@dataclass(frozen=True, slots=True)
class FrontMatter:
    format: str
    map: str
    status: str
    revision: int
    changed: tuple[str, ...]
    v2_from: int | None = None


@dataclass(frozen=True, slots=True)
class Call:
    """One entry of a `Calls` cell."""

    callee: str
    queued: bool


@dataclass(frozen=True, slots=True)
class Service:
    """A Services row. `layer` is blank when the cell is (check 17); `calls` is None for a blank `Calls` cell, never
    read as `none`, which is the empty tuple."""

    name: str
    layer: str
    encapsulates: str
    introduced_in: str | None
    calls: tuple[Call, ...] | None
    line: int


@dataclass(frozen=True, slots=True)
class Operation:
    """A Contracts row; `type_pair` is None when the cell is blank."""

    service: str
    contract: str
    operation: str
    input: str
    output: str
    type_pair: TypePair | None
    line: int


@dataclass(frozen=True, slots=True)
class IncrementRow:
    id: str
    name: str
    kind: str
    pulse: str
    touches: tuple[str, ...]
    depends_on: tuple[str, ...]
    order: int
    decided_by: tuple[str, ...]
    published_in: int
    withdrawn_in: int | None
    line: int

    @property
    def number(self) -> int:
        return int(self.id[1:])

    @property
    def live(self) -> bool:
        return self.withdrawn_in is None

    @property
    def same_map_depends_on(self) -> tuple[str, ...]:
        """`Depends on` entries in this map; `<map>:<ID>` entries are board checks, not document checks."""
        return tuple(d for d in self.depends_on if ":" not in d)


@dataclass(frozen=True, slots=True)
class DesignDocument:
    front_matter: FrontMatter
    behaviours: tuple[str, ...]
    services: tuple[Service, ...]
    operations: tuple[Operation, ...]
    increments: tuple[IncrementRow, ...]
    max_changed_services: int
    proving_path: tuple[str, ...] = ()

    def declaring(self, service: Service) -> bool:
        """A service the map creates (`Introduced in`) or changes (in any row's `Touches`, withdrawn rows included:
        a withdrawn row's work may be delivered, and a declaration never quietly becomes a reference)."""
        return service.introduced_in is not None or any(service.name in row.touches for row in self.increments)


@dataclass(frozen=True, slots=True)
class Failure:
    """One report line: `check · row · reason · fix`."""

    check: str
    row: str
    reason: str
    fix: str

    def line(self) -> str:
        return f"{self.check} · {self.row} · {self.reason} · {self.fix}"


@dataclass(frozen=True, slots=True)
class ValidationResult:
    document: DesignDocument | None
    failures: tuple[Failure, ...]
    front_matter: FrontMatter | None = None
    warnings: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        return not self.failures


@dataclass(frozen=True, slots=True)
class Increment:
    """One entry of squadra's `increments_by_origin()`; claim scope is reported, never filtered."""

    item_id: int
    parent: int | None
    lifecycle: str
    in_claim_scope: bool


# `increments_by_origin()` as a value: every Origin an Increment carries on the board, partial items left out.
Snapshot = Mapping[str, Increment]

# `squadra board partial-items`' verdicts: the queue would refuse the request, or finish the item (DB-D10).
REFUSES = "refuses"
FINISHES = "finishes"


@dataclass(frozen=True, slots=True)
class PartialItem:
    """One entry of `squadra board partial-items`: an item a crash left mid-create (DB-D10). `queue` is squadra's verdict
    on the request naming its Origin, None when none does; `refusal` is the message squadra's queue would refuse with."""

    item_id: int
    origin: str
    queue: str | None
    refusal: str | None


@dataclass(frozen=True, slots=True)
class WithdrawStep:
    origin: str


@dataclass(frozen=True, slots=True)
class QueueStep:
    """A `queue_increment` call; predecessors are named by Origin, never item ID."""

    origin: str
    predecessors: tuple[str, ...]
    title: str
    body: str


@dataclass(frozen=True, slots=True)
class Plan:
    """The reconcile's writes: withdrawals first (predecessors first), then queues in Kahn order."""

    map: str
    revision: int
    parent: int
    withdrawals: tuple[WithdrawStep, ...]
    queues: tuple[QueueStep, ...]


@dataclass(frozen=True, slots=True)
class ReconcileResult:
    """The Plan or every failure; `notes` are report lines that block nothing. `draft` is the Plan the reconcile would
    write, set whenever a parent holds, failures or not (DB-D14); `plan` is set only with no failures."""

    plan: Plan | None
    failures: tuple[Failure, ...]
    notes: tuple[str, ...] = ()
    draft: Plan | None = None


@dataclass(frozen=True, slots=True)
class Write:
    """One plan step squadra carried out: the item it wrote and, for a queue, the predecessors' item IDs."""

    step: WithdrawStep | QueueStep
    item_id: int
    predecessor_ids: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class TranscribeResult:
    """The reconcile, then the writes done; `stop` is the refusal that ended the walk, `remaining` the steps not done."""

    reconcile: ReconcileResult
    done: tuple[Write, ...] = ()
    stop: Failure | None = None
    remaining: tuple[WithdrawStep | QueueStep, ...] = ()


class BoardReadError(Exception):
    """A `squadra board` read gave no answer: not found (exit_code None), or squadra's exit code and stderr."""

    def __init__(self, exit_code: int | None, message: str) -> None:
        super().__init__(message)
        self.exit_code = exit_code
        self.message = message


class BoardWriteError(Exception):
    """`squadra board queue` or `withdraw` didn't write: not found (exit_code None), or squadra's exit code and stderr."""

    def __init__(self, exit_code: int | None, message: str) -> None:
        super().__init__(message)
        self.exit_code = exit_code
        self.message = message


# DB-D23's verdicts on a blind-spot list entry (T2-D39 (5)). Triage gives them at map close, by hand.
VERDICTS = ("squadra defect", "check defect", "none")


@dataclass(frozen=True, slots=True)
class DeliveredMap:
    """What a blind-spot list is about: the target repo (`owner/name`), its package's path from the repo root, and the
    map's merged PRs."""

    repo: str
    package: str
    prs: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class ChangedFile:
    """One file a merged PR changed. `previous_path` is set on a rename or copy. `patch` is its hunks, "" when it adds no
    lines, None when GitHub doesn't give every added line (a binary file, a diff too large)."""

    pr: int
    path: str
    previous_path: str | None
    patch: str | None


@dataclass(frozen=True, slots=True)
class BlindSpot:
    """One entry of the blind-spot list. `verdict` is an empty slot for one of VERDICTS; design-to-board never fills it."""

    path: str
    pr: int
    reason: str
    verdict: str = ""


class MergedChangeReadError(Exception):
    """GitHub gave no complete answer about a map's merged PRs, so there is no blind-spot list."""
