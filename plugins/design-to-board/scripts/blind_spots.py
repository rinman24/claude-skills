"""The blind-spot list's command line: a Client of BlindSpotManager. Prints a Markdown table to triage at map close."""

from __future__ import annotations

import argparse
import re
import sys

# As in design_to_board.py: stop before the first import that needs 3.11.
if sys.version_info < (3, 11):
    print(f"design-to-board needs Python 3.11 or later; this is {sys.version.split()[0]} ({sys.executable}).", file=sys.stderr)
    sys.exit(2)

from blind_spot_manager import build_blind_spot_manager
from contracts import VERDICTS, BlindSpot, DeliveredMap, MergedChangeReadError

EXIT_LISTED = 0
# argparse's usage code too: either way there is no list.
EXIT_REFUSED = 2


def render(delivered: DeliveredMap, entries: tuple[BlindSpot, ...]) -> str:
    prs = ", ".join(f"#{pr}" for pr in delivered.prs)
    count = f"{len(entries)} entr{'y' if len(entries) == 1 else 'ies'}"
    lines = [f"Blind-spot list: {delivered.repo}, package `{delivered.package}`, merged PRs {prs}: {count}."]
    if entries:
        lines += [f"Verdict (DB-D23): {', '.join(VERDICTS)}.", "", "| File | PR | Reason | Verdict |", "|---|---|---|---|"]
        lines += [f"| `{_cell(entry.path)}` | #{entry.pr} | {entry.reason} | {entry.verdict} |" for entry in entries]
    return "\n".join(lines)


def _cell(path: str) -> str:
    """A path that can't break its table row: git allows pipes and newlines in one."""
    printable = "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in path)
    return printable.replace("|", "\\|")


def _repo(text: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9-]+/(?!\.{1,2}$)[A-Za-z0-9._-]+", text):
        raise argparse.ArgumentTypeError(f"{text!r} is not owner/name")
    return text


def _package(text: str) -> str:
    package = text.removesuffix("/")
    if any(part in ("", ".", "..") for part in package.split("/")):
        raise argparse.ArgumentTypeError(f"{text!r} is not a folder path from the repo root, such as src/billing")
    return package


def _pr(text: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]*", text):
        raise argparse.ArgumentTypeError(f"{text!r} is not a PR number")
    return int(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="blind_spots",
        description="List what the required check can't see in a delivered map: every file its merged PRs changed outside "
        "the target's package, and every line they added with noqa, #! or importlib. Reads GitHub with GH_TOKEN only.",
    )
    parser.add_argument("--repo", type=_repo, required=True, help="the target repo, owner/name")
    parser.add_argument("--package", type=_package, required=True, help="the target package's path from the repo root")
    parser.add_argument("--prs", type=_pr, nargs="+", required=True, help="the numbers of the map's merged PRs")
    args = parser.parse_args(argv)
    delivered = DeliveredMap(args.repo, args.package, tuple(dict.fromkeys(args.prs)))
    try:
        entries = build_blind_spot_manager().list_blind_spots(delivered)
    except MergedChangeReadError as error:
        print(f"blind_spots: refused, no list: {error}", file=sys.stderr)
        return EXIT_REFUSED
    print(render(delivered, entries))
    return EXIT_LISTED


if __name__ == "__main__":
    sys.exit(main())
