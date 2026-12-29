"""ResourceAccess for what a map's merged PRs changed, read from GitHub.

The credential is supplied, never chosen (T2-D42 (1)): `GH_TOKEN` and nothing else. It doesn't run `gh`, which falls back
to its own login, and it follows no redirect, so the token goes only to the repo it was given.
"""

from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.request
from collections.abc import Sequence

from contracts import ChangedFile, MergedChangeReadError

API = "https://api.github.com"
PAGE_SIZE = 100  # GitHub's largest
TIMEOUT_SECONDS = 30
EMPTY_BLOB = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: object) -> None:
        return None


class MergedChangeAccess:
    def merged_changes(self, repo: str, prs: Sequence[int]) -> tuple[ChangedFile, ...]:
        """Every file the merged `prs` changed; raises MergedChangeReadError unless GitHub gives all of them."""
        token = os.environ.get("GH_TOKEN", "").strip()
        if not token:
            raise MergedChangeReadError("GH_TOKEN is not set; no other credential is tried")
        return tuple(file for pr in prs for file in _merged_pr_files(repo, pr, token))


def _merged_pr_files(repo: str, pr: int, token: str) -> list[ChangedFile]:
    path = f"/repos/{repo}/pulls/{pr}"
    where = f"{repo} #{pr}"
    try:
        pull = _get(path, token, where)
        if pull["merged"] is not True:
            raise MergedChangeReadError(f"{where} is not merged")
        expected = pull["changed_files"]
        entries: list[dict] = []
        page = 1
        while batch := _get(f"{path}/files?per_page={PAGE_SIZE}&page={page}", token, where):
            entries += batch
            page += 1
        # GitHub lists at most 3000 files of a PR.
        if len(entries) != expected:
            raise MergedChangeReadError(f"{where}: GitHub listed {len(entries)} of {expected} changed files")
        return [ChangedFile(pr, entry["filename"], entry.get("previous_filename"), _patch(entry)) for entry in entries]
    except (KeyError, TypeError, AttributeError) as error:
        raise MergedChangeReadError(f"{where}: GitHub's answer has an unexpected shape ({error!r})") from None


def _patch(entry: dict) -> str | None:
    """The file's hunks, None unless they hold every line it adds. GitHub leaves `patch` out for an empty file, a binary
    file and a diff too large, so only a removed file and the empty blob are known to add nothing."""
    patch = entry.get("patch")
    if patch is None:
        return "" if entry["status"] == "removed" or entry["sha"] == EMPTY_BLOB else None
    added = sum(line.startswith("+") for line in patch.split("\n"))
    return patch if added == entry["additions"] else None


def _get(path: str, token: str, where: str) -> object:
    request = urllib.request.Request(
        f"{API}{path}",
        headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}", "User-Agent": "design-to-board"},
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=TIMEOUT_SECONDS) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise MergedChangeReadError(f"{where}: GitHub refused the read with HTTP {error.code}") from None
    except OSError as error:
        raise MergedChangeReadError(f"{where}: GitHub can't be reached ({error})") from None
    except (http.client.HTTPException, ValueError) as error:
        # The type only: a bad header's message quotes the token.
        raise MergedChangeReadError(f"{where}: no readable answer from GitHub ({type(error).__name__})") from None
