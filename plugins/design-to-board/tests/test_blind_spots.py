"""The blind-spot list (T2-D37 (2)): merged PRs in, entries out. GitHub is a local HTTP server; nothing else is stubbed."""

import json
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

import blind_spots
import merged_change_access
from blind_spot_engine import PATTERNS

SANDBOX = ("quiet-development/squadra-sandbox", "src/sandbox")
# A second target, with another owner, repo and package path (Juval's test: new inputs, no code change).
OTHER = ("other-org/billing-platform", "services/billing/app")
TARGETS = pytest.mark.parametrize(("repo", "package"), [SANDBOX, OTHER], ids=["sandbox", "other"])
TOKEN = "app-installation-token"


def changed(filename: str, *added: str, **fields: object) -> dict[str, object]:
    """One entry of GitHub's pull request files answer: `added` lines after one context line."""
    patch = "\n".join([f"@@ -1 +1,{len(added) + 1} @@", " context", *(f"+{line}" for line in added)])
    return {"filename": filename, "status": "modified", "additions": len(added), "changes": len(added), "sha": "a" * 40,
            "patch": patch, **fields}


def without_patch(filename: str, **fields: object) -> dict[str, object]:
    entry = changed(filename, **fields)
    del entry["patch"]
    return entry


class StubGitHub:
    """Serves `/repos/<repo>/pulls/<n>` and its `/files`, 100 a page, to `TOKEN` only (404 otherwise, as GitHub does)."""

    def __init__(self) -> None:
        self.pulls: dict[str, dict[str, object]] = {}
        self.files: dict[str, list[dict[str, object]]] = {}
        self.redirects: dict[str, str] = {}
        self.authorizations: list[str | None] = []

    def merge(self, repo: str, number: int, files: Sequence[Mapping[str, object]], **fields: object) -> None:
        path = f"/repos/{repo}/pulls/{number}"
        self.pulls[path] = {"number": number, "merged": True, "changed_files": len(files), **fields}
        self.files[f"{path}/files"] = [dict(entry) for entry in files]

    def answer(self, target: str, authorization: str | None) -> tuple[int, object]:
        url = urlsplit(target)
        self.authorizations.append(authorization)
        if authorization != f"Bearer {TOKEN}":
            return 404, {"message": "Not Found"}
        if url.path in self.pulls:
            return 200, self.pulls[url.path]
        if url.path in self.files:
            query = parse_qs(url.query)
            size, page = int(query["per_page"][0]), int(query["page"][0])
            return 200, self.files[url.path][(page - 1) * size : page * size]
        return 404, {"message": "Not Found"}


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> Iterator[StubGitHub]:
    stub = StubGitHub()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            location = stub.redirects.get(urlsplit(self.path).path)
            status, answer = (301, {}) if location else stub.answer(self.path, self.headers.get("Authorization"))
            body = json.dumps(answer).encode()
            self.send_response(status)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    monkeypatch.setattr(merged_change_access, "API", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setenv("GH_TOKEN", TOKEN)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    yield stub
    server.shutdown()
    server.server_close()


@pytest.fixture
def run(capsys: pytest.CaptureFixture[str]) -> Callable[..., tuple[int, list[tuple[str, ...]], str]]:
    """Run the command; return its exit code, the table's rows and stderr."""

    def _run(repo: str, package: str, *prs: int) -> tuple[int, list[tuple[str, ...]], str]:
        exit_code = blind_spots.main(["--repo", repo, "--package", package, "--prs", *map(str, prs)])
        out, err = capsys.readouterr()
        rows = [tuple(cell.strip() for cell in line.strip("|").split(" | ")) for line in out.splitlines() if line.startswith("|")]
        return exit_code, rows[2:], err

    return _run


@TARGETS
def test_every_file_outside_the_package_is_an_entry_with_an_empty_verdict(github, run, repo, package):
    github.merge(repo, 26, [changed(".github/CODEOWNERS", "/x @y"), changed(f"{package}/engines/tax.py", "x = 1")])
    github.merge(repo, 27, [changed("GLOSSARY.md", "Order"), changed(f"{package}_extra/a.py", "x = 1")])

    exit_code, rows, _ = run(repo, package, 26, 27)

    assert exit_code == 0
    assert rows == [
        ("`.github/CODEOWNERS`", "#26", "outside the package", ""),
        ("`GLOSSARY.md`", "#27", "outside the package", ""),
        (f"`{package}_extra/a.py`", "#27", "outside the package", ""),
    ]


@TARGETS
@pytest.mark.parametrize("pattern", PATTERNS)
def test_an_added_line_with_a_pattern_is_an_entry_with_its_line_number(github, run, repo, package, pattern):
    github.merge(repo, 5, [changed(f"{package}/a.py", "x = 1", f"y = 2  {pattern.upper()} z")])

    _, rows, _ = run(repo, package, 5)

    assert rows == [(f"`{package}/a.py`", "#5", f"added line 3 has `{pattern}`", "")]


def test_the_patterns_are_the_ruled_ones():
    assert PATTERNS == ("noqa", "#!", "importlib")


def test_only_added_lines_count_and_line_numbers_follow_each_hunk(github, run):
    patch = "@@ -1,3 +1,2 @@\n import importlib\n-x = 1  # noqa\n y\n@@ -40,2 +39,3 @@ def f():\n a\n+++i  # noqa\n b\n\\ No newline at end of file"
    github.merge(SANDBOX[0], 5, [changed("src/sandbox/a.py", patch=patch, additions=1, changes=2)])

    _, rows, _ = run(*SANDBOX, 5)

    assert [row[2] for row in rows] == ["added line 40 has `noqa`"]


def test_a_pattern_in_a_file_outside_the_package_is_an_entry_too(github, run):
    github.merge(SANDBOX[0], 5, [changed("tests/conftest.py", "import importlib")])

    _, rows, _ = run(*SANDBOX, 5)

    assert [row[2] for row in rows] == ["outside the package", "added line 2 has `importlib`"]


@pytest.mark.parametrize(
    ("old", "new", "listed"),
    [
        ("tests/a.py", "src/sandbox/a.py", ["`tests/a.py`"]),
        ("src/sandbox/a.py", "tests/a.py", ["`tests/a.py`"]),
        ("tests/a.py", "tests/b.py", ["`tests/b.py`", "`tests/a.py`"]),
    ],
)
def test_a_rename_lists_each_side_outside_the_package(github, run, old, new, listed):
    github.merge(SANDBOX[0], 5, [changed(new, "x = 1", status="renamed", previous_filename=old)])

    _, rows, _ = run(*SANDBOX, 5)

    assert [row[0] for row in rows] == listed


@pytest.mark.parametrize(
    "entry",
    [
        without_patch("src/sandbox/logo.png", status="added"),
        without_patch("src/sandbox/big.py", additions=9000, changes=9000),
        without_patch("src/sandbox/b.bin", status="renamed", previous_filename="src/sandbox/a.bin"),
        changed("src/sandbox/cut.py", "x = 1", additions=7000, changes=7000),
    ],
    ids=["binary", "too-large", "renamed", "cut-short"],
)
def test_a_file_whose_added_lines_github_does_not_give_is_an_entry(github, run, entry):
    github.merge(SANDBOX[0], 5, [entry])

    _, rows, _ = run(*SANDBOX, 5)

    assert [row[:3] for row in rows] == [(f"`{entry['filename']}`", "#5", "added lines not readable")]


@pytest.mark.parametrize(
    "entry",
    [
        without_patch("src/sandbox/__init__.py", status="added", sha="e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"),
        without_patch("src/sandbox/old.png", status="removed"),
    ],
    ids=["empty", "removed"],
)
def test_a_file_that_adds_no_lines_is_no_entry(github, run, entry):
    github.merge(SANDBOX[0], 5, [entry])

    assert run(*SANDBOX, 5)[:2] == (0, [])


def test_every_page_is_read_and_a_repeated_pr_once(github, run):
    github.merge(SANDBOX[0], 5, [changed(f"docs/{n}.md", "x") for n in range(250)])

    _, rows, _ = run(*SANDBOX, 5, 5)

    assert len(rows) == 250


def test_a_path_with_a_pipe_keeps_the_table_whole(github, run):
    github.merge(SANDBOX[0], 5, [changed("docs/a|b.md", "x")])

    _, rows, _ = run(*SANDBOX, 5)

    assert rows == [("`docs/a\\|b.md`", "#5", "outside the package", "")]


@pytest.mark.parametrize("token", [None, "", "  "])
def test_no_gh_token_is_a_refusal_and_other_credentials_are_never_tried(github, run, monkeypatch, token):
    github.merge(SANDBOX[0], 5, [changed("docs/a.md", "x")])
    monkeypatch.setenv("GITHUB_TOKEN", TOKEN)
    monkeypatch.delenv("GH_TOKEN") if token is None else monkeypatch.setenv("GH_TOKEN", token)

    exit_code, rows, err = run(*SANDBOX, 5)

    assert (exit_code, rows) == (2, [])
    assert "GH_TOKEN" in err
    assert github.authorizations == []


def test_a_wrong_credential_is_a_refusal_that_never_prints_the_token(github, run, monkeypatch):
    github.merge(SANDBOX[0], 5, [changed("docs/a.md", "x")])
    monkeypatch.setenv("GH_TOKEN", "ledger-pat")

    exit_code, rows, err = run(*SANDBOX, 5)

    assert (exit_code, rows) == (2, [])
    assert "404" in err and "ledger-pat" not in err
    assert github.authorizations == ["Bearer ledger-pat"]


def test_a_token_that_cant_be_a_header_is_a_refusal_that_never_prints_it(github, run, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "first-half\nsecond-half")

    exit_code, rows, err = run(*SANDBOX, 5)

    assert (exit_code, rows) == (2, [])
    assert "half" not in err


def test_github_out_of_reach_is_a_refusal(github, run, monkeypatch):
    monkeypatch.setattr(merged_change_access, "API", "http://127.0.0.1:1")

    exit_code, rows, err = run(*SANDBOX, 5)

    assert (exit_code, rows) == (2, [])
    assert "can't be reached" in err


def test_one_unreadable_pr_refuses_the_whole_list(github, run):
    github.merge(SANDBOX[0], 5, [changed("docs/a.md", "x")])

    exit_code, rows, err = run(*SANDBOX, 5, 6)

    assert (exit_code, rows) == (2, [])
    assert "#6" in err


@pytest.mark.parametrize(
    ("fields", "reason"), [({"merged": False}, "not merged"), ({"changed_files": 3001}, "1 of 3001")],
)
def test_an_unmerged_pr_or_a_short_file_list_is_a_refusal(github, run, fields, reason):
    github.merge(SANDBOX[0], 5, [changed("docs/a.md", "x")], **fields)

    exit_code, rows, err = run(*SANDBOX, 5)

    assert (exit_code, rows) == (2, [])
    assert reason in err


def test_a_redirect_is_a_refusal_so_the_token_stays_with_the_named_repo(github, run):
    github.redirects["/repos/old/name/pulls/5"] = "/repos/quiet-development/squadra-sandbox/pulls/5"
    github.merge(SANDBOX[0], 5, [changed("docs/a.md", "x")])

    exit_code, _, err = run("old/name", "src/sandbox", 5)

    assert exit_code == 2
    assert "301" in err
    assert github.authorizations == []


@pytest.mark.parametrize(
    ("repo", "package", "pr"),
    [
        ("sandbox", "src/sandbox", "5"),
        ("a/b/c", "src/sandbox", "5"),
        ("a/..", "src/sandbox", "5"),
        ("a/b", "", "5"),
        ("a/b", ".", "5"),
        ("a/b", "/src/sandbox", "5"),
        ("a/b", "src/../sandbox", "5"),
        ("a/b", "./src/sandbox", "5"),
        ("a/b", "src/sandbox", "0"),
        ("a/b", "src/sandbox", "x"),
    ],
)
def test_a_malformed_target_is_a_usage_error(github, repo, package, pr):
    with pytest.raises(SystemExit) as stop:
        blind_spots.main(["--repo", repo, "--package", package, "--prs", pr])

    assert stop.value.code == 2
    assert github.authorizations == []


def test_a_trailing_slash_on_the_package_changes_nothing(github, run):
    github.merge(SANDBOX[0], 5, [changed("src/sandbox/a.py", "x = 1")])

    assert run(SANDBOX[0], "src/sandbox/", 5)[:2] == (0, [])
