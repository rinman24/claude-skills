"""The guard for test_plumb_publish.py (T2-pub-3 review 4 #2; Juval, 2026-12-28).

test_plumb_publish.py skips itself when the script's requirements are missing, so the other wayfinder tests still run.
This test makes that run red: it fails on each requirement missing or at another version than its exact `==` pin
(any other pin form fails too) and gives the full-run command. It reads the
requirements from plumb_publish.py's PEP 723 block, the one place the pins are written. Stdlib only, any Python 3.
"""

import ast
import re
import sys
from importlib import metadata
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "plumb_publish.py"
# The PEP 723 reference regex for a `# /// script` block.
BLOCK = re.compile(r"(?m)^# /// (?P<type>[a-zA-Z0-9-]+)$\s(?P<content>(^#(| .*)$\s)+)^# ///$")


def script_metadata() -> dict:
    """requires-python and dependencies from the script's PEP 723 block (simple `key = value` lines only)."""
    blocks = [m for m in BLOCK.finditer(SCRIPT.read_text(encoding="utf-8")) if m.group("type") == "script"]
    assert len(blocks) == 1, f"{SCRIPT}: expected one PEP 723 script block, found {len(blocks)}"
    values = {}
    for line in blocks[0].group("content").splitlines():
        key, sep, value = line[2:].partition("=")
        if sep:
            values[key.strip()] = ast.literal_eval(value.strip())
    return values


def full_run_command(values: dict) -> str:
    withs = " ".join(f"--with {dependency}" for dependency in ["pytest", *values["dependencies"]])
    return (f"uv run --no-config --no-project --python '{values['requires-python']}' {withs} "
            f"pytest -q plugins/wayfinder/tests")


def missing_requirements(values: dict) -> list[str]:
    missing = []
    found = re.fullmatch(r">=\s*(\d+)\.(\d+)", values["requires-python"])
    assert found, f"{SCRIPT}: requires-python {values['requires-python']!r} is not of the form >=X.Y"
    if sys.version_info[:2] < (int(found.group(1)), int(found.group(2))):
        missing.append(f"Python {values['requires-python']} (this is {sys.version.split()[0]})")
    for dependency in values["dependencies"]:
        pin = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9.+!_-]*)", dependency)
        assert pin, f"{SCRIPT}: dependency {dependency!r} is not of the form name==version"
        try:
            version = metadata.version(pin.group(1))
        except metadata.PackageNotFoundError:
            missing.append(dependency)
            continue
        if version != pin.group(2):
            missing.append(f"{dependency} (found {version})")
    return missing


def test_plumb_publish_requirements_are_present() -> None:
    values = script_metadata()
    missing = missing_requirements(values)
    assert not missing, (f"test_plumb_publish.py did not run against the script's requirements: missing {', '.join(missing)}. "
                         f"Full run: {full_run_command(values)}")


def test_a_wrong_version_is_missing_and_names_the_found_version() -> None:
    """Review 5, nit 6: present at another version is not the pin."""
    found = metadata.version("pytest")
    values = {"requires-python": ">=3.0", "dependencies": [f"pytest=={found}", "pytest==0.0.1"]}
    assert missing_requirements(values) == [f"pytest==0.0.1 (found {found})"]


def test_a_pin_not_of_the_form_name_equals_version_fails() -> None:
    for dependency in ("pytest>=1", "pytest", "pytest==1.*"):
        try:
            missing_requirements({"requires-python": ">=3.0", "dependencies": [dependency]})
        except AssertionError as error:
            assert repr(dependency) in str(error) and "name==version" in str(error)
        else:
            raise AssertionError(f"{dependency!r} passed the guard")
