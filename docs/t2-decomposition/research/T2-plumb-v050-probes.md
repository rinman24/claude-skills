# T2-plumb-v050: verdict changes from plumb `v0.4.0` to `177926f`

Session T2-plumb-v050, 2026-12-30. Clones of `quiet-development/plumb` at `v0.4.0` and at
`177926f` (main, plumb #8 merged), `uv sync` in each. Each probe: a fresh `mktemp -d` copy of
`tests/fixtures/target` (the same at both versions) per version, the setup run in its root,
`plumb config --root <t>` by that version after a layout or document edit, then the three Action
checks as each version's Action runs them:

- `v0.4.0`: `plumb config --check`; `PYTHONPATH=src lint-imports --config <file> --no-cache`, cwd
  the target root.
- `177926f`: `plumb config --check`; `plumb check composition-rules|edge-rules --python-path src`,
  cwd the target root, `PYTHONPATH` unset.

Conformance probes: `plumb conformance docs/design/skeleton.md`, cwd the target root. Output was
written outside the clones. The config check is exit 0 on both versions in every probe except
p06c (a hand edit to a generated config: exit 1 on both).

## Step 1: Juval's unknown

A plain module `src/sandbox/engines/rates.py` (no layout entry) under the Engine layer.

| Imported from | `v0.4.0` composition | `v0.4.0` edge | `177926f` composition | `177926f` edge |
|---|---|---|---|---|
| a layer above (the Manager), only | 0 | 0 | 2 | 2 |
| nowhere | 0 | 0 | 2 | 2 |
| a layer below (OrderAccess) | 1 (`No calls up ... BROKEN`) | 0 | 2 | 2 |
| a sibling (PricingEngine) | 1 (`No Engine -> Engine BROKEN`) | 0 | 2 | 2 |

`v0.4.0`, imported from the Manager: `Contracts: 6 kept, 0 broken.` and `Contracts: 9 kept, 0
broken.` (no contract protects `sandbox.engines.rates`). `177926f`, every row, both rules:

```
plumb imports: refusal (exit 2): the import-direction check can't evaluate this tree
plumb imports: unplaced module sandbox.engines.rates: service-layout.toml places it as no service, exemption or grouping package. If it is a service, add its entry; if it is shared on purpose, add an [exemptions] entry with its reason; otherwise move it into a service's package
```

Remedy probed: `[exemptions.rates]` with `package = "sandbox.engines.rates"` and a reason, then
`plumb config`: all three checks exit 0 at `177926f`.

So the answer: newly refused, on both rules, whatever imports it. It was green at `v0.4.0` on
edge-rules always, and on composition-rules when nothing imported it or only a layer above did.
plumb's README ("at `v0.4.0` it was silent when nothing imported it") is true but incomplete.

## Step 2: each verdict change

Exits are composition-rules / edge-rules. Paths under the job's temp folder are shown as `<tmp>`.

| # | Probe | `v0.4.0` | `177926f` | Line at `177926f` (first) |
|---|---|---|---|---|
| p02 | unread file: `pricing/tables/t.py`, no `__init__.py` | 0 / 0 | 2 / 2 | `unread file src/sandbox/engines/pricing/tables/t.py: not a module in the import graph, so no rule reads it. Put an __init__.py in every folder under the root package` |
| p03 | unplaced package `engines/rates/` | 0 / 0 | 2 / 2 | `unplaced module sandbox.engines.rates: ...` (as Step 1) |
| p04 | unlisted module: `pricing/impl` linked to a folder outside the repo | 0 / 0 | 2 / 2 | `unlisted module sandbox.engines.pricing.impl: in the import graph, but plumb lists no file for it, so plumb's rules don't read it. A linked folder under the root package is the usual cause: make it a real folder` |
| p05 | ambiguous: `foo.py` beside `foo/__init__.py` | 0 / 0 | 2 / 2 | `ambiguous module sandbox.engines.pricing.foo: src/sandbox/engines/pricing/foo.py and src/sandbox/engines/pricing/foo/__init__.py give this name, and a module name names one file, so no rule reads the others' imports: rename all but one` |
| p05b | ambiguous: `foo.bar.py` beside `foo/bar.py` | 0 / 0 | 2 / 2 | same form, naming `foo.bar.py` and `foo/bar.py` |
| p06 | `src/typing_extensions.py` | 1 / 1 (`cannot import name 'TypedDict' from 'typing_extensions'`) | 2 / 2 | `plumb: lint-imports gave no contracts summary, so no verdict. It printed:` then lint-imports' line |
| p06b | `src/enum.py` | 1 / 1 | 0 / 0 | (lint-imports runs in `src` without `PYTHONPATH`) |
| p06c | contract `type = "nosuch"` added to the composition config by hand | 1 / 0 | 2 / 0 | `plumb: lint-imports gave no contracts summary, so no verdict. It printed:` / `  nosuch` |
| p07 | folder under the package plumb can't list (`chmod 000`) | 0 / 0 | 2 / 2 | `plumb: <tmp>/src/sandbox/engines/pricing/locked: can't read it: Permission denied` (absolute path, not as listed: a label nit, verdict correct) |
| p08 | `pricing/linked.py` linked outside the repo | 0 / 0 | 2 / 2 | `plumb: src/sandbox/engines/pricing/linked.py: links outside the repository, and plumb reads only the repository tree: make it a real file` |
| p08b | `src/sandbox` linked outside the repo | 0 / 0 | 2 / 2 | `plumb: src/sandbox: links outside the repository, and plumb reads only the repository tree: make it a real folder` |
| p09 | escaping: `from src.sandbox.engines.pricing import engine` in the Client | 0 / 0 | 1 / 0 | ``escaping import: `src/sandbox/clients/console/app.py:12` `src.sandbox.engines.pricing.engine` names `src/sandbox/engines/pricing/engine.py`, inside `src/sandbox/` by a name lint-imports doesn't read (a forbidden import; no exemption allows it). Import it as `sandbox.engines.pricing.engine`.`` |
| p09b | escaping: `import helpers`, `helpers.py` at the repo root | 0 / 0 | 1 / 0 | ``escaping import: `src/sandbox/managers/ordering/manager.py:20` `helpers` names `helpers.py`, outside `src/sandbox/` (a forbidden import; no exemption allows it).`` |
| p10 | dynamic: `importlib.import_module(...)` in the Manager | 0 / 0 | 1 / 0 | `dynamic import (importlib.import_module) at src/sandbox/managers/ordering/manager.py:21: use an import statement (a forbidden import; no exemption allows it)` |
| p10 | dynamic: `runpy.run_module`, `pkgutil.resolve_name`, `SourceFileLoader`, `zipimport.zipimporter`, `__import__`, each alone | 0 / 0 | 1 / 0 | same form, naming the call |
| p11 | a cleared document declares TaxEngine (layout entry too), no package | 0 / 1 (`"sandbox.engines.tax" not present in the graph.`) | 0 / 0 | `plumb check: not checked (not a finding): TaxEngine-implementation: sandbox.engines.tax is not in the import graph; its contract applies once the package is built` (and `TaxEngine-contract`) |
| p12 | composition root misnamed in the layout (`sandbox.compositon`) | 1 / 1 (`Missing layer in container 'sandbox': module sandbox.compositon does not exist.`) | 2 / 2 | `plumb: importlinter.composition.toml: sandbox.compositon not in the import graph and in no layout service package that is not built yet; check the service layout's names` |
| p13 | a file with a syntax error under the package | 1 / 1 (`Syntax error in ...`) | 2 / 2 | `plumb: src/sandbox/engines/pricing/broken.py: can't parse it with Python 3.12, the Python plumb runs on: invalid syntax (broken.py, line 1). If the file is valid on the target's Python, that Python is newer: run plumb on it (...)` |
| pp1 | root package at the repo root, `python-path` default `src` | 0 / 0 | 2 (composition) | `plumb: sandbox: no package folder at src/sandbox; set the python-path input to the folder that holds it (`.` for the repo root)`; with `--python-path .`: 0 |
| pp2 | `python-path: src:gen` | 0 (composition) | 2 (composition) | `plumb: python-path 'src:gen': one folder, the one that holds the root package; plumb runs lint-imports in it` |

Not probed, from the ledger: the disagreeing-exit-code refusal (T2-D60 (P2): the path exists in
import-linter 2.15 but could not be triggered); a dotted root package (`a5137ef`, `c2a251d`,
`996ed14`); a file valid only on a Python newer than plumb's (T2-D48 (4): refused on
composition-rules, read by edge-rules and conformance).

Conformance (`plumb conformance docs/design/skeleton.md`):

| Probe | `v0.4.0` | `177926f` |
|---|---|---|
| clean | 0 | 0 |
| plain module `engines/rates.py` | 1 (modules surplus: `not a layout service, exemption or grouping package`) | 2 (`plumb: refusal: the conformance check can't evaluate this tree`, then the unplaced-module line) |
| unplaced package `engines/rates/` | 1 (surplus) | 2 |
| unread file | 0 | 2 |
| ambiguous module | 0 | 2 |

## Decision IDs

plumb #8's commit bodies and plumb's README say T2-D55, T2-D56 and T2-D57 for T2-D58, T2-D59 and
T2-D60 (T2-D60). The README's Ambiguous module line cites "T2-D56", which is T2-D59.

## Draft release note

The text Rich publishes as the GitHub release is `T2-plumb-v050-release-note.md` beside this
file. Where it goes: T2-D61 (release text, plus plumb #9 with the two README fixes; tag on #9's
merge).
