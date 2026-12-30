"""plumb_publish.py (T2-pub-3). A local bare repo stands in for plumb's remote, so tag resolution runs real git.

Needs the script's PEP 723 requirements; without them this module is skipped, so the other wayfinder tests still run,
and test_plumb_publish_requirements.py fails with the full-run command (review 4 #2).
"""

import contextlib
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

tomllib = pytest.importorskip("tomllib", reason="needs Python >= 3.11 (see test_plumb_publish_requirements.py)")
pytest.importorskip("yaml", reason="needs pyyaml (see test_plumb_publish_requirements.py)")
pytest.importorskip("tomlkit", reason="needs tomlkit (see test_plumb_publish_requirements.py)")

import plumb_publish as pp  # noqa: E402

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "plumb_publish.py"
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", "-c", "tag.gpgSign=false",
       "-c", "commit.gpgSign=false"]


def git(cwd: Path, *args: str) -> str:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run([*GIT, *args], cwd=cwd, env=env, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def remote(tmp_path: Path) -> dict[str, str]:
    """A plumb stand-in: v0.1.0 (light) on c1, v0.2.0 (annotated) on c2, and a branch named to fool ls-remote."""
    work = tmp_path / "plumb-work"
    work.mkdir()
    git(work, "init", "-q")
    git(work, "commit", "-q", "--allow-empty", "-m", "c1")
    c1 = git(work, "rev-parse", "HEAD")
    git(work, "tag", "v0.1.0")
    git(work, "commit", "-q", "--allow-empty", "-m", "c2")
    c2 = git(work, "rev-parse", "HEAD")
    git(work, "tag", "-a", "v0.2.0", "-m", "annotated")
    git(work, "branch", "x/refs/tags/v0.1.0", c2)
    bare = tmp_path / "plumb.git"
    git(tmp_path, "clone", "-q", "--bare", str(work), str(bare))
    return {"url": str(bare), "c1": c1, "c2": c2}


def workflow(repo: Path, body: str, name: str = "ci.yml") -> None:
    path = repo / ".github" / "workflows" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def gh_steps(*refs: str, root: str | None = None) -> str:
    steps = []
    for i, ref in enumerate(refs):
        extra = "          check: config\n" if i == 0 else "          check: edge-rules\n"
        if i == 0 and root:
            extra += f"          root: {root}\n"
        steps.append(f"      - uses: quiet-development/plumb@{ref}\n        with:\n{extra}")
    return "jobs:\n  a:\n    steps:\n" + "".join(steps)


# ---------------------------------------------------------------- pin


def test_sha_with_its_tag_passes_and_names_root(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c1']} # v0.1.0", f"{remote['c1']}   #v0.1.0", root="svc/app"))
    assert pp.pin(tmp_path, remote["url"], None, None) == ("v0.1.0", remote["c1"], "svc/app")


def test_annotated_tag_is_peeled_and_branch_with_tag_name_ignored(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c2']} # v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[1] == remote["c2"]
    assert pp.resolve_tag("v0.1.0", remote["url"]) == remote["c1"]  # not the x/refs/tags/v0.1.0 branch's c2


def test_stale_tag_fails_naming_both(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c2']} # v0.1.0"))
    with pytest.raises(pp.Failure, match=f"v0.1.0 resolves to {remote['c1']}.*not the pinned {remote['c2']}"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_two_shas_fail(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c1']} # v0.1.0", f"{remote['c2']} # v0.2.0"))
    with pytest.raises(pp.Failure, match="different refs"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_two_tags_on_one_sha_fail(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c1']} # v0.1.0", f"{remote['c1']} # v0.2.0"))
    with pytest.raises(pp.Failure, match="different tags"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_sha_with_no_tag_comment_fails(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(remote["c1"]))
    with pytest.raises(pp.Failure, match="no tag comment"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_bare_tag_resolves_to_its_sha(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps("v0.2.0", "v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None) == ("v0.2.0", remote["c2"], ".")


def test_unknown_tag_fails(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps("v9.9.9"))
    with pytest.raises(pp.Failure, match="does not resolve"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_bad_forms_fail_before_any_command(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c1']} # v0.1.0'; rm -rf"))
    with pytest.raises(pp.Failure):
        pp.pin(tmp_path, remote["url"], None, None)
    workflow(tmp_path, gh_steps(f"{remote['c1']} # v0.1.0", root="../up"))
    with pytest.raises(pp.Failure, match="plumb root"):
        pp.pin(tmp_path, remote["url"], None, None)


def put(repo: Path, rel: str, body: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def azure_step(ref: str, check: str = "config") -> str:
    return (f"steps:\n  - template: ci/azure/plumb.yml@plumb\n    parameters:\n      version: {ref}\n"
            f"      check: {check}\n")


def test_azure_template_included_from_a_hidden_directory_is_found(tmp_path: Path, remote: dict) -> None:
    put(tmp_path, ".azure-pipelines/ci.yml", azure_step(f"{remote['c1']} # v0.1.0"))
    put(tmp_path, "azure-pipelines.yml", "steps:\n  - template: .azure-pipelines/ci.yml\n")
    assert pp.pin(tmp_path, remote["url"], None, None)[:2] == ("v0.1.0", remote["c1"])


def test_local_action_used_by_a_workflow_is_found(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, "jobs:\n  a:\n    steps:\n      - uses: ./tools/plumb-check\n")
    put(tmp_path, "tools/plumb-check/action.yml", "runs:\n  using: composite\n  steps:\n" + gh_steps("v0.1.0").split("\n", 3)[3])
    assert pp.pin(tmp_path, remote["url"], None, None)[:2] == ("v0.1.0", remote["c1"])


def test_unreached_files_are_warnings_and_never_supply_the_ref(tmp_path: Path, remote: dict,
                                                               capsys: pytest.CaptureFixture) -> None:
    workflow(tmp_path, gh_steps("v0.1.0"))
    put(tmp_path, ".github/actions/old/action.yml", gh_steps("v0.2.0"))
    put(tmp_path, "docs/examples/plumb-ci.yml", gh_steps("v0.1.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"
    assert capsys.readouterr().err.splitlines() == [
        "warning: .github/actions/old/action.yml (no CI entry point reaches it) names plumb at v0.2.0, not the CI's "
        "v0.1.0",
        "warning: docs/examples/plumb-ci.yml (no CI entry point reaches it) names plumb",
    ]


def test_a_hidden_pipeline_at_another_ref_is_a_warning_with_exit_0(tmp_path: Path, remote: dict,
                                                                    monkeypatch: pytest.MonkeyPatch,
                                                                    capsys: pytest.CaptureFixture) -> None:
    workflow(tmp_path, gh_steps(f"{remote['c1']} # v0.1.0"))
    put(tmp_path, "pipelines/hidden.yml", azure_step("v0.2.0"))
    monkeypatch.chdir(tmp_path)
    assert pp.main(["pin", "--remote", remote["url"]]) == pp.EXIT_PASS
    out, err = capsys.readouterr()
    assert f"sha: {remote['c1']}" in out.splitlines()
    assert err.startswith("warning: pipelines/hidden.yml (no CI entry point reaches it)") and "v0.2.0" in err
    put(tmp_path, "pipelines/hidden.yml", "steps:\n  - template: ci/azure/plumb.yml@plumb\n    bad: [\n")
    assert pp.main(["pin", "--remote", remote["url"]]) == pp.EXIT_PASS
    err = capsys.readouterr().err
    assert err.startswith("warning: pipelines/hidden.yml") and "not readable YAML" in err


def test_every_prefix_the_script_prints_is_in_the_skill() -> None:
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    assert [prefix for prefix in pp.PREFIXES if f"`{prefix}" not in skill] == []
    used = skill.replace("_Avoid_: stray, orphan", "")  # the word is named only where it is rejected
    assert "stray" not in used.lower() and "stray" not in SCRIPT.read_text(encoding="utf-8").lower()


def test_plumb_named_only_outside_ci_is_a_named_failure(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, "jobs:\n  a:\n    steps:\n      - run: make\n")
    put(tmp_path, "docs/examples/plumb-ci.yml", gh_steps("v0.2.0"))
    with pytest.raises(pp.Failure, match="plumb is named in: docs/examples/plumb-ci.yml"):
        pp.pin(tmp_path, remote["url"], None, None)
    (tmp_path / "docs/examples/plumb-ci.yml").unlink()
    with pytest.raises(pp.NotApplicable):
        pp.pin(tmp_path, remote["url"], None, None)


def test_azure_template_with_a_leading_slash_is_read(tmp_path: Path, remote: dict) -> None:
    put(tmp_path, "azure-pipelines.yml", azure_step("v0.1.0").replace("template: ci/", "template: /ci/"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"


def test_azure_template_at_self_is_a_local_include(tmp_path: Path, remote: dict) -> None:
    """Azure, https://learn.microsoft.com/en-us/azure/devops/pipelines/process/templates, "Reference template paths":
    "Template paths can be an absolute path within the repository or relative to the file that does the including.
    To use an absolute path, the template path must start with a `/`." and "Store templates in other repositories":
    "You can also use `@self` to refer to the repository where the original pipeline was found." """
    put(tmp_path, "azure-pipelines.yml", "steps:\n  - template: ci/main.yml\n")
    put(tmp_path, "ci/main.yml", "steps:\n  - template: steps/plumb.yml@self\n")  # ci/steps/plumb.yml
    put(tmp_path, "ci/steps/plumb.yml", azure_step("v0.1.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"
    put(tmp_path, "ci/main.yml", "steps:\n  - template: /pipelines/plumb.yml@self\n")  # from the repo's root
    put(tmp_path, "pipelines/plumb.yml", azure_step("v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.2.0"
    put(tmp_path, "ci/main.yml", "steps:\n  - template: pipelines/plumb.yml@other\n")  # another repo: not read
    with pytest.raises(pp.Failure, match=r"pipelines/plumb\.yml \(no CI entry point reaches it\)"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_the_targets_own_plumb_template_path_at_self_is_plumbs_step(tmp_path: Path, remote: dict) -> None:
    """Decided (T2-pub-3; Juval 2026-12-23 agreed): the template string, minus any `@resource` and a leading `/`,
    equal to `ci/azure/plumb.yml`, is plumb's step and is never followed. So `ci/azure/plumb.yml@self` is read by its
    version, as the same string with no resource is, and the target's own file at that path is not followed."""
    put(tmp_path, "azure-pipelines.yml", azure_step("v0.1.0").replace("@plumb", "@self"))
    put(tmp_path, "ci/azure/plumb.yml", "steps:\n  - template: ../../other.yml\n")
    put(tmp_path, "other.yml", azure_step("v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"


def test_ci_file_naming_plumb_with_no_config_step_read_is_a_named_failure(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, gh_steps("v0.1.0").replace("check: config", "check: ${{ matrix.check }}"))
    with pytest.raises(pp.Failure, match=r"plumb is named in: \.github/workflows/ci\.yml \(run by CI\)"):
        pp.pin(tmp_path, remote["url"], None, None)


def test_plumb_step_in_a_second_yaml_document_is_found(tmp_path: Path, remote: dict) -> None:
    put(tmp_path, "azure-pipelines.yml", "name: first\n---\n" + azure_step("v0.1.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"


def test_azure_template_step_is_read(tmp_path: Path, remote: dict) -> None:
    (tmp_path / "azure-pipelines.yml").write_text(
        "steps:\n  - template: ci/azure/plumb.yml@plumb\n    parameters:\n"
        f"      version: {remote['c1']} # v0.1.0\n      check: config\n", encoding="utf-8")
    assert pp.pin(tmp_path, remote["url"], None, None) == ("v0.1.0", remote["c1"], ".")


def test_no_config_check_is_not_applicable_and_user_tag_resolves(tmp_path: Path, remote: dict) -> None:
    workflow(tmp_path, "jobs: {}\n")
    with pytest.raises(pp.NotApplicable):
        pp.pin(tmp_path, remote["url"], None, None)
    assert pp.pin(tmp_path, remote["url"], "v0.1.0", "app") == ("v0.1.0", remote["c1"], "app")


def test_clean_env_passes_proxy_and_ca_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GH_TOKEN", "secret")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy:3128")
    monkeypatch.setenv("SSL_CERT_FILE", "/etc/ca.pem")
    monkeypatch.setenv("UV_INDEX_URL", "http://dead")
    env = pp.clean_env("/empty")
    assert "GH_TOKEN" not in env and "UV_INDEX_URL" not in env
    assert env["HTTPS_PROXY"] == "http://proxy:3128" and env["SSL_CERT_FILE"] == "/etc/ca.pem"
    assert env["HOME"] == "/empty" and env["GIT_CONFIG_GLOBAL"] == os.devnull and env["UV_NO_CONFIG"] == "1"
    if shutil.which("uv"):
        assert env["UV_PYTHON_INSTALL_DIR"]


def test_each_run_has_its_own_timeout(tmp_path: Path, remote: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[float] = []
    real = pp.run_clean

    def spy(argv: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
        seen.append(timeout)
        return real(argv, timeout) if "ls-remote" in argv else subprocess.CompletedProcess(argv, 1, "", "")

    monkeypatch.setattr(pp, "run_clean", spy)
    pp.resolve_tag("v0.1.0", remote["url"])
    pp.config(tmp_path, "a" * 40)
    assert seen == [pp.LS_REMOTE_TIMEOUT_SECONDS, pp.PLUMB_TIMEOUT_SECONDS]
    assert pp.LS_REMOTE_TIMEOUT_SECONDS < pp.PLUMB_TIMEOUT_SECONDS


def test_clean_env_survives_a_hung_uv_python_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    def hang(argv, **kw):
        assert kw["timeout"] == pp.UV_PYTHON_DIR_TIMEOUT_SECONDS
        raise subprocess.TimeoutExpired(argv, kw["timeout"])

    monkeypatch.setattr(pp.shutil, "which", lambda name: "/bin/uv")
    monkeypatch.setattr(pp.subprocess, "run", hang)
    assert "UV_PYTHON_INSTALL_DIR" not in pp.clean_env("/empty")


# ---------------------------------------------------------------- new-services and write-entries

DOCUMENT = """# d

## Services

| Service | Layer | Encapsulates | Introduced in | Calls |
|---|---|---|---|---|
| Clock | Utility | time | I1 | none |
| PricingEngine | Engine | pricing | I2 | none |
| Billing | Manager | billing | I3 | PricingEngine, Clock |
| Shell | Client | prompts | I4 | Billing |
| Old | Engine | old | I5 | none |
{extra}
## Contracts

| Service | Contract | Operation | Input | Output | Type pair |
|---|---|---|---|---|---|
| Clock | Clock | tell | | t | |
| PricingEngine | PricingEngine | price | a | b | |
| Billing | Billing | bill | a | b | |
| Billing | Invoicing | invoice | a | Receipt \\| None | |
| Billing | Billing | rebill | a | b | |
| Shell | Shell | bill | a | b | |
| Old | Old | x | a | b | |

## Increments

| ID | Increment | Published |
|---|---|---|
| I1 | a | r1 |
| I2 | b | r1 |
| I3 | c | r2 |
| I4 | d | r2 |
| I5 | e | r1, withdrawn r2 |
"""

LAYOUT = """root_package = "x"

[services]
Clock = { layer = "Utility", package = "x.clock", contract = "x.clock.contract", contracts = { Clock = "Clock" } }

[services."PricingEngine"]
layer = "Engine"
package = "x.pricing"
contract = "x.pricing.contract"
contracts.PricingEngine = "PricingEngine"

[services.Old]
layer = "Engine"
package = "x.old"
contract = "x.old.contract"
contracts.Old = "Old\""""  # no final newline


def target(tmp_path: Path, layout: str = LAYOUT, extra: str = "") -> tuple[Path, Path]:
    root = tmp_path / "it's"
    root.mkdir()
    (root / "service-layout.toml").write_text(layout, encoding="utf-8")
    document = root / "design.md"
    document.write_text(DOCUMENT.format(extra=extra), encoding="utf-8")
    return root, document


ANSWERS = {
    "Billing": {"package": "x.billing", "contract": "x.billing.contract",
                "contracts": {"Billing": "Billing", "Invoicing": "It's \"quoted\" \\ here"}},
    "Shell": {"package": "x.shell"},
}


def test_new_services_found_by_parsed_key(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    new, failures = pp.new_services(root, document)
    assert failures == []
    assert [(s.name, s.layer, s.contracts) for s in new] == [
        ("Billing", "Manager", ["Billing", "Invoicing"]), ("Shell", "Client", ["Shell"])]


def test_step_one_failures(tmp_path: Path) -> None:
    layout = LAYOUT.replace('layer = "Engine"\npackage = "x.pricing"', 'layer = "Manager"\npackage = "x.pricing"')
    layout = layout.replace("contracts.Old = ", "notcontracts = ")
    extra = "| Ext | ResourceAccess | | | |\n| Gone | Engine | gone | I5 | none |\n"
    root, document = target(tmp_path, layout, extra)
    _, failures = pp.new_services(root, document)
    assert failures == [
        "PricingEngine: Layer Engine in the document, Manager in service-layout.toml",
        "Old: Contract Old has no binding in its service-layout.toml entry",
        "Ext: a referenced or stranded row with no entry in service-layout.toml",
        "Gone: a referenced or stranded row with no entry in service-layout.toml",
    ]


def test_client_with_entry_needs_no_binding(tmp_path: Path) -> None:
    root, document = target(tmp_path, LAYOUT + '\n\n[services.Shell]\nlayer = "Client"\npackage = "x.shell"\n')
    new, failures = pp.new_services(root, document)
    assert failures == [] and [s.name for s in new] == ["Billing"]


def test_write_entries_appends_escaped_and_changes_nothing_else(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    names, backup = pp.write_entries(root, document, ANSWERS)
    assert names == ["Billing", "Shell"]
    assert backup is not None and backup.read_text(encoding="utf-8") == LAYOUT and root not in backup.parents
    text = (root / "service-layout.toml").read_text(encoding="utf-8")
    assert text.startswith(LAYOUT + "\n") and text.endswith("\n") and not text.endswith("\n\n")
    parsed = tomllib.loads(text)
    assert parsed["services"]["Billing"] == {"layer": "Manager", **ANSWERS["Billing"]}
    assert parsed["services"]["Shell"] == {"layer": "Client", "package": "x.shell"}
    assert parsed["services"]["Old"]["contracts"] == {"Old": "Old"}
    assert pp.new_services(root, document) == ([], [])


def test_write_entries_dry_run_checks_and_writes_nothing(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    assert pp.write_entries(root, document, ANSWERS, dry_run=True) == (["Billing", "Shell"], None)
    assert (root / "service-layout.toml").read_text(encoding="utf-8") == LAYOUT
    with pytest.raises(pp.BadInput):
        pp.write_entries(root, document, {"Billing": ANSWERS["Billing"]}, dry_run=True)


def test_write_entries_keeps_crlf_bytes_and_appends_only(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    old = LAYOUT.replace("\n", "\r\n").encode("utf-8")
    (root / "service-layout.toml").write_bytes(old)
    pp.write_entries(root, document, ANSWERS)
    new = (root / "service-layout.toml").read_bytes()
    assert new.startswith(old) and b"\n" not in new.replace(b"\r\n", b"")
    assert tomllib.loads(new.decode("utf-8"))["services"]["Shell"] == {"layer": "Client", "package": "x.shell"}


def test_write_entries_refuses_wrong_answers_and_writes_nothing(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    bad = [
        {"Billing": ANSWERS["Billing"]},
        {**ANSWERS, "Shell": {"package": "x.shell", "contract": "x"}},
        {**ANSWERS, "Billing": {**ANSWERS["Billing"], "contracts": {"Billing": "B"}}},
        {**ANSWERS, "Billing": {**ANSWERS["Billing"], "layer": "Engine"}},
    ]
    for answers in bad:
        with pytest.raises(pp.BadInput):
            pp.write_entries(root, document, answers)
        with pytest.raises(pp.BadInput):
            pp.write_entries(root, document, answers, dry_run=True)
    assert (root / "service-layout.toml").read_text(encoding="utf-8") == LAYOUT


def test_write_entries_refuses_a_layout_it_cannot_extend(tmp_path: Path) -> None:
    layout = 'root_package = "x"\nservices = { Clock = { layer = "Utility", package = "p", contract = "c", ' \
             'contracts = { Clock = "Clock" } }, PricingEngine = { layer = "Engine", package = "p", contract = "c", ' \
             'contracts = { PricingEngine = "P" } }, Old = { layer = "Engine", package = "p", contract = "c", ' \
             'contracts = { Old = "O" } } }\n'
    root, document = target(tmp_path, layout)
    assert pp.new_services(root, document)[1] == []
    with pytest.raises(pp.Failure, match="can't be appended"):
        pp.write_entries(root, document, ANSWERS, dry_run=True)
    with pytest.raises(pp.Failure, match="can't be appended"):
        pp.write_entries(root, document, ANSWERS)
    assert (root / "service-layout.toml").read_text(encoding="utf-8") == layout


def test_contracts_with_no_table_is_no_rows(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    text = document.read_text(encoding="utf-8")
    start, end = text.index("## Contracts"), text.index("## Increments")
    document.write_text(text[:start] + "## Contracts\n\nNone.\n\n" + text[end:], encoding="utf-8")
    assert all(service.contracts == [] for service in pp.read_document(document))
    document.write_text(text[:start] + "## Contracts\n\n| Service | Kind |\n|---|---|\n\n" + text[end:], encoding="utf-8")
    with pytest.raises(pp.BadInput, match="Contracts table lacks a column"):
        pp.read_document(document)
    services = text.index("## Services")
    document.write_text(text[:services] + "## Services\n\nNone.\n\n" + text[start:], encoding="utf-8")
    with pytest.raises(pp.BadInput, match="no table under '## Services'"):
        pp.read_document(document)


def test_no_layout_is_not_applicable(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    (root / "service-layout.toml").unlink()
    with pytest.raises(pp.NotApplicable):
        pp.new_services(root, document)


# ---------------------------------------------------------------- config


def put_back(root: Path, *outputs: str) -> None:
    """The SKILL's put back rule, applied mechanically to the `backup:` lines write-entries and config printed."""
    for line in (line for output in outputs for line in output.splitlines() if line.startswith("backup: ")):
        _, name, where = line.split(" ", 2)
        if where == "absent":
            (root / name).unlink(missing_ok=True)
        else:
            shutil.copyfile(where, root / name)


def script(root: Path, *args: str, **kw) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root, capture_output=True, text=True, check=False,
                          **kw)


FAKE_UVX = """#!/bin/sh
for arg; do root=$arg; done
writer() {{
  printf 'new\\n' > "$root/importlinter.composition.toml"
  printf 'new\\n' > "$root/importlinter.edges.toml"
  touch "{marks}/ready"
  sleep 1.5
  printf 'second\\n' > "$root/importlinter.composition.toml"
  printf 'second\\n' > "$root/importlinter.edges.toml"
  touch "{marks}/second"
}}
writer &
wait
"""


@pytest.mark.parametrize("how", ["SIGTERM to the script", "SIGKILL to its process group", "SIGKILL to the script"])
def test_put_back_after_a_kill_while_plumb_writes(tmp_path: Path, how: str) -> None:
    """Juval (2026-12-23): a fake uvx forks a child that writes both configs, sleeps, then writes them again; kill;
    apply the put back rule; wait past the second write; the repo's files are as before."""
    root, document = target(tmp_path)
    edited = LAYOUT + "\n# the user's own fix, not committed\n"
    (root / "service-layout.toml").write_text(edited, encoding="utf-8")
    (root / "importlinter.composition.toml").write_text("old, with an uncommitted edit\n", encoding="utf-8")
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(ANSWERS), encoding="utf-8")
    written = script(root, "write-entries", "--root", ".", "--document", "design.md", "--answers", str(answers))
    assert written.returncode == 0, written.stderr
    marks, fake = tmp_path / "marks", tmp_path / "bin"
    marks.mkdir()
    fake.mkdir()
    (fake / "uvx").write_text(FAKE_UVX.format(marks=marks), encoding="utf-8")
    (fake / "uvx").chmod(0o755)
    run = subprocess.Popen([sys.executable, str(SCRIPT), "config", "--sha", "a" * 40, "--root", "."], cwd=root,
                           env={**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"},
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        for _ in range(300):
            if (marks / "ready").exists():
                break
            time.sleep(0.1)
        assert (marks / "ready").exists()
        if how == "SIGTERM to the script":
            os.kill(run.pid, signal.SIGTERM)
        elif how == "SIGKILL to the script":
            os.kill(run.pid, signal.SIGKILL)
        else:
            os.killpg(run.pid, signal.SIGKILL)
        out, _ = run.communicate(timeout=30)
        assert run.returncode != 0
        put_back(root, written.stdout, out)
        time.sleep(2.5)  # past the child's second write, if it is still running
        assert (root / "service-layout.toml").read_text(encoding="utf-8") == edited
        assert (root / "importlinter.composition.toml").read_text() == "old, with an uncommitted edit\n"
        assert not (root / "importlinter.edges.toml").exists()
    finally:
        try:
            os.killpg(run.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def test_put_back_after_config_refuses_a_bad_root(tmp_path: Path) -> None:
    root, document = target(tmp_path)
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(ANSWERS), encoding="utf-8")
    written = script(root, "write-entries", "--root", ".", "--document", "design.md", "--answers", str(answers))
    assert written.stdout.splitlines()[0].startswith("backup: service-layout.toml /")
    refused = script(root, "config", "--sha", "a" * 40, "--root", "../x")
    assert refused.returncode == pp.EXIT_FAIL
    put_back(root, written.stdout, refused.stdout)
    assert (root / "service-layout.toml").read_text(encoding="utf-8") == LAYOUT


def test_config_prints_a_backup_of_each_config_before_plumb_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                 capsys: pytest.CaptureFixture) -> None:
    (tmp_path / "importlinter.composition.toml").write_text("old\n", encoding="utf-8")

    def fake(argv: list[str], **_) -> subprocess.CompletedProcess[str]:
        lines = capsys.readouterr().out.splitlines()
        assert lines[1] == "backup: importlinter.edges.toml absent"
        _, name, where = lines[0].split(" ", 2)
        assert name == "importlinter.composition.toml" and Path(where).read_text() == "old\n"
        assert tmp_path not in Path(where).parents
        assert Path(where).parent == Path(pp.tempfile.gettempdir())  # SKILL's Backup: "in the OS temp directory"
        for name in pp.CONFIGS:
            (Path(argv[-1]) / name).write_text("new\n", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(pp, "run_clean", fake)
    assert pp.config(tmp_path, "a" * 40).returncode == 0


def test_config_timeout_is_shorter_than_the_skills_bash_timeout() -> None:
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    found = [int(ms) for ms in re.findall(r"Bash timeout of (\d+) ms", skill)]
    assert len(found) == 4 and all(pp.PLUMB_TIMEOUT_SECONDS * 1000 < ms for ms in found)


def test_run_clean_timeout_survives_a_cleanup_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Review 4 #1: a grandchild still writing under HOME makes the directory delete fail; the timeout must still be
    the exception that goes on, not an OSError (which main reports as bad input)."""
    real = shutil.rmtree

    def not_empty(path, ignore_errors=False, *args, **kwargs):
        if not ignore_errors:
            raise OSError(66, "Directory not empty", str(path))
        real(path, ignore_errors=True)

    monkeypatch.setattr(shutil, "rmtree", not_empty)
    with pytest.raises(subprocess.TimeoutExpired):
        pp.run_clean([sys.executable, "-c", "import time; time.sleep(30)"], timeout=0.5)


HOLDER = """
import signal, subprocess, sys, time
sys.path.insert(0, {scripts!r})
import plumb_publish as pp
from pathlib import Path
signal.signal(signal.SIGTERM, signal.SIG_IGN if {ignore_term} else pp._stop)
time.sleep({delay})
with pp.holding(Path({root!r})):
    child = subprocess.Popen(["sleep", "30"])
    print(child.pid, flush=True)
    time.sleep(60)
"""
LONG_AGO = 0  # a stop started long ago: no wait for the start budget


def holder(root: Path, ignore_term: bool = False, delay: float = 0) -> subprocess.Popen[str]:
    code = HOLDER.format(scripts=str(SCRIPT.parent), root=str(root), ignore_term=ignore_term, delay=delay)
    return subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)


def hold(root: Path, ignore_term: bool = False) -> tuple[subprocess.Popen[str], int]:
    run = holder(root, ignore_term)
    assert run.stdout is not None
    return run, int(run.stdout.readline())


def end(run: subprocess.Popen[str], grandchild: int) -> None:
    run.kill()
    run.wait()
    if grandchild > 0:  # never os.kill(0, …): that is this process group
        with contextlib.suppress(ProcessLookupError):
            os.kill(grandchild, signal.SIGKILL)


def locks(root: Path) -> list[Path]:
    return sorted(root.glob(".plumb-publish.*"))


def test_stop_with_no_run_ends_at_once(tmp_path: Path) -> None:
    pp.stop(tmp_path, started=LONG_AGO)
    assert not locks(tmp_path)


def test_stop_ends_the_run_that_holds_the_lock(tmp_path: Path) -> None:
    run, grandchild = hold(tmp_path)
    try:
        pp.stop(tmp_path, started=LONG_AGO)
        run.wait(timeout=5)
        assert not locks(tmp_path)
    finally:
        end(run, grandchild)


def test_a_sigkilled_run_lets_go_of_the_lock_and_its_child_never_held_it(tmp_path: Path) -> None:
    """The property the design rests on (Juval, 2026-12-30): the OS releases the lock however the run ends, and the
    run's child (plumb) doesn't inherit it."""
    run, grandchild = hold(tmp_path)
    try:
        run.kill()
        run.wait()
        assert len(locks(tmp_path)) == 1
        start = time.monotonic()
        pp.stop(tmp_path, started=LONG_AGO)
        assert time.monotonic() - start < 1 and not locks(tmp_path)
    finally:
        end(run, grandchild)


def test_stop_kills_a_run_that_ignores_sigterm(tmp_path: Path) -> None:
    run, grandchild = hold(tmp_path, ignore_term=True)
    try:
        pp.stop(tmp_path, started=LONG_AGO, term_wait=0.5, kill_wait=5)
        assert run.wait(timeout=5) == -signal.SIGKILL
    finally:
        end(run, grandchild)


def test_stop_fails_when_the_run_wont_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run, grandchild = hold(tmp_path)
    monkeypatch.setattr(pp, "_signal", lambda pid, number: None)
    try:
        with pytest.raises(pp.Failure, match="still holds"):
            pp.stop(tmp_path, started=LONG_AGO, term_wait=0.2, kill_wait=0.2)
    finally:
        end(run, grandchild)


def test_stop_never_touches_another_roots_run(tmp_path: Path) -> None:
    """The review of fb3e42f #1 and d06b607 #1: ownership by construction, not by matching a command line."""
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    run, grandchild = hold(a)
    try:
        pp.stop(b, started=LONG_AGO)
        assert run.poll() is None
    finally:
        end(run, grandchild)


def test_a_second_run_on_the_same_root_is_refused_before_any_backup(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    run, grandchild = hold(tmp_path)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "answers.json").write_text("{}", encoding="utf-8")
    try:
        assert pp.main(["config", "--sha", "a" * 40, "--root", "."]) == pp.EXIT_HELD
        assert pp.main(["write-entries", "--root", ".", "--document", "d.md", "--answers", "answers.json"]) == pp.EXIT_HELD
        out = capsys.readouterr()
        assert out.err.count(f"{pp.HELD} another Publish run (PID {run.pid}) holds") == 2 and pp.BACKUP not in out.out
        assert len(locks(tmp_path)) == 1  # the refused runs left nothing
    finally:
        end(run, grandchild)


def test_stop_waits_longer_than_a_stopped_run_takes_to_end() -> None:
    """d06b607 #2: run_clean's own shutdown (terminate, then kill after its grace) must fit inside stop's SIGTERM wait."""
    assert pp.TERM_WAIT_SECONDS > 2 * pp.CHILD_GRACE_SECONDS


def test_stop_exits_0_from_the_command_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    past = str(int(time.time()) - pp.START_BUDGET_SECONDS - 1)
    assert pp.main(["stop", "--root", ".", "--started", past]) == pp.EXIT_PASS
    with pytest.raises(SystemExit):
        pp.main(["stop", "--root", "."])  # --started is required


CONTENDER = """
import sys, time
sys.path.insert(0, {scripts!r})
import plumb_publish as pp
from pathlib import Path
root, log = Path({root!r}), Path({log!r})
refused = (getattr(pp, "Held", pp.Failure), pp.Failure)
for _ in range(40):
    try:
        with pp.holding(root):
            with log.open("a") as f: f.write("in\\n")
            time.sleep(0.005)
            with log.open("a") as f: f.write("out\\n")
    except refused:
        pass
"""


def test_no_two_runs_ever_hold_the_root_at_once(tmp_path: Path) -> None:
    """The review of f6b40f2 #1 (Juval, 2026-12-30). Probabilistic: it must be red at f6b40f2 before the fix."""
    log = tmp_path / "log"
    code = CONTENDER.format(scripts=str(SCRIPT.parent), root=str(tmp_path), log=str(log))
    runs = [subprocess.Popen([sys.executable, "-c", code]) for _ in range(8)]
    assert [run.wait(timeout=120) for run in runs] == [0] * 8
    lines = log.read_text(encoding="utf-8").split()
    assert lines and lines == ["in", "out"] * (len(lines) // 2)
    assert not locks(tmp_path)


def test_a_run_locks_only_a_file_it_created_and_sweeps_a_stale_one(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """f6b40f2 #1: a run never takes the exclusive lock on a file another process made."""
    (tmp_path / ".plumb-publish.4242.0123456789abcdef.lock").write_text("", encoding="utf-8")
    real, exclusive = fcntl.flock, []

    def spy(descriptor: int, operation: int) -> None:
        if operation & fcntl.LOCK_EX:
            exclusive.append(os.fstat(descriptor).st_ino)
        real(descriptor, operation)

    monkeypatch.setattr(fcntl, "flock", spy)
    with pp.holding(tmp_path):
        own = locks(tmp_path)
        assert [p.name.split(".")[2] for p in own] == [str(os.getpid())]
        assert exclusive == [own[0].stat().st_ino]
    assert not locks(tmp_path)


def test_stop_never_signals_a_pid_from_a_file_no_run_holds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """f6b40f2 #3: a SIGKILLed run's file names a PID that now belongs to an unrelated process."""
    run, grandchild = hold(tmp_path)
    bystander = subprocess.Popen(["sleep", "30"])
    (tmp_path / f".plumb-publish.{bystander.pid}.0123456789abcdef.lock").write_text("", encoding="utf-8")
    sent: list[int] = []
    real = pp._signal

    def record(pid: int, number: int) -> None:
        sent.append(pid)
        real(pid, number)

    monkeypatch.setattr(pp, "_signal", record)
    try:
        pp.stop(tmp_path, started=LONG_AGO)
        assert sent == [run.pid] and bystander.poll() is None
        run.wait(timeout=5)
        assert not locks(tmp_path)
    finally:
        end(run, grandchild)
        bystander.kill()
        bystander.wait()


def test_stop_waits_out_the_start_budget_and_ends_a_run_that_takes_the_lock_late(tmp_path: Path) -> None:
    """f6b40f2 #2: no exit seen before the budget; the run takes the lock after stop began."""
    late = holder(tmp_path, delay=1.0)
    start = time.monotonic()
    try:
        pp.stop(tmp_path, started=time.time(), budget=2.0)
        assert time.monotonic() - start >= 2.0
        late.wait(timeout=5)
        assert not locks(tmp_path)
    finally:
        assert late.stdout is not None
        line = late.stdout.readline().strip()
        end(late, int(line) if line.isdigit() else 0)


def test_stop_ends_inside_its_bash_timeout() -> None:
    """f6b40f2 #2: a run that takes the lock just before the boundary still gets SIGTERM, 30 s, SIGKILL, 5 s."""
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    found = [int(ms) for ms in re.findall(r"Bash timeout of (\d+) ms", skill)]
    worst = pp.START_BUDGET_SECONDS + pp.TERM_WAIT_SECONDS + pp.KILL_WAIT_SECONDS + 1
    assert len(found) == 4 and all(worst * 1000 < ms for ms in found)
    assert '`PP stop --root <root> --started "$(date +%s)"` with a Bash timeout of 600000 ms' in skill


def test_held_is_exit_4_and_its_own_prefix() -> None:
    """f6b40f2 #4: lock contention is told apart from a failure."""
    assert pp.EXIT_HELD == 4 and pp.HELD in pp.PREFIXES and pp.EXIT_HELD not in (pp.EXIT_FAIL, pp.EXIT_BAD_INPUT)


# T2-D61 (2), branch B: the Bash tool doesn't stop a command on its timeout, so a run started late refuses to write


def test_start_budget_is_shorter_than_each_bash_timeout_in_the_skill() -> None:
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    found = [int(ms) for ms in re.findall(r"Bash timeout of (\d+) ms", skill)]
    assert len(found) == 4 and all(pp.START_BUDGET_SECONDS * 1000 < ms for ms in found)


def test_a_run_started_past_the_budget_exits_1_before_any_backup(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / pp.LAYOUT).write_text("", encoding="utf-8")
    (tmp_path / "answers.json").write_text("{}", encoding="utf-8")
    late = str(int(time.time()) - 600)
    assert pp.main(["config", "--sha", "a" * 40, "--root", ".", "--started", late]) == pp.EXIT_FAIL
    assert pp.main(["write-entries", "--root", ".", "--document", "d.md", "--answers", "answers.json",
                    "--started", late]) == pp.EXIT_FAIL
    out = capsys.readouterr()
    assert out.err.count(f"{pp.START_BUDGET_SECONDS} s") == 2 and pp.BACKUP not in out.out
    assert not locks(tmp_path)


def test_the_skill_gives_every_agent_run_a_start_time() -> None:
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    put = skill[skill.index("   **Put back**:"):].split("\n\n", 1)[0]
    assert (f"Each run you start is given `--started \"$(date +%s)\"` and refuses to begin writing more than "
            f"{pp.START_BUDGET_SECONDS} s after it, and `stop` exits 0 only once no run holds the lock and "
            f"{pp.START_BUDGET_SECONDS} s have passed since its own start, so a run that hadn't taken the lock when "
            "`stop` exits 0 never writes.") in put
    assert "it exits 0 as soon as no run holds the lock, at once if none did" not in skill
    started = '--started "$(date +%s)"'
    assert f"`PP stop --root <root> {started}`" in put
    assert f"`PP write-entries --root <root> --document <document> --answers <file> {started}`" in skill
    assert skill.count(f"`PP config --sha <SHA> --root <root> {started}`") == 2
    assert f"config --sha <SHA> --root <root>`, then the `git add`" in skill  # the user's command has none


def plumb_target(tmp_path: Path) -> Path:
    root, _ = target(tmp_path)
    put(root, "docs/design/a.md", "# a\n")
    put(root, "docs/notes.md", "not read by plumb\n")
    (root / "importlinter.composition.toml").write_text("old\n", encoding="utf-8")
    return root


def test_config_runs_plumb_on_a_copy_and_moves_the_configs_in_on_exit_0(tmp_path: Path,
                                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    root = plumb_target(tmp_path)
    copies: list[Path] = []

    def fake(argv: list[str], **_) -> subprocess.CompletedProcess[str]:
        assert argv[1:4] == ["--from", f"git+{pp.PLUMB_REMOTE}@{'a' * 40}", "plumb"] and argv[-2] == "--root"
        copy = Path(argv[-1])
        copies.append(copy)
        assert root.resolve() not in copy.parents and copy != root.resolve()
        assert sorted(str(p.relative_to(copy)) for p in copy.rglob("*") if p.is_file()) == [
            "docs/design/a.md", "importlinter.composition.toml", "service-layout.toml"]
        assert (copy / "service-layout.toml").read_bytes() == (root / "service-layout.toml").read_bytes()
        for name in pp.CONFIGS:
            (copy / name).write_text("new\n", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, f"wrote in {copy}", "")

    monkeypatch.setattr(pp, "run_clean", fake)
    result = pp.config(root, "a" * 40)
    assert result.returncode == 0 and str(copies[0]) not in result.stdout and str(root.resolve()) in result.stdout
    assert [(root / name).read_text() for name in pp.CONFIGS] == ["new\n", "new\n"]
    assert not copies[0].exists()


def test_config_failure_leaves_the_repo_unchanged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = plumb_target(tmp_path)

    def fake(argv: list[str], **_) -> subprocess.CompletedProcess[str]:
        for name in pp.CONFIGS:
            (Path(argv[-1]) / name).write_text("new\n", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 2, "", "bad layout")

    monkeypatch.setattr(pp, "run_clean", fake)
    assert pp.config(root, "a" * 40).returncode == 2
    assert (root / "importlinter.composition.toml").read_text() == "old\n"
    assert not (root / "importlinter.edges.toml").exists()
    with pytest.raises(pp.Failure):
        pp.config(root, "v0.4.0")


def test_config_leaves_the_repo_unchanged_when_uvx_cannot_run_or_times_out(tmp_path: Path,
                                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    root = plumb_target(tmp_path)
    for error, raised in ((FileNotFoundError("uvx"), FileNotFoundError),
                          (subprocess.TimeoutExpired("uvx", 1), pp.Failure)):
        def fail(argv: list[str], error=error, **_) -> subprocess.CompletedProcess[str]:
            (Path(argv[-1]) / "importlinter.edges.toml").write_text("half\n", encoding="utf-8")
            raise error

        monkeypatch.setattr(pp, "run_clean", fail)
        with pytest.raises(raised):
            pp.config(root, "a" * 40)
        assert (root / "importlinter.composition.toml").read_text() == "old\n"
        assert not (root / "importlinter.edges.toml").exists()


def test_config_puts_back_a_config_moved_in_when_the_second_move_fails(tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch,
                                                                       capsys: pytest.CaptureFixture) -> None:
    root = plumb_target(tmp_path)

    def fake(argv: list[str], **_) -> subprocess.CompletedProcess[str]:
        for name in pp.CONFIGS:
            (Path(argv[-1]) / name).write_text("new\n", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, "", "")

    real, calls = os.replace, []

    def replace(src, dst) -> None:
        calls.append(dst)
        if len(calls) == 2:
            raise OSError("disk full")
        real(src, dst)

    monkeypatch.setattr(pp, "run_clean", fake)
    monkeypatch.setattr(pp.os, "replace", replace)
    with pytest.raises(OSError):
        pp.config(root, "a" * 40)
    assert (root / "importlinter.composition.toml").read_text() == "old\n"
    assert not (root / "importlinter.edges.toml").exists()
    assert "put back: importlinter.composition.toml" in capsys.readouterr().err


def test_escaped_pipe_is_part_of_a_cell() -> None:
    assert pp._cells("| Billing | Invoicing | invoice | a | Receipt \\| None | |") == [
        "Billing", "Invoicing", "invoice", "a", "Receipt | None", ""]


def test_put_back_after_plumb_fails_restores_the_layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                        capsys: pytest.CaptureFixture) -> None:
    root, document = target(tmp_path)
    edited = LAYOUT + "# the user's own fix, not committed\n"
    (root / "service-layout.toml").write_text(edited, encoding="utf-8")
    pp.write_entries(root, document, ANSWERS)
    monkeypatch.setattr(pp, "run_clean", lambda argv, **_: subprocess.CompletedProcess(argv, 1, "", "bad"))
    assert pp.config(root, "a" * 40).returncode == 1
    put_back(root, capsys.readouterr().out)
    assert (root / "service-layout.toml").read_text(encoding="utf-8") == edited


# ---------------------------------------------------------------- command line, run as the SKILL runs it


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv not installed")
def test_command_line_under_uv_from_a_path_with_a_quote(tmp_path: Path, remote: dict) -> None:
    root, document = target(tmp_path)
    workflow(root, gh_steps(f"{remote['c1']} # v0.1.0"))
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(ANSWERS), encoding="utf-8")

    def run(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["uv", "run", "--no-config", "--script", str(SCRIPT), *args],
                              cwd=root, capture_output=True, text=True, check=False)

    result = run("pin", "--remote", remote["url"])
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0] == f"plumb v0.1.0 ({remote['c1']})"
    result = run("new-services", "--root", ".", "--document", "design.md")
    assert result.stdout.splitlines() == ["new: Billing (Manager) contracts: Billing, Invoicing", "new: Shell (Client)"]
    result = run("write-entries", "--root", ".", "--document", "design.md", "--answers", str(answers), "--dry-run")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["entry checked: Billing", "entry checked: Shell"]
    result = run("write-entries", "--root", ".", "--document", "design.md", "--answers", str(answers))
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0].startswith("backup: service-layout.toml /")
    assert result.stdout.splitlines()[1:] == ["entry written: Billing", "entry written: Shell"]
    assert run("new-services", "--root", ".", "--document", "design.md").stdout == ""
    assert run("new-services", "--root", "../x", "--document", "design.md").returncode == pp.EXIT_FAIL


# ---------------------------------------------------------------- a missing tool (review 5, nit 2)


def without(monkeypatch: pytest.MonkeyPatch, tool: str) -> None:
    real = shutil.which
    monkeypatch.setattr(pp.shutil, "which", lambda name, *a, **k: None if name == tool else real(name, *a, **k))


def test_config_with_no_uvx_is_a_named_failure_before_any_backup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                 capsys: pytest.CaptureFixture) -> None:
    root = plumb_target(tmp_path)
    without(monkeypatch, "uvx")
    monkeypatch.setattr(pp, "run_clean", lambda *a, **k: pytest.fail("uvx must not be run"))
    monkeypatch.chdir(root)
    assert pp.main(["config", "--sha", "a" * 40, "--root", "."]) == pp.EXIT_FAIL
    out, err = capsys.readouterr()
    assert "backup:" not in out
    assert err == "failure: uvx not found on PATH\n"
    assert (root / "importlinter.composition.toml").read_text() == "old\n"
    assert not (root / "importlinter.edges.toml").exists()


def test_pin_with_no_git_is_a_named_failure(tmp_path: Path, remote: dict, monkeypatch: pytest.MonkeyPatch,
                                            capsys: pytest.CaptureFixture) -> None:
    workflow(tmp_path, gh_steps("v0.2.0"))
    without(monkeypatch, "git")
    monkeypatch.chdir(tmp_path)
    assert pp.main(["pin", "--remote", remote["url"]]) == pp.EXIT_FAIL
    assert capsys.readouterr().err == "failure: git not found on PATH\n"


def test_the_skills_fallback_cut_gives_back_the_old_layout(tmp_path: Path) -> None:
    """Review 5, nit 3 (Juval's option B): the SKILL's fallback deletes from the `[services.<name>]` header of the
    first `entry written:` line to the end of the file. Pins the fact it rests on: write-entries' change is a suffix
    that starts with that header (a non-Client with two Contracts, then a Client; old layout with no final newline)."""
    root, document = target(tmp_path)
    assert not LAYOUT.endswith("\n")
    names, _ = pp.write_entries(root, document, ANSWERS)
    assert names == ["Billing", "Shell"]
    text = (root / "service-layout.toml").read_text(encoding="utf-8")
    assert text.startswith(LAYOUT)
    header = f"[services.{names[0]}]"
    assert text[len(LAYOUT):].lstrip().splitlines()[0] == header
    cut = text[:text.index(header, len(LAYOUT))]
    assert cut[len(LAYOUT):].strip() == ""
    assert pp.tomllib.loads(cut) == pp.tomllib.loads(LAYOUT)
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    assert "delete from the `[services.<name>]` header of the first `entry written:` line to the end of the file" in skill


# ---------------------------------------------------------------- nested checkouts (review 5, nit 7)


def test_a_worktree_below_the_root_is_not_searched(tmp_path: Path, remote: dict,
                                                   capsys: pytest.CaptureFixture) -> None:
    """Juval's fixture 1: a worktree's `.git` is a file; its YAML is another checkout's, not the target's."""
    workflow(tmp_path, gh_steps("v0.1.0"))
    put(tmp_path, ".claude/worktrees/x/.git", "gitdir: /elsewhere/.git/worktrees/x\n")
    put(tmp_path, ".claude/worktrees/x/.github/workflows/ci.yml", gh_steps("v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"
    assert capsys.readouterr().err == ""
    workflow(tmp_path, "jobs: {}\n")
    with pytest.raises(pp.NotApplicable):
        pp.pin(tmp_path, remote["url"], None, None)


def test_a_nested_clone_is_not_searched(tmp_path: Path, remote: dict, capsys: pytest.CaptureFixture) -> None:
    """Juval's fixture 2: a nested clone's `.git` is a directory."""
    workflow(tmp_path, gh_steps("v0.1.0"))
    (tmp_path / "other" / ".git").mkdir(parents=True)
    put(tmp_path, "other/.github/workflows/ci.yml", gh_steps("v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"
    assert capsys.readouterr().err == ""


def test_a_folder_with_no_git_of_its_own_is_still_searched(tmp_path: Path, remote: dict,
                                                           capsys: pytest.CaptureFixture) -> None:
    """Juval's fixture 3: the rule is structural, not a name filter."""
    workflow(tmp_path, gh_steps("v0.1.0"))
    put(tmp_path, "vendor/thing/.github/workflows/ci.yml", gh_steps("v0.2.0"))
    assert pp.pin(tmp_path, remote["url"], None, None)[0] == "v0.1.0"
    assert capsys.readouterr().err.startswith("warning: vendor/thing/.github/workflows/ci.yml (no CI entry point")


def test_a_root_that_is_itself_a_worktree_is_searched(tmp_path: Path, remote: dict,
                                                      capsys: pytest.CaptureFixture) -> None:
    """Juval's fourth assertion: the root's own `.git` file prunes nothing."""
    put(tmp_path, ".git", "gitdir: /elsewhere/.git/worktrees/root\n")
    test_unreached_files_are_warnings_and_never_supply_the_ref(tmp_path, remote, capsys)


# ---------------------------------------------------------------- clean up (review 5, nit 5)


def clean_up(outputs: list[str], draft: Path, answers: Path, put_back_ok: bool | None) -> list[Path]:
    """The SKILL's clean up rule, applied mechanically (Juval, conservative). put_back_ok: None when no put back ran
    (a clean exit 0, or a stop before any `backup:` line), True when it read every backup, False when it didn't.
    Returns the paths kept, to be named to the user."""
    backups = backup_paths(outputs)
    if put_back_ok is False:
        return [path for path in (draft, answers, *backups) if path.exists()]
    draft.unlink(missing_ok=True)
    answers.unlink(missing_ok=True)
    if put_back_ok:
        for path in backups:
            path.unlink(missing_ok=True)
        return []
    return backups


def publish_step_5(tmp_path: Path, plumb_exit: int) -> tuple[Path, Path, Path, list[str]]:
    """write-entries then config with a fake uvx that writes both configs and exits plumb_exit; one config holds a
    hand edit that isn't committed. Returns the root, draft, answers file and both outputs."""
    root, document = target(tmp_path)
    (root / "importlinter.composition.toml").write_text("old, with a hand edit\n", encoding="utf-8")
    draft, answers = tmp_path / "draft.md", tmp_path / "answers.json"
    draft.write_text("# draft\n", encoding="utf-8")
    answers.write_text(json.dumps(ANSWERS), encoding="utf-8")
    written = script(root, "write-entries", "--root", ".", "--document", "design.md", "--answers", str(answers))
    assert written.returncode == 0, written.stderr
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "uvx").write_text("#!/bin/sh\nfor arg; do root=$arg; done\nprintf 'new\\n' > \"$root/importlinter."
                              "composition.toml\"\nprintf 'new\\n' > \"$root/importlinter.edges.toml\"\n"
                              f"exit {plumb_exit}\n", encoding="utf-8")
    (fake / "uvx").chmod(0o755)
    ran = script(root, "config", "--sha", "a" * 40, "--root", ".",
                 env={**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"})
    assert ran.returncode == (0 if plumb_exit == 0 else pp.EXIT_FAIL), ran.stderr
    return root, draft, answers, [written.stdout, ran.stdout]


def backup_paths(outputs: list[str]) -> list[Path]:
    return [Path(line.split(" ", 2)[2]) for output in outputs for line in output.splitlines()
            if line.startswith("backup: ") and not line.endswith(" absent")]


def test_clean_up_after_a_clean_exit_0_keeps_every_backup(tmp_path: Path) -> None:
    """Case 1, the ruling's case: the hand edit is only in its backup, which is kept and named."""
    root, draft, answers, outputs = publish_step_5(tmp_path, 0)
    backups = backup_paths(outputs)
    assert clean_up(outputs, draft, answers, None) == backups and len(backups) == 2
    assert not draft.exists() and not answers.exists()
    assert all(path.exists() for path in backups)
    kept = next(path for path in backups if path.name.startswith("importlinter.composition.toml."))
    assert kept.read_text() == "old, with a hand edit\n"
    assert (root / "importlinter.composition.toml").read_text() == "new\n"  # the open overwrite (review 5, nit 5)
    assert next(p for p in backups if p.name.startswith("service-layout.toml.")).read_text() == LAYOUT


def test_clean_up_after_a_failed_put_back_deletes_nothing(tmp_path: Path) -> None:
    """Case 2: a config backup can't be read; nothing is deleted and every remaining path is named."""
    root, draft, answers, outputs = publish_step_5(tmp_path, 1)
    backups = backup_paths(outputs)
    lost = next(path for path in backups if path.name.startswith("importlinter.composition.toml."))
    lost.unlink()
    with pytest.raises(FileNotFoundError):
        put_back(root, *outputs)
    remaining = [path for path in (draft, answers, *backups) if path != lost]
    assert clean_up(outputs, draft, answers, False) == remaining
    assert all(path.exists() for path in remaining)


def test_clean_up_after_a_put_back_that_read_every_backup_deletes_all(tmp_path: Path) -> None:
    """Case 3."""
    root, draft, answers, outputs = publish_step_5(tmp_path, 1)
    put_back(root, *outputs)
    assert (root / "importlinter.composition.toml").read_text() == "old, with a hand edit\n"
    assert clean_up(outputs, draft, answers, True) == []
    assert not any(path.exists() for path in (draft, answers, *backup_paths(outputs)))


def test_clean_up_when_step_1_stops_publish(tmp_path: Path) -> None:
    """Case 4: write-entries --dry-run exits 1 before any `backup:` line."""
    root, _ = target(tmp_path)
    draft, answers = tmp_path / "draft.md", tmp_path / "answers.json"
    draft.write_text("# draft\n", encoding="utf-8")
    answers.write_text("{}", encoding="utf-8")
    checked = script(root, "write-entries", "--root", ".", "--document", "design.md", "--answers", str(answers),
                     "--dry-run")
    assert checked.returncode != 0 and "backup:" not in checked.stdout
    assert clean_up([checked.stdout], draft, answers, None) == []
    assert not draft.exists() and not answers.exists()


def test_the_skill_states_the_clean_up_rule() -> None:
    skill = (SCRIPT.parent.parent / "skills" / "wayfinder" / "SKILL.md").read_text(encoding="utf-8")
    assert "**Clean up**: when Publish stops or finishes after step 1 wrote the draft" in skill
    assert "keep every backup and name each path to the user" in skill
    assert "saved in the OS temp directory (outside the repo; the OS clears it)" in skill
    clean = skill[skill.index("   **Clean up**:"):].split("\n\n", 1)[0]
    rule = ("When you name a backup's path to the user, tell them that the OS clears it. Tell them to copy it before the "
            "session ends if it holds an edit they want to keep.")
    assert clean.endswith(rule) and clean.count("When you name a backup's path") == 1
    assert "Each backup is in the OS temp directory" not in skill
    # review 6 #1: a commit that fails after a clean exit 0 (a pre-commit hook) still keeps and names every backup
    assert "On a clean exit 0, whether or not step 6's commit succeeds, keep every backup and name each path" in clean
    assert "After the commit on a clean exit 0" not in skill
    # T2-D57 (3), the review of f30744d, Juval (2026-12-30): the commit is its own step; step 5 ends at config's exit 0
    step5 = skill[skill.index("5. If the plumb root has"):skill.index("\n6. If step 5 ran, commit")]
    commit = skill[skill.index("6. If step 5 ran, commit"):skill.index("\n7. Tell the user")]
    assert step5.rstrip().endswith("On `config`'s clean exit 0, step 5 is done: go on to step 6.")
    assert "On a clean exit 0, commit the layout" not in skill
    assert "If the commit fails (a pre-commit hook, for example)" in commit and "only the commit is missing" in commit
    assert "keep every backup and name each path (Clean up)" in commit
    assert "a put back applies only to a `config` exit" not in skill
    put = skill[skill.index("   **Put back**:"):].split("\n\n", 1)[0]
    assert "Do it in step 5, on anything from `write-entries` or `config` but a clean exit 0 or exit 4" in put
    assert "Nothing else calls for a put back: step 6 never puts back." in put
    assert "nothing after one" not in skill and "don't put back" not in commit
    # T2-D57 (4), Rich (2026-12-30): a put back also deletes a temporary file a stopped run left in the plumb root
    assert "delete every file whose backup is `absent` and delete any `.<file>.plumb-publish` in the plumb root" in put
    # f30744d #4: write-entries has a timeout; a put back waits for the run to end
    assert "with step 1's answers file and a Bash timeout of 600000 ms" in step5
    assert "After a timeout or no exit seen, first make sure that run has ended" in put
    assert "If it won't end, don't put back" in put
    assert "If it doesn't exit 0 or 4 (any other non-zero exit, a timeout, no exit seen), report its message" in step5
    assert "If it doesn't exit 0 (a non-zero exit" not in skill
    assert "If it exits non-zero, report its message, do put back" not in skill
    # f30744d #1-#3: the agent runs the second config; a config-rewriting hook loops; the user's way out
    for words in ("not to run Publish again", "run `PP config --sha <SHA> --root <root> --started \"$(date +%s)\"` yourself",
                  "make sure the run has ended as Put back says", "have that hook skip both configs",
                  "never skip a hook on your own", "with every value filled in",
                  "a hook that changes the layout, the document, the map or either config after that `config` makes "
                  "`config-check` fail"):
        assert words in commit
    assert "with the same Bash timeout" not in skill
    assert "Tell them to fix what made the commit fail, then run" not in skill
    # the review of d06b607 #1-#3 (Juval, 2026-12-30): the script's lock, not a process listing, says the run has ended
    assert ('After a timeout or no exit seen, first make sure that run has ended: run '
            '`PP stop --root <root> --started "$(date +%s)"`') in put
    assert ("While `write-entries` or `config` runs, it holds a lock on the plumb root (a "
            "`.plumb-publish.<PID>.<id>.lock` file there), and the OS lets go of it when the run ends, however it ends.") in put
    assert (f"`stop` sends SIGTERM to any run that holds the lock, waits up to {pp.TERM_WAIT_SECONDS} s, then sends "
            f"SIGKILL and waits up to {pp.KILL_WAIT_SECONDS} s") in put
    assert "`stop`'s exit 0 means your run has ended; any other exit, or no exit seen, means it won't end." in put
    assert "A Publish in another worktree or repo holds its own plumb root's lock, so `stop` never touches it." in put
    assert "Never look for the run with `ps`, `pgrep` or `lsof`, and never stop a process yourself" in put
    for retired in ("a process whose command line runs `plumb_publish.py`", "so a command line alone never makes a process yours",
                    "If a match's working directory can't be read", "Your run is two processes",
                    "The shell your Bash tool ran the command in", "Stop your run if it is there, and look again"):
        assert retired not in skill
    assert "look for a running `plumb_publish.py` with that run's subcommand and `--root`" not in skill
    # fb3e42f #3: a run that won't end: the document and the map weren't put back; don't Publish again
    assert "the document and the map were not put back and hold this revision's Publish" in put
    assert "not to run Publish again until that run has ended and every file is put back" in put
    assert "If it won't end, don't put back: name every backup's path (Clean up) and stop." not in skill
    # fb3e42f #2, #4: a failed second config deletes the staging file and goes back into the fix-and-rerun loop
    second = commit[commit.index("When the user says the cause is fixed"):].split("\n\n", 1)[0]
    assert "if it won't end, delete nothing" in second
    assert ("On any other non-zero exit, or once a timed-out run has ended, delete any `.<file>.plumb-publish` in the "
            "plumb root" in second)
    assert "Ask the user to fix what made it fail and to tell you when they have, then run it again as above" in second
    assert "if they won't fix it in this session, give them the commands below" in second
    assert "If the user won't fix the cause in this session, after a failed commit or a failed `config`, give them" in commit
    assert "which hold the configs as they were before it ran, and stop." not in skill
    # the review of f6b40f2 #4 (Juval, 2026-12-30): exit 4 is never a put back, a delete or a stop
    held = skill[skill.index("   Exit 4 from `write-entries` or `config`"):].split("\n\n", 1)[0]
    for words in ("comes with a `held:` line", "this run wrote nothing and printed no `backup:` line",
                  "Don't put back, don't delete any `.<file>.plumb-publish`, and don't run `stop`",
                  "When they do, run the same command again; exit 4 again means it hasn't."):
        assert words in held
    assert "On exit 4, see the `held:` paragraph below." in step5
    assert "exit 4 means another Publish run holds the plumb root and this one wrote nothing" in commit
