## plumb v0.5.0

The import-direction check now checks what its rules assume before it runs lint-imports. A target
that passed at `v0.4.0` can now fail (exit 1) or be refused (exit 2). The generated configs do not
change: no `plumb config` run is needed for the tag bump.

### The Action and the CLI

- The Action's `composition-rules` and `edge-rules` run `plumb check`, not raw `lint-imports`.
  Outside the Action, run `plumb check composition-rules` (or `edge-rules`)
  `--python-path <folder>`.
- `python-path` is now one folder, the one that holds the root package. A list (`src:gen`) is
  refused. A root package at the repository root needs `python-path: "."`; with the default `src`
  it is refused.
- lint-imports runs in the `python-path` folder without `PYTHONPATH`.

### Newly refused (exit 2), on both rules

Each of these passed at `v0.4.0` unless the item says otherwise.

| Refusal | Cause | Remedy |
|---|---|---|
| Unread file | A `.py` file under the root package that is not in the import graph, for example in a folder with no `__init__.py` | Add an `__init__.py` to every folder under the root package. If a path segment is not a Python identifier, rename it or move the file out |
| Unplaced module | A package or a plain `.py` file directly under a layer or grouping package that the service layout does not place | Add its service entry; or, if it is shared on purpose, an `[exemptions]` entry with its reason; or move it into a service's package |
| Unlisted module | A module in the import graph with no file in plumb's listing, for example under a symlinked folder | Make the linked folder a real folder |
| Ambiguous module | Two files that give one module name: `foo.py` beside `foo/__init__.py`, or `foo.bar.py` beside `foo/bar.py` | Rename all but one |
| A link out of the repository | A `.py` file, the package folder, or a folder on the way to it (the `python-path` folder too) that links outside the repository | Make it a real file or folder |
| A folder plumb can't list | A folder under the package that plumb can't read | Fix its permissions |
| No contracts summary | lint-imports printed no `Contracts: N kept, M broken.` line, for example a contract option it can't parse, or a module in the `python-path` folder named like a standard-library module or a lint-imports dependency (`typing_extensions.py`). Was exit 1. plumb prints lint-imports' output | Fix what the output names |
| A missing module that is not an unbuilt service | A misnamed composition root, exemption or contract module. Was exit 1 (`... does not exist`) | Fix the name in the service layout |
| A file plumb's Python can't parse (`composition-rules` only) | A syntax error (was exit 1), or syntax newer than the Python plumb runs on (passed). The Action's `uvx` uses the runner's Python, not `.python-version` | Fix the file, or run plumb on the target's Python: `uvx --python <version>` |

A plain module under a layer is refused whatever imports it. At `v0.4.0` it passed `edge-rules`
always, and passed `composition-rules` when nothing imported it or only a layer above did.

`plumb conformance` gives the same refusals for an unread file, an unplaced module, an unlisted
module and an ambiguous module. At `v0.4.0` it reported an unplaced module as a modules surplus
(exit 1) and passed the other three.

### Newly failing (exit 1), `composition-rules` only

| Finding | Cause | Remedy |
|---|---|---|
| Escaping import | An import in the root package whose name is not under the root package and names a file in the repository: `import helpers` with `helpers.py` at the root, or `from src.<pkg> import ...` | Move the file into the package, or import it by its package name. If a folder's name shadows an installed package, rename the folder (do not add `__init__.py`) |
| Dynamic import | `__import__`, `importlib.import_module`, the `importlib.util` and `importlib.machinery` loaders, `runpy.run_module`, `runpy.run_path`, `pkgutil.resolve_name`, `zipimport.zipimporter` | Use an import statement. No exemption allows it |

### Newly passing

- A service that a cleared document declares, but whose package is not built yet: `edge-rules`
  was exit 1 (`not present in the graph`). Now its contracts print as "not checked (not a
  finding)". `plumb conformance` still reports it as a modules shortfall, unless it is stranded.
- A module in the `python-path` folder named like a standard-library module that Python loads
  before lint-imports starts (`enum.py`) was exit 1; now it passes. One that lint-imports loads
  later (`typing_extensions.py`) is still shadowed, and is refused (no contracts summary).

Pin by full commit SHA with the tag as a comment (Azure: `version: <SHA> # v0.5.0`).
