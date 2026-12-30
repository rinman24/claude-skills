# Service decomposition

Löwy's Method as target repos apply it: layers, contracts, type pairs and call edges, and the checks that hold a build to its design document.

## Language

### Services and calls

**Layer**:
A service's kind in Löwy's Method, as the design document's `Layer` column writes it: Manager, Engine, ResourceAccess, Client or Utility.

**Composition rule**:
A rule on which layer may call which; every service gets the composition rules, declared or not.

**Calls**:
The column on Services that holds a declaring row's complete set of direct callees after the map is delivered, or `none`; it is blank on a referenced service's row.
_Avoid_: uses, depends on

**Declaring row**:
A Services row for a service the map creates (`Introduced in`) or changes (named in an increment's `Touches`).

**Declaration**:
A declaring row's `Calls` cell in a cleared design document; for each service, the latest one holds.
_Avoid_: listing

**Referenced service**:
A service in Services only because a declaring row calls it; it has a Layer and no declaration.
_Avoid_: external, legacy

**Call edge**:
A→B, where B is in A's declaration: A's code may import B's contract module and nothing else of B's.
_Avoid_: dependency (unqualified)

**Queued call**:
A call delivered through a queue, written `<name> (queued)` in `Calls`; legal only Manager→Manager.
_Avoid_: async call, event

**Composition root**:
The one package that constructs and wires services, and so may import their implementation modules.
_Avoid_: standing exemption

**Use case**:
Löwy's required behaviour of the system: one trigger from one Client, carried by a call chain through the layers. In a design document each behaviour B<n> is one use case; one that queues a deferred use case through a queued call is still one.

**Expendable Manager**:
A Manager with no sequence to encapsulate, existing only to satisfy the guidelines; in Löwy's Method always a design flaw. design-to-board warns when every operation on a Manager's contracts is `Query→Result`, its most likely sign.

### Contracts

**Contract**:
A named set of operations a service offers other services. For each service, the latest cleared design document with Contracts rows for it holds.
_Avoid_: interface, API

**Contract module**:
The module the service layout names as a service's `contract`; it holds the service's contracts and is the only part of the service a call edge lets another service import. A Client has no contract module and no contracts, since no call edge reaches it.

**Implementation module**:
Any module in a service's package other than its contract module.

**Operation**:
One entry on a contract: a domain verb, an input type and an output type.
_Avoid_: method, endpoint

**Type pair**:
The input→output kinds an operation's layer requires: Manager Command→Result or Query→Result, Engine Facts→Plan, ResourceAccess Spec→Rows, or Spec alone for a write that returns nothing. Utilities have none.
_Avoid_: signature

**Contract change**:
Adding, removing or renaming an operation on an existing service, or changing one of its types.

**Operation count**:
The number of operations on one contract, not on one service.

### Enforcement on every PR

**Service layout**:
The target-owned file that places each layer and each service at its package, names the contract module of each service that has one and binds each of its contracts to a class there, names the composition root, records exemptions, and gives the layer of each rules-only service.
_Avoid_: layer map

**Exemption**:
A module, a package or a plain `.py` file, allowed against the edge rules and against the rules forbidding calls within its layer, recorded in the service layout with its reason.
_Avoid_: baseline, ignore

**Generated config**:
The committed import-linter config that plumb generates from the declarations and the service layout.

**Import rule**:
One entry in the generated config: an edge rule, or one that enforces a composition rule.
_Avoid_: import-linter contract

**Edge rule**:
An import rule enforcing the call edges into one edge-enforced service; each such service has one for its contract module and one for its implementation modules, and a Client only the second.

**Rules-only / edge-enforced**:
A service in the service layout with no declaration is rules-only: it gets the composition rules only. From its first declaration it is edge-enforced.

**Import-direction check**:
The check that runs on every PR and fails on any forbidden import.
_Avoid_: architecture test (unqualified)

**Forbidden import**:
An import that breaks a composition rule or a call edge, or reaches an implementation module from anywhere but its own service and the composition root, unless an exemption allows it; and any escaping import or dynamic import, which no exemption allows.

**Escaping import**:
An import in the target's package whose dotted name, read folder by folder from the `python-path` folder or the repository root (with or without `__init__.py`), names a file in the repository outside that package, whatever Python would load at run time. A name that ends at a folder with no `__init__.py` names no file and is not one.
_Avoid_: closure, laundering

**Dynamic import**:
An import in the target's package made by a call (`importlib.import_module`, `__import__`, an `importlib.util` loader) rather than an import statement.
_Avoid_: static (as a rule)

**Unread file**:
A `.py` file under the target's package that is not a module in the import graph; the import-direction check and the conformance check refuse a tree that has one.
_Avoid_: coverage

**Unplaced module**:
A module, a package or a plain `.py` file, directly under a layer or grouping package, that the service layout places as no service, exemption or grouping package. The import-direction check and the conformance check refuse a tree that has one.
_Avoid_: unplaced package, undeclared package

**Unlisted module**:
A module in the import graph, under the target's package, for which plumb's listing of that package has no file. The import rules read it and plumb's own rules do not. The import-direction check and the conformance check refuse a tree that has one.
_Avoid_: unread module, symlinked module, coverage

**Ambiguous module**:
A module name that two or more files in plumb's listing of the target's package give. The import graph has one module for the name, so the import rules read at most one of those files, and nothing says which. The import-direction check and the conformance check refuse a tree that has one.
_Avoid_: shared module name, duplicate module, shadowed module

**Config check**:
The check that runs on every PR and fails when the committed generated config differs from what plumb generates now.
_Avoid_: drift check, sync

**Stale config**:
The config check's finding: the committed generated config no longer matches the declarations and the service layout.

**Finding**:
What a check reports about the code: a forbidden import, a stale config, or a match, surplus or shortfall.

**Refusal**:
A check's exit 2: it names input it cannot evaluate (a malformed service layout, an unread file, an unplaced module, an unlisted module, an ambiguous module; for the import-direction check, a lint-imports run that prints no contracts summary). Never a finding and never a pass.
_Avoid_: failure to evaluate, malformed input, error

### Conformance once per delivered map

**Conformance check**:
The check that runs once per delivered map and compares the repo with the design document on three surfaces: modules against Services, import edges against declarations, operations in contract modules against declared operations.
_Avoid_: reconciliation, reconciliation diff, reconcile, as-built check

**Match**:
A conformance check finding: declared and built.
_Avoid_: convergence, conforms

**Surplus**:
A conformance check finding: built, not declared.
_Avoid_: divergence

**Shortfall**:
A conformance check finding: declared, not built.
_Avoid_: absence

**Not checked**:
A conformance check record, with its reason, for a service a surface could not compare; never a finding and never a match.
_Avoid_: skipped, excluded, n/a, coverage

### Tool

**plumb**:
The tool that generates the config and runs the three checks; a target pins one plumb commit, named by its tag, and that commit locks every dependency that can change a verdict.
_Avoid_: reconciler

## Translation notes

- A folder with no `__init__.py` is what PEP 420 calls a "portion": "a set of files in a single directory (possibly stored in a zip file) that contribute to a namespace package". This context says folder, because every package this glossary names has an `__init__.py`.
- The service layout's `package` key names a module: in `[exemptions]`, a plain `.py` file such as `sandbox.engines.errors` is allowed.
- Command here is an operation's state-changing input; it is not Evans's Command, which returns no domain information.
- Spec matches Evans's Specification: a selection predicate, or a description of something to build to order.
- Facts→Plan and Spec→Rows are this context's words. design-to-board's Reconcile already yields a Plan, so design-to-board code qualifies them (`TypePair.FACTS_TO_PLAN`) and never uses a bare `Plan`.
