import sys
from collections.abc import Callable
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(SCRIPTS))

HEADER = "| Term | Rejected | Context | Ruling | Status | Settled | Ref |\n|---|---|---|---|---|---|---|\n"


@pytest.fixture
def default_settled_path() -> Path:
    """The repo's own GLOSSARY-SETTLED.md."""
    return REPO_ROOT / "GLOSSARY-SETTLED.md"


@pytest.fixture
def make_settled(tmp_path: Path) -> Callable[..., Path]:
    """Write a GLOSSARY-SETTLED.md whose table holds the given (term, rejected, context, status) rows; return its path."""

    def _factory(*rows: tuple[str, str, str, str]) -> Path:
        body = "".join(
            f"| {term} | {rejected} | {context} | A ruling | {status} | 2026-12-14 | session:test |\n"
            for term, rejected, context, status in rows
        )
        path = tmp_path / "GLOSSARY-SETTLED.md"
        path.write_text(f"# Settled terms\n\nIntro.\n\n{HEADER}{body}\nAfter the table.\n", encoding="utf-8")
        return path

    return _factory
