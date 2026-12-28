"""The blind-spot list's single entry point: read what the map's merged PRs changed, then find the blind spots."""

from __future__ import annotations

from blind_spot_engine import BlindSpotEngine
from contracts import BlindSpot, DeliveredMap
from merged_change_access import MergedChangeAccess


class BlindSpotManager:
    def __init__(self, changes: MergedChangeAccess, engine: BlindSpotEngine) -> None:
        self._changes = changes
        self._engine = engine

    def list_blind_spots(self, delivered: DeliveredMap) -> tuple[BlindSpot, ...]:
        """The map's blind-spot list, verdicts empty; raises MergedChangeReadError when any of its PRs can't be read."""
        changes = self._changes.merged_changes(delivered.repo, delivered.prs)
        return self._engine.blind_spots(delivered.package, changes)


def build_blind_spot_manager() -> BlindSpotManager:
    return BlindSpotManager(MergedChangeAccess(), BlindSpotEngine())
