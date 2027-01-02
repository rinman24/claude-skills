# Glossary Map

## Contexts

- [Wayfinder](./plugins/wayfinder/GLOSSARY.md): charts the way to one destination and publishes a design document
- design-to-board (`./plugins/design-to-board/`, no glossary yet): transcribes a cleared design document into increments on squadra's board and never designs; its language is the reconcile's translation table (row state × item Lifecycle → action) and the Origin format `<map>:<ID>`; its acceptance run is a sandbox run proving the tool; it is not a map's Behaviours pulse
- [Service decomposition](./docs/service-decomposition/GLOSSARY.md): Löwy's Method as target repos apply it: layers, contracts, type pairs and call edges, and the checks that hold a build to its design document
- plumb (`quiet-development/plumb`, no glossary: it coins no terms): generates the import-linter config from cleared design documents and the service layout, and runs the config check and the conformance check
- goldfish (`./plugins/goldfish/`, no glossary yet): reviews one pull request with single-job reviewers that start fresh, sorts their findings against past decisions, and fixes what passes the admission rule. Its *plan* is whatever a pull request is judged against, and Wayfinder's rejection of "Plan" does not reach it; its *finding* is not Service decomposition's; its group *Already decided* is not the settled record's status `settled`. Its elephant and goldfish come from google/elephant-goldfish-model, applied to code changes instead of design documents

## Relationships

- **Wayfinder → squadra fleet**: Conformist on Increment (Vertical / Foundation); the design document is the Published Language that `design-to-board` reads ([squadra's glossary](https://github.com/rinman24/squadra/blob/main/GLOSSARY.md))
- **Wayfinder → design-to-board**: Published Language; the design document ([DESIGN-FORMAT.md](./plugins/wayfinder/skills/wayfinder/DESIGN-FORMAT.md)) is the only thing design-to-board reads from wayfinder, and the contract is its translator checks 6–15
- **design-to-board → squadra fleet**: Conformist downstream of squadra's board verbs (`queue_increment`, `withdraw_increment`, `increments_by_origin`) and Lifecycle. Translations: `Depends on` → predecessors; row ID → Origin (`<map>:<ID>`); withdrawn row → `withdraw_increment` at QUEUED, refused at ACTIVE, nothing at DONE (withdrawing a row never undoes delivered work, so a delivered increment never becomes Withdrawn; the withdrawing revision's run notes it); live row without its Origin on the board → `queue_increment`; `Published: rN` → nothing
- **Wayfinder → Service decomposition**: Conformist; the design document quotes its terms verbatim (`Layer`, `Calls`, contract operations and type pairs)
- **design-to-board → Service decomposition**: Conformist; it checks the design document against these rules and never extends them
- **plumb → Service decomposition**: Conformist; plumb coins no terms
- **Wayfinder → plumb**: Published Language; plumb reads cleared design documents' Services rows, as design-to-board does
- **plumb → import-linter**: Anticorruption Layer; plumb's config generator is the only place the translation lives, so import-linter's words ("contract", "layers", "forbidden", "protected") stay inside the generated config, and our Layer and Forbidden import never mean import-linter's
- **Wayfinder → goldfish**: Published Language; Plan match reads the design document from the base branch, which makes goldfish the design document's third reader, after design-to-board and plumb
- **goldfish → Service decomposition**: Conformist; Architecture reads `service-layout.toml` and the Services table and never extends them
- **goldfish → domain-modeling**: Conformist on the settled record; Vocabulary reads `GLOSSARY-SETTLED.md`'s Status values and Lookup's answer labels and never extends them, and quotes `SETTLED-FORMAT.md`'s Status rule verbatim, so a change to that rule must update `agents/vocabulary.md`
- **goldfish ↔ Wayfinder**: Shared Kernel on `settled_terms_check.py`; its shared surface is the script's `__all__`, pinned by wayfinder's `tests/test_shared_surface.py`, and a change to it must pass both plugins' tests and bump both plugins' versions
- One person (Rich) spans Wayfinder, design-to-board, Service decomposition, plumb, goldfish and squadra fleet; the boundaries are in the artifacts, not the team.
