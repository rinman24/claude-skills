import sys
from collections.abc import Callable
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

HEADER = "| Term | Rejected | Context | Ruling | Status | Settled | Ref |\n|---|---|---|---|---|---|---|\n"


@pytest.fixture
def settled_path(tmp_path: Path) -> Path:
    """A settled file with two contexts, a reopened row and a longer Term that contains a Rejected form."""
    rows = (
        ("Increment", "Slice, Vertical slice", "Fleet", "settled"),
        ("Pulse milestone", "Milestone", "Fleet", "settled"),
        ("Workspace", "Worktree", "Fleet", "reopened"),
        ("Forge", "GitHub", "Fleet", "settled"),
        ("Order", "Purchase", "Sales", "settled"),
    )
    body = "".join(
        f"| {term} | {rejected} | {context} | A ruling | {status} | 2026-12-14 | session:test |\n"
        for term, rejected, context, status in rows
    )
    path = tmp_path / "GLOSSARY-SETTLED.md"
    path.write_text(f"# Settled terms\n\n{HEADER}{body}", encoding="utf-8")
    return path


@pytest.fixture
def make_diff(tmp_path: Path) -> Callable[..., Path]:
    """Write a diff that adds the given lines to one file, after one context line; return its path."""

    def _factory(*added: str, path: str = "src/app.py", new_file: bool = False) -> Path:
        mode = "new file mode 100644\n" if new_file else ""
        text = (
            f"diff --git a/{path} b/{path}\n{mode}--- a/{path}\n+++ b/{path}\n"
            f"@@ -1,2 +1,{len(added) + 1} @@\n unchanged slice\n-removed slice\n"
            + "".join(f"+{line}\n" for line in added)
        )
        target = tmp_path / "diff.patch"
        target.write_text(text, encoding="utf-8")
        return target

    return _factory
