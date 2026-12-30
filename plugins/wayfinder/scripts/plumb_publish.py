# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.2", "tomlkit==0.13.2"]
# ///
"""Publish's plumb steps (wayfinder SKILL, Publish steps 1 and 5; T2-D45, T2-D46; T2-pub-3).

Run from the target repo root with uv, never the system python3 (3.9 on the Mac has no tomllib):

    uv run --no-config --script plumb_publish.py pin [--tag vX.Y.Z --root R]
    uv run --no-config --script plumb_publish.py new-services --root R --document docs/design/<map>.md
    uv run --no-config --script plumb_publish.py write-entries --root R --document D --answers answers.json [--dry-run]
        [--started EPOCH]
    uv run --no-config --script plumb_publish.py config --sha <SHA> --root R [--started EPOCH]
    uv run --no-config --script plumb_publish.py stop --root R --started EPOCH

Every command runs with its arguments as a list (no shell). A call to plumb's remote, and the `plumb config` run, use
an explicit environment: a new empty directory as cwd and HOME, no git or uv config, no credential; PATH, the proxy and
CA variables, and uv's Python dir (from `uv python dir`) are the only values passed.

Exit 0: pass. Exit 1: a named failure. Exit 2: bad input. Exit 3: not applicable (no config check in CI; no
service-layout.toml at the root). Exit 4: another Publish run holds the plumb root; refused before any `backup:` line.
A `warning:` line can come with any exit and changes none. The SKILL keeps the decisions; this script only reads,
checks and writes. Every line prefix the script prints is in PREFIXES.

Before `write-entries` or `config` writes a file, it prints `backup: <file> <path>` (a copy outside the repo) or
`backup: <file> absent`, flushed. The SKILL puts back from these lines on anything from `config` but a clean exit 0;
`config`'s own `put back: <file>` lines are its in-process fast path. `config` runs plumb on a copy of what plumb
reads in a temporary directory and moves the configs into the repo only on exit 0, so a plumb left running by a kill
writes where nobody reads. SIGTERM and SIGHUP raise, and a run of git or plumb stops after its timeout.

A non-dry-run `write-entries` and every `config` hold an exclusive lock on a file of their own in the root,
`.plumb-publish.<PID>.<id>.lock`, held before its name exists and never reused, for the whole run, and refuse, before
any `backup:` line, a root another run holds or a `--started` time more than START_BUDGET_SECONDS ago; `stop` ends every
run that holds one and exits 0 once none does and START_BUDGET_SECONDS have passed since its own `--started` (T2-D61,
T2-D62).
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import tomlkit
import yaml

EXIT_PASS, EXIT_FAIL, EXIT_BAD_INPUT, EXIT_NOT_APPLICABLE, EXIT_HELD = 0, 1, 2, 3, 4
FAILURE, BAD_INPUT, NOT_APPLICABLE, WARNING = "failure:", "bad input:", "not applicable:", "warning:"
BACKUP, PUT_BACK, NEW, ENTRY_CHECKED, ENTRY_WRITTEN = "backup:", "put back:", "new:", "entry checked:", "entry written:"
TAG_LINE, SHA_LINE, ROOT_LINE, HELD = "tag:", "sha:", "root:", "held:"
PREFIXES = (FAILURE, BAD_INPUT, NOT_APPLICABLE, WARNING, BACKUP, PUT_BACK, NEW, ENTRY_CHECKED, ENTRY_WRITTEN, TAG_LINE,
            SHA_LINE, ROOT_LINE, HELD)  # each one is in SKILL.md (a test)

PLUMB_REMOTE = "https://github.com/quiet-development/plumb"
ACTION = "quiet-development/plumb"
AZURE_TEMPLATE = "ci/azure/plumb.yml"
SHA = re.compile(r"[0-9a-f]{40}")
TAG = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+")
ROOT = re.compile(r"[A-Za-z0-9._/-]+")
TAG_COMMENT = re.compile(r"#\s*(\S+)\s*$")
PASSED_VARIABLES = (
    "http_proxy", "https_proxy", "no_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "GIT_SSL_CAINFO", "GIT_SSL_CAPATH", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
)
CONFIGS = ("importlinter.composition.toml", "importlinter.edges.toml")
LAYOUT = "service-layout.toml"
DESIGN_DIR = "docs/design"
PLUMB_TIMEOUT_SECONDS = 480  # shorter than the Bash timeout the SKILL gives `PP config` (600000 ms; a test)
LS_REMOTE_TIMEOUT_SECONDS = 60  # a hang guard only: pin writes nothing and has no Bash timeout to stay under
UV_PYTHON_DIR_TIMEOUT_SECONDS = 30  # a hang guard; without the answer, uv finds its Python by its own default
# in the plumb root, one per write-entries (not --dry-run) or config run, never reused (T2-D61, T2-D62)
LOCK_FILE = re.compile(r"\.plumb-publish\.([0-9]+)\.([0-9a-f]{16})\.(lock|tmp)")
POLL_SECONDS = 0.2
CHILD_GRACE_SECONDS = 5  # run_clean: from SIGTERM to SIGKILL of its child
TERM_WAIT_SECONDS = 30  # stop: from SIGTERM to SIGKILL; longer than run_clean's own shutdown (a test)
KILL_WAIT_SECONDS = 5  # stop: after SIGKILL, before "won't end"
START_BUDGET_SECONDS = 540  # a run given --started refuses to write after this; stop's worst case (this + TERM_WAIT
# + KILL_WAIT + a poll) is under each Bash timeout (a test)


class Failure(Exception):
    """A named failure: exit 1."""


class BadInput(Exception):
    """Input the script can't read: exit 2."""


class NotApplicable(Exception):
    """Nothing to do here: exit 3."""


class Held(Exception):
    """Another Publish run holds the plumb root: exit 4, before any backup."""


class Stopped(BaseException):
    """SIGTERM or SIGHUP, raised so that `config`'s in-process put back runs (hardening, not the defence)."""


def warn(message: str) -> None:
    """A warning: the user must hear it; it changes no exit."""
    print(f"{WARNING} {message}", file=sys.stderr, flush=True)


def _stop(number: int, _frame: object) -> None:
    raise Stopped(f"stopped by {signal.Signals(number).name}")


# ---------------------------------------------------------------- the plumb-root lock (T2-D61)


@contextlib.contextmanager
def holding(root: Path, started: int | None = None):
    """Hold root's lock for the run in a file of its own, named with this PID; the file is held before its .lock name
    exists and its name is never used again (the review of f6b40f2 #1, #3). Refuses, before any backup: a --started time
    more than START_BUDGET_SECONDS ago (Failure), or a root another run holds (Held). The OS lets go of the lock however
    the run ends; the descriptor is not inherited, so plumb, a grandchild, never holds it."""
    _check_budget(started)  # before touching root: a late run leaves nothing behind
    name = f".plumb-publish.{os.getpid()}.{secrets.token_hex(8)}"
    staging, path = root / f"{name}.tmp", root / f"{name}.lock"
    descriptor = os.open(staging, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.rename(staging, path)  # the .lock name exists only once held
        except (BlockingIOError, FileNotFoundError):
            raise Failure("the lock file was swept before this run held it; run again") from None
        try:
            others = _holders(root, skip=path)
            if others:
                raise Held(f"another Publish run (PID {others[0]}) holds {root.as_posix()}")
            _check_budget(started)  # again, now that it holds the root
            yield
        finally:
            path.unlink(missing_ok=True)  # unlink, then close: never visible and free while alive
    finally:
        staging.unlink(missing_ok=True)
        os.close(descriptor)


def _check_budget(started: int | None) -> None:
    if started is not None and time.time() > started + START_BUDGET_SECONDS:
        raise Failure(f"started more than {START_BUDGET_SECONDS} s ago ({int(time.time()) - started} s): "
                      "refused before any write")


def _holders(root: Path, skip: Path | None = None) -> list[int]:
    """The PIDs, from their file names, of the runs that hold a lock file in root; a file no run holds (left by a
    SIGKILLed run) is unlinked. Each test is a shared lock, so two runs or two stops testing at once never make each
    other look like a holder. A held .tmp file is a run still starting: its PID counts."""
    held = []
    for entry in sorted(root.iterdir()):
        match = LOCK_FILE.fullmatch(entry.name)
        if match is None or entry == skip:
            continue
        try:
            descriptor = os.open(entry, os.O_RDONLY)
        except FileNotFoundError:
            continue
        try:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                held.append(int(match.group(1)))
                continue
            entry.unlink(missing_ok=True)
        finally:
            os.close(descriptor)
    return held


def _signal(pid: int, number: int) -> None:
    if pid > 0:  # never os.kill(0, …): that is the process group
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, number)


def stop(root: Path, started: float, term_wait: float = TERM_WAIT_SECONDS, kill_wait: float = KILL_WAIT_SECONDS,
         budget: float = START_BUDGET_SECONDS) -> None:
    """End every run that holds root's lock, and return only once none does and `budget` s have passed since `started`
    (stop's own start, which is after the start of any run it is called for): by then a run still starting has either
    taken the lock and been ended, or will refuse (the review of f6b40f2 #2). A PID is signalled only when it is read,
    in the same pass, from the name of a file a live run holds (#3). A run on another root is never touched."""
    boundary, sent = started + budget, {}
    while True:
        held = _holders(root)
        if not held and time.time() >= boundary:
            return
        now = time.monotonic()
        for pid in held:
            number, deadline = sent.get(pid, (None, now))
            if number is None:
                _signal(pid, signal.SIGTERM)
                sent[pid] = (signal.SIGTERM, now + term_wait)
            elif now >= deadline and number == signal.SIGTERM:
                _signal(pid, signal.SIGKILL)
                sent[pid] = (signal.SIGKILL, now + kill_wait)
            elif now >= deadline:
                raise Failure(f"a Publish run (PID {pid}) still holds {root.as_posix()} after SIGKILL")
        time.sleep(POLL_SECONDS)


# ---------------------------------------------------------------- form checks


def check_sha(value: str) -> str:
    if not SHA.fullmatch(value):
        raise Failure(f"plumb SHA {value!r} is not 40 lowercase hex characters")
    return value


def check_tag(value: str) -> str:
    if not TAG.fullmatch(value):
        raise Failure(f"plumb tag {value!r} does not match v<major>.<minor>.<patch>")
    return value


def check_root(value: str) -> str:
    parts = value.split("/")
    if not ROOT.fullmatch(value) or value.startswith("/") or ".." in parts:
        raise Failure(f"plumb root {value!r} is not a relative path of letters, digits, '.', '_', '-' and '/'")
    return value


# ---------------------------------------------------------------- the explicit environment


def clean_env(home: str) -> dict[str, str]:
    """PATH, proxy and CA variables, uv's Python dir; no git or uv config; HOME is the new empty directory."""
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": home,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "UV_NO_CONFIG": "1",
    }
    env.update({name: os.environ[name] for name in PASSED_VARIABLES if name in os.environ})
    uv = shutil.which("uv")
    if uv:
        try:
            found = subprocess.run([uv, "--no-config", "python", "dir"], capture_output=True, text=True, check=False,
                                   timeout=UV_PYTHON_DIR_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return env
        if found.returncode == 0 and found.stdout.strip():
            env["UV_PYTHON_INSTALL_DIR"] = found.stdout.strip()
    return env


def tool(name: str) -> str:
    """The tool's path on PATH. A missing tool is a named failure, not bad input: it is not input (review 5, nit 2)."""
    if (path := shutil.which(name)) is None:
        raise Failure(f"{name} not found on PATH")
    return path


def run_clean(argv: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
    """Run argv (no shell) from a new empty directory in the explicit environment; delete the directory after. On a
    timeout (seconds) or any exception (a signal included), stop the child before the exception goes on: a put back must not
    race a plumb that is still writing. The child stays in this process group, so a kill of the group reaches it. The
    directory delete ignores errors (review 4 #1): a grandchild still writing under HOME must not replace the timeout or
    signal with an OSError, which main reports as bad input."""
    empty = tempfile.mkdtemp(prefix="plumb-publish-")
    try:
        with subprocess.Popen(argv, cwd=empty, env=clean_env(empty), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True) as process:
            try:
                out, err = process.communicate(timeout=timeout)
            except BaseException:
                process.terminate()
                try:
                    process.wait(timeout=CHILD_GRACE_SECONDS)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                raise
    finally:
        shutil.rmtree(empty, ignore_errors=True)
    return subprocess.CompletedProcess(argv, process.returncode, out, err)


# ---------------------------------------------------------------- pin


@dataclass
class PlumbStep:
    file: str
    line: int
    ref: str
    comment: str | None
    check: str | None
    root: str


def _scalar(node: yaml.Node | None) -> str | None:
    return node.value if isinstance(node, yaml.ScalarNode) else None


def _mapping(node: yaml.Node | None) -> dict[str, yaml.Node]:
    if not isinstance(node, yaml.MappingNode):
        return {}
    return {k.value: v for k, v in node.value if isinstance(k, yaml.ScalarNode)}


def _walk(node: yaml.Node):
    yield node
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            yield from _walk(key)
            yield from _walk(value)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            yield from _walk(item)


def _comment(lines: list[str], node: yaml.ScalarNode) -> str | None:
    """The comment on the ref's own line, after the ref."""
    if node.end_mark.line != node.start_mark.line:
        return None
    rest = lines[node.end_mark.line][node.end_mark.column:]
    match = TAG_COMMENT.search(rest) if "#" in rest else None
    return match.group(1) if match else None


def _names_plumb(text: str) -> bool:
    return ACTION in text or AZURE_TEMPLATE in text


def _documents(path: Path, display: str) -> tuple[str, list[yaml.Node]]:
    """Every YAML document in the file. A file that names plumb must be readable; any other unreadable file has none."""
    text = path.read_text(encoding="utf-8", errors="replace")
    try:
        return text, [node for node in yaml.compose_all(text) if node is not None]
    except yaml.YAMLError as error:
        if _names_plumb(text):
            raise Failure(f"{display}: names plumb but is not readable YAML ({error.__class__.__name__})") from error
        return text, []


def plumb_steps(path: Path, display: str) -> list[PlumbStep]:
    text, documents = _documents(path, display)
    if not _names_plumb(text):
        return []
    lines = text.splitlines()
    steps = []
    for node in (node for document in documents for node in _walk(document)):
        step = _mapping(node)
        uses, template = _scalar(step.get("uses")), _scalar(step.get("template"))
        if uses and uses.startswith(ACTION + "@"):
            ref_node, inputs = step["uses"], _mapping(step.get("with"))
            ref = uses[len(ACTION) + 1:]
        elif template and template.split("@")[0].lstrip("/") == AZURE_TEMPLATE:
            inputs = _mapping(step.get("parameters"))
            ref_node = inputs.get("version")
            ref = _scalar(ref_node)
            if ref is None:
                raise Failure(f"{display}:{node.start_mark.line + 1}: plumb template step with no version")
        else:
            continue
        steps.append(PlumbStep(display, ref_node.start_mark.line + 1, ref.strip(), _comment(lines, ref_node),
                               _scalar(inputs.get("check")), _scalar(inputs.get("root")) or "."))
    return steps


YAML_SUFFIXES = (".yml", ".yaml")
NOT_SEARCHED = (".git", "node_modules", "venv", ".venv", "site-packages")


def entry_points(repo: Path) -> list[Path]:
    """The files CI starts from: GitHub's `.github/workflows/*`, and Azure's `azure-pipelines*` at the root."""
    workflows = repo / ".github" / "workflows"
    found = sorted(path for path in workflows.glob("*") if path.suffix in YAML_SUFFIXES) if workflows.is_dir() else []
    found += sorted(path for path in repo.glob("azure-pipelines*") if path.suffix in YAML_SUFFIXES)
    return [path for path in found if path.is_file()]


def _local_template(template: str) -> str | None:
    """The path of an Azure template in this repo (no `@resource`, or `@self`); None for another repo's."""
    local, at, resource = template.rpartition("@")
    if not at:
        return template
    return local if resource == "self" else None


def includes(path: Path, repo: Path) -> list[Path]:
    """The repo files a CI file runs: GitHub `uses: ./…` (a local action's action.yml, or a reusable workflow), and
    Azure `template:` paths with no `@resource` or with `@self` (Azure's rule: relative to the including file, or to
    the repo with a leading `/`). The template string, minus any `@resource` and a leading `/`, equal to
    `ci/azure/plumb.yml`, is plumb's step and is never followed: identity by the literal string, not the resolved
    path, for any resource alias (the alias is the user's choice)."""
    found = []
    for node in (node for document in _documents(path, str(path.relative_to(repo)))[1] for node in _walk(document)):
        step = _mapping(node)
        uses, template = _scalar(step.get("uses")), _scalar(step.get("template"))
        if uses and uses.startswith("./"):
            target: Path | None = repo / uses[2:]
            if target.is_dir():
                target = next((target / name for name in ("action.yml", "action.yaml") if (target / name).is_file()),
                              None)
        elif template and (local := _local_template(template)) and local.lstrip("/") != AZURE_TEMPLATE:
            target = repo / local.lstrip("/") if local.startswith("/") else path.parent / local
        else:
            continue
        if target is not None and target.is_file() and repo in target.resolve().parents:
            found.append(target.resolve())
    return found


def ci_files(repo: Path) -> list[Path]:
    """The entry points and every repo file they include, at any depth, each once."""
    repo = repo.resolve()
    queue = [path.resolve() for path in entry_points(repo)]
    seen: list[Path] = []
    while queue:
        path = queue.pop(0)
        if path not in seen:
            seen.append(path)
            queue += includes(path, repo)
    return seen


def unreached_files(repo: Path, reached: list[Path]) -> list[str]:
    """YAML files that name plumb but that no CI entry point reaches, so pin can't tell whether CI runs them. A file
    that can't be read is listed too: whether it names plumb is unknown. A directory below the root with its own
    `.git` (a file for a worktree or submodule, a directory for a clone) is another checkout, not the target: the walk
    does not go into it (review 5, nit 7)."""
    repo, found, paths = repo.resolve(), [], []
    for top, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in NOT_SEARCHED and not os.path.lexists(os.path.join(top, d, ".git"))]
        paths.extend(Path(top, name) for name in files)
    for path in sorted(paths):
        rel = path.relative_to(repo)
        if path.suffix not in YAML_SUFFIXES or any(part in NOT_SEARCHED for part in rel.parts) or not path.is_file():
            continue
        if path in reached:
            continue
        try:
            names = _names_plumb(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            names = True
        if names:
            found.append(str(rel))
    return found


def warn_unreached(repo: Path, names: list[str], refs: set[str]) -> None:
    """A warning for each unreached file, marked with its refs when they are not the CI's. Never raises."""
    for name in names:
        try:
            found = {step.ref for step in plumb_steps(repo / name, name)}
        except (Failure, OSError) as error:
            reason = str(error) if isinstance(error, Failure) else f"{name}: not readable ({error.strerror})"
            warn(f"{reason} (no CI entry point reaches it)")
            continue
        other = sorted(found - refs)
        warn(f"{name} (no CI entry point reaches it) names plumb"
             + (f" at {', '.join(other)}, not the CI's {', '.join(sorted(refs))}" if other else ""))


def resolve_tag(tag: str, remote: str) -> str:
    """The commit the tag names at plumb's remote: exact refs/tags/<tag> lines only, peeled if annotated."""
    git = tool("git")
    exact, peeled = f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"
    try:
        result = run_clean([git, "ls-remote", remote, exact, peeled], timeout=LS_REMOTE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        raise Failure(f"git ls-remote at plumb's remote did not finish in {LS_REMOTE_TIMEOUT_SECONDS} s") from None
    if result.returncode != 0:
        raise Failure(f"git ls-remote at plumb's remote failed (exit {result.returncode}): {result.stderr.strip()}")
    refs: dict[str, str] = {}
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if ref in (exact, peeled):
            if ref in refs:
                raise Failure(f"plumb's remote gives {ref} twice")
            refs[ref] = sha
    commit = refs.get(peeled) or refs.get(exact)
    if commit is None:
        raise Failure(f"plumb tag {tag} does not resolve at plumb's remote")
    return check_sha(commit)


def pin(repo: Path, remote: str, user_tag: str | None, user_root: str | None) -> tuple[str, str, str]:
    """(tag, SHA, root) of the one plumb that the target's CI runs (T2-D46)."""
    if user_tag is not None:
        tag, root = check_tag(user_tag), check_root(user_root or ".")
        return tag, resolve_tag(tag, remote), root
    files = ci_files(repo)
    steps = [step for path in files for step in plumb_steps(path, str(path.relative_to(repo.resolve())))]
    config_steps = [step for step in steps if step.check == "config"]
    if not config_steps:
        reached = [str(path.relative_to(repo.resolve())) for path in files
                   if _names_plumb(path.read_text(encoding="utf-8", errors="replace"))]
        unreached = unreached_files(repo, files)
        if reached or unreached:
            raise Failure("no plumb step with check: config was read, but plumb is named in: "
                          + ", ".join([f"{name} (run by CI)" for name in reached]
                                      + [f"{name} (no CI entry point reaches it)" for name in unreached]))
        raise NotApplicable("no plumb step with check: config in the target's CI")
    where = lambda step: f"{step.file}:{step.line}"  # noqa: E731
    refs = {step.ref for step in steps}
    warn_unreached(repo.resolve(), unreached_files(repo, files), refs)  # never supply the ref, never fail (design C)
    if len(refs) > 1:
        raise Failure("plumb steps name different refs: " + "; ".join(f"{where(s)} {s.ref}" for s in steps))
    ref = refs.pop()
    roots = {step.root for step in config_steps}
    if len(roots) > 1:
        raise Failure("config checks name different roots: " + "; ".join(f"{where(s)} {s.root}" for s in config_steps))
    root = check_root(roots.pop())
    if SHA.fullmatch(ref):
        comments = {step.comment for step in steps}
        missing = [where(step) for step in steps if step.comment is None]
        if missing:
            raise Failure(f"plumb SHA {ref} with no tag comment at " + ", ".join(missing))
        if len(comments) > 1:
            raise Failure("plumb steps name different tags: " + "; ".join(f"{where(s)} {s.comment}" for s in steps))
        tag = check_tag(comments.pop())
        resolved = resolve_tag(tag, remote)
        if resolved != ref:
            raise Failure(f"plumb tag {tag} resolves to {resolved} at plumb's remote, not the pinned {ref}")
        return tag, ref, root
    if TAG.fullmatch(ref):
        return ref, resolve_tag(ref, remote), root  # a bare tag: accepted until T2-r5 (T2-D46)
    raise Failure(f"plumb ref {ref!r} at {where(steps[0])} is neither a full SHA with its tag nor a tag")


# ---------------------------------------------------------------- the cleared document


def _cells(line: str) -> list[str]:
    """A table row's cells; a GFM-escaped `\\|` is part of a cell (`Receipt \\| None`), not a boundary."""
    text = line.strip()
    text = text[1:] if text.startswith("|") else text
    text = text[:-1] if text.endswith("|") and not text.endswith("\\|") else text
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", text)]


def table(text: str, heading: str, columns: tuple[str, ...], required: bool = True) -> list[dict[str, str]]:
    """The first Markdown table under `## <heading>`, as rows keyed by header. With required False, a section with no
    line starting with `|` is no rows; pipe lines with no valid header are still bad input."""
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == f"## {heading}")
    except StopIteration:
        raise BadInput(f"the document has no '## {heading}' section") from None
    rows: list[dict[str, str]] = []
    header: list[str] | None = None
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if not line.lstrip().startswith("|"):
            if header is not None:
                break
            continue
        cells = _cells(line)
        if header is None:
            header = cells
            if any(column not in header for column in columns):
                raise BadInput(f"{heading} table lacks a column of {columns}")
        elif not all(set(cell) <= set("-: ") for cell in cells):
            if len(cells) != len(header):
                raise BadInput(f"{heading} row has {len(cells)} cells, the header {len(header)}: {line.strip()}")
            rows.append(dict(zip(header, cells)))
    if header is None and required:
        raise BadInput(f"no table under '## {heading}'")
    return rows


@dataclass
class Service:
    name: str
    layer: str
    introduced_in: str
    contracts: list[str] = field(default_factory=list)


def read_document(path: Path) -> list[Service]:
    text = path.read_text(encoding="utf-8")
    increments = table(text, "Increments", ("ID", "Published"))
    live = {row["ID"] for row in increments if "withdrawn" not in row["Published"]}
    services = [Service(row["Service"], row["Layer"], row["Introduced in"])
                for row in table(text, "Services", ("Service", "Layer", "Introduced in"))]
    by_name = {service.name: service for service in services}
    for row in table(text, "Contracts", ("Service", "Contract"), required=False):
        service = by_name.get(row["Service"])
        if service is not None and row["Contract"] and row["Contract"] not in service.contracts:
            service.contracts.append(row["Contract"])
    for service in services:
        service.introduced_in = service.introduced_in if service.introduced_in in live else ""
    return services


def read_layout(root: Path) -> tuple[str, dict]:
    path = root / LAYOUT
    if not path.is_file():
        raise NotApplicable(f"no {LAYOUT} at {root}")
    try:
        text = path.read_bytes().decode("utf-8")  # bytes as they are: a CRLF file keeps its line ends
    except UnicodeDecodeError as error:
        raise BadInput(f"{path}: not UTF-8: {error}") from error
    try:
        return text, tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise BadInput(f"{path}: not valid TOML: {error}") from error


def new_services(root: Path, document: Path) -> tuple[list[Service], list[str]]:
    """New services (live `Introduced in`, no entry by parsed key), and step 1's failures (T2-D45)."""
    _, layout = read_layout(root)
    entries = layout.get("services", {})
    if not isinstance(entries, dict):
        raise BadInput(f"{LAYOUT}: 'services' is not a table")
    new, failures = [], []
    for service in read_document(document):
        entry = entries.get(service.name)
        if entry is None:
            if service.introduced_in:
                new.append(service)
            else:
                failures.append(f"{service.name}: a referenced or stranded row with no entry in {LAYOUT}")
            continue
        if not isinstance(entry, dict):
            failures.append(f"{service.name}: its {LAYOUT} entry is not a table")
            continue
        if entry.get("layer") != service.layer:
            failures.append(f"{service.name}: Layer {service.layer} in the document, {entry.get('layer')} in {LAYOUT}")
        if service.layer != "Client":
            bound = entry.get("contracts", {})
            for contract in service.contracts:
                if not isinstance(bound, dict) or contract not in bound:
                    failures.append(f"{service.name}: Contract {contract} has no binding in its {LAYOUT} entry")
    return new, failures


# ---------------------------------------------------------------- write-entries


def entries_from_answers(new: list[Service], answers: object) -> list[tuple[Service, dict]]:
    if not isinstance(answers, dict):
        raise BadInput("answers must be a JSON object keyed by service name")
    names = {service.name for service in new}
    if set(answers) != names:
        raise BadInput(f"answers name {sorted(answers)}, the new services are {sorted(names)}")
    out = []
    for service in new:
        answer = answers[service.name]
        keys = {"package"} if service.layer == "Client" else {"package", "contract", "contracts"}
        if not isinstance(answer, dict) or set(answer) != keys:
            raise BadInput(f"{service.name} ({service.layer}): the answer must have exactly {sorted(keys)}")
        if not all(isinstance(answer[k], str) and answer[k] for k in keys - {"contracts"}):
            raise BadInput(f"{service.name}: package and contract must be non-empty strings")
        entry = {"layer": service.layer, "package": answer["package"]}
        if service.layer != "Client":
            bindings = answer["contracts"]
            if not isinstance(bindings, dict) or set(bindings) != set(service.contracts) or not all(
                    isinstance(v, str) and v for v in bindings.values()):
                raise BadInput(f"{service.name}: contracts must bind exactly {service.contracts}, each to a class")
            entry["contract"] = answer["contract"]
            entry["contracts"] = {contract: bindings[contract] for contract in service.contracts}
        out.append((service, entry))
    return out


def render(entries: list[tuple[Service, dict]]) -> str:
    """The new entries as TOML text, every key and value escaped by tomlkit."""
    doc = tomlkit.document()
    services = tomlkit.table(is_super_table=True)
    for service, entry in entries:
        body = tomlkit.table()
        for key in ("layer", "package", "contract"):
            if key in entry:
                body.add(key, entry[key])
        if "contracts" in entry:
            bindings = tomlkit.table()
            for contract, cls in entry["contracts"].items():
                bindings.add(contract, cls)
            body.add("contracts", bindings)
        services.add(service.name, body)
    doc.add("services", services)
    return tomlkit.dumps(doc)


def backup(root: Path, name: str) -> tuple[bytes | None, Path | None]:
    """Save the file as it is outside the repo and print `backup: <file> <path>`, or `backup: <file> absent`; flushed
    before the caller writes. Returns its bytes and the backup's path (None, None if absent)."""
    path = root / name
    if not path.is_file():
        print(f"{BACKUP} {name} absent", flush=True)
        return None, None
    content = path.read_bytes()
    descriptor, saved = tempfile.mkstemp(prefix=f"{name}.", suffix=".backup")  # outside the repo
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(content)
    print(f"{BACKUP} {name} {saved}", flush=True)
    return content, Path(saved)


def write_entries(root: Path, document: Path, answers: object, dry_run: bool = False) -> tuple[list[str], Path | None]:
    """Append the new entries; with dry_run, every check and no write. Returns the names and the layout's backup."""
    new, failures = new_services(root, document)
    if failures:
        raise Failure("step 1 failures: " + "; ".join(failures))
    entries = entries_from_answers(new, answers)
    if not entries:
        return [], None
    old_text, old = read_layout(root)
    eol = "\r\n" if "\r\n" in old_text else "\n"
    added = render(entries).lstrip("\n")
    added = added if added.endswith("\n") else added + "\n"
    text = old_text + ("" if old_text.endswith("\n") or not old_text else eol) + eol + added.replace("\n", eol)
    try:
        parsed = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise Failure(f"the entries can't be appended to {LAYOUT} as it is written: {error}") from error
    expected = dict(old)
    expected["services"] = {**old.get("services", {}), **{service.name: entry for service, entry in entries}}
    if parsed != expected or not text.startswith(old_text):
        raise Failure(f"appending the entries would change {LAYOUT} beyond the new entries")
    names = [service.name for service, _ in entries]
    if dry_run:
        return names, None
    path = root / LAYOUT
    _, saved = backup(root, LAYOUT)
    temporary = path.with_name(f".{LAYOUT}.plumb-publish")
    temporary.write_bytes(text.encode("utf-8"))
    os.replace(temporary, path)
    return names, saved


# ---------------------------------------------------------------- config


def plumb_copy(root: Path, copy: Path) -> None:
    """Copy what `plumb config` reads into copy: the layout, `docs/design/*.md` and both configs (plumb v0.4.0 reads
    nothing else under --root). If a later plumb reads more, the target's config-check, run on the real repo, fails."""
    for name in (LAYOUT, *CONFIGS):
        if (root / name).is_file():
            shutil.copyfile(root / name, copy / name)
    design = root / DESIGN_DIR
    if design.is_dir():
        (copy / DESIGN_DIR).mkdir(parents=True)
        for document in sorted(design.glob("*.md")):
            if document.is_file():
                shutil.copyfile(document, copy / DESIGN_DIR / document.name)


def config(root: Path, sha: str) -> subprocess.CompletedProcess[str]:
    """`plumb config` at the SHA, on a copy of what it reads in a new temporary directory, never in the repo: a plumb
    left running by a kill writes where nobody reads. Only on exit 0 are the two configs moved in, one `os.replace`
    each. Before that, a backup of both configs; if the second move fails, the first is put back in process."""
    sha = check_sha(sha)
    uvx = tool("uvx")
    before = {name: backup(root, name)[0] for name in CONFIGS}
    copy = Path(tempfile.mkdtemp(prefix="plumb-root-")).resolve()
    try:
        plumb_copy(root, copy)
        try:
            result = run_clean([uvx, "--from", f"git+{PLUMB_REMOTE}@{sha}", "plumb", "config", "--root", str(copy)],
                               timeout=PLUMB_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            raise Failure(f"plumb config did not finish in {PLUMB_TIMEOUT_SECONDS} s; stopped") from None
        shown = str(root.resolve())
        result = subprocess.CompletedProcess(result.args, result.returncode,
                                             result.stdout.replace(str(copy), shown),
                                             result.stderr.replace(str(copy), shown))
        if result.returncode != 0:
            return result
        if missing := [name for name in CONFIGS if not (copy / name).is_file()]:
            raise Failure(f"plumb config exited 0 but wrote no {', '.join(missing)}")
        moved: list[str] = []
        try:
            for name in CONFIGS:
                staged = root / f".{name}.plumb-publish"
                shutil.copyfile(copy / name, staged)
                os.replace(staged, root / name)
                moved.append(name)
        except BaseException:
            for name in moved:
                if before[name] is None:
                    (root / name).unlink(missing_ok=True)
                else:
                    (root / name).write_bytes(before[name])
                print(f"{PUT_BACK} {name}", file=sys.stderr)
            for name in CONFIGS:
                (root / f".{name}.plumb-publish").unlink(missing_ok=True)
            raise
        return result
    finally:
        shutil.rmtree(copy, ignore_errors=True)


# ---------------------------------------------------------------- command line


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish's plumb steps (wayfinder).")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("pin", help="the plumb the target's CI runs: tag, SHA, root")
    p.add_argument("--tag", help="the user's tag, when the CI has no config check")
    p.add_argument("--root", help="the user's plumb root, with --tag")
    p.add_argument("--remote", default=PLUMB_REMOTE, help=argparse.SUPPRESS)  # tests only
    for name in ("new-services", "write-entries"):
        c = commands.add_parser(name)
        c.add_argument("--root", required=True)
        c.add_argument("--document", required=True, type=Path)
        if name == "write-entries":
            c.add_argument("--answers", required=True, type=Path)
            c.add_argument("--dry-run", action="store_true", help="every check, no write (Publish step 1)")
    c = commands.add_parser("config")
    c.add_argument("--sha", required=True)
    c.add_argument("--root", required=True)
    for c in (commands.choices["write-entries"], c):
        c.add_argument("--started", type=int, help="the start time (date +%%s); refused after START_BUDGET_SECONDS")
    c = commands.add_parser("stop", help="end every run that holds the plumb root's lock")
    c.add_argument("--root", required=True)
    c.add_argument("--started", required=True, type=int, help="stop's own start time (date +%%s)")
    args = parser.parse_args(argv)
    try:
        if args.command == "pin":
            if args.root is not None and args.tag is None:
                raise BadInput("--root goes with --tag")
            tag, sha, root = pin(Path.cwd(), args.remote, args.tag, args.root)
            print(f"plumb {tag} ({sha})\n{TAG_LINE} {tag}\n{SHA_LINE} {sha}\n{ROOT_LINE} {root}")
            return EXIT_PASS
        root = Path(check_root(args.root))
        if args.command == "stop":
            stop(root, args.started)
            return EXIT_PASS
        if args.command == "new-services":
            new, failures = new_services(root, args.document)
            for service in new:
                print(f"{NEW} {service.name} ({service.layer})"
                      + ("" if service.layer == "Client" else f" contracts: {', '.join(service.contracts)}"))
            for failure in failures:
                print(f"{FAILURE} {failure}")
            return EXIT_FAIL if failures else EXIT_PASS
        if args.command == "write-entries":
            try:
                answers = json.loads(args.answers.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise BadInput(f"answers file: {error}") from error
            if args.dry_run:
                names, _ = write_entries(root, args.document, answers, dry_run=True)
            else:
                with holding(root, args.started):
                    names, _ = write_entries(root, args.document, answers)
            for name in names:
                print(f"{ENTRY_CHECKED if args.dry_run else ENTRY_WRITTEN} {name}")
            return EXIT_PASS
        with holding(root, args.started):
            result = config(root, args.sha)
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        return EXIT_PASS if result.returncode == 0 else EXIT_FAIL
    except Held as error:
        print(f"{HELD} {error}", file=sys.stderr)
        return EXIT_HELD
    except (Failure, Stopped) as error:
        print(f"{FAILURE} {error}", file=sys.stderr)
        return EXIT_FAIL
    except (BadInput, OSError) as error:
        print(f"{BAD_INPUT} {error}", file=sys.stderr)
        return EXIT_BAD_INPUT
    except NotApplicable as error:
        print(f"{NOT_APPLICABLE} {error}")
        return EXIT_NOT_APPLICABLE


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGHUP, _stop)
    sys.exit(main())
