# Design document format

The design document is what Publish writes: one per map, at `docs/design/<map>.md`, outside `.scratch/`. It is the Published Language that `design-to-board` reads to put increments on squadra's board, and that plumb reads for each service's declaration. It is never a copy of `map.md`: fog, ticket bodies and errands stay in the map.

It has two parts. The **contract** (front matter, Services, Contracts, Increments, Rules and planning assumptions) is what `design-to-board` and plumb read. The **record** (Destination, Decisions) is for people; neither reads it.

Its words for services, layers, contracts and calls are the Service decomposition context's (`docs/service-decomposition/GLOSSARY.md`); pulse, pulse milestone and proving path are Wayfinder's.

```markdown
---
format: wayfinder-design/2
map: <map>
status: cleared
revision: 1
changed: []
---

# <Map title>

## Destination

<One or two lines.>

- B1: <behaviour observable end to end>
- B2: <…>

## Decisions

- <one line per current decision> (scratch:wayfinder/<map>/03-<slug>.md)

## Services

| Service | Layer | Encapsulates | Introduced in | Calls |
|---------|-------|--------------|---------------|-------|
| <name> | Manager / Engine / ResourceAccess / Client / Utility | <the volatility it hides; required for a new service> | I2 | <name>, <name> |
| <name> | ResourceAccess | | | none |
| <name> | Utility | | | |

## Contracts

| Service | Contract | Operation | Input | Output | Type pair |
|---------|----------|-----------|-------|--------|-----------|
| <name> | <contract> | <domain verb> | <type> | <type> | Command→Result |
| <name> | <contract> | <domain verb> | <type> | | Spec |

## Increments

| ID | Increment | Kind | Pulse | Touches | Depends on | Order | Decided by | Published |
|----|-----------|------|-------|---------|------------|-------|------------|-----------|
| I1 | <name>: <one-line intent> | vertical (B1) | | <service>, <service> | | 1 | scratch:wayfinder/<map>/03-<slug>.md | r1 |
| I2 | <name>: <one-line intent> | | ResourceAccess | <service> | I1 | 2 | scratch:wayfinder/<map>/04-<slug>.md | r1 |
| I3 | ResourceAccess complete: <one-line intent> | foundation → I4 | ResourceAccess | | I2 | 3 | scratch:wayfinder/<map>/04-<slug>.md | r1 |
| I4 | <name>: <one-line intent> | | Engines | <service> | I3 | 4 | scratch:wayfinder/<map>/05-<slug>.md | r1 |
| I5 | Engines complete: <one-line intent> | foundation → I6 | Engines | | I4 | 5 | scratch:wayfinder/<map>/05-<slug>.md | r1 |
| I6 | <name>: <behaviour end to end> | vertical (B2) | Behaviours | | I5 | 6 | scratch:wayfinder/<map>/03-<slug>.md | r1 |

## Rules and planning assumptions

- Rule: at most 2 changed services (new or modified) per increment.
- Rule: an Engine may call ResourceAccess. The Manager owns the unit of work; an Engine reads and writes through ResourceAccess inside it and never opens or commits one.
- Rule: build by layers, in pulses in this order: Utilities and build infrastructure, Resources, ResourceAccess, Engines, Managers, Clients, then Behaviours. Utilities and Managers may take more than one pulse, numbered (`Managers 2`), when a service calls a same-layer service new in this map. Within a pulse, one service per increment and no `Depends on` between increments. Each layer pulse closes with its pulse milestone, and every increment in the next pulse depends only on that pulse milestone. Behaviours holds one `vertical (B<n>)` row per behaviour the proving path doesn't carry.
- Proving path: <subsystem>, I1.
- Assumption: at most 2 concurrent runners, one reviewer.
```

## Front matter

- `format`: always `wayfinder-design/2`. Version 1 had no `Calls`, Contracts or `Pulse`. Publish writes a revision of a version-1 document as version 2 and adds `v2-from: <revision>` to its front matter. Rows first published before that revision keep a blank `Pulse`, and the pulse checks skip them, both as rows checked and as `Depends on` targets.
- `map`: the map's directory name.
- `status`: `cleared` (the translator may read it) or `revising` (it may not). A design draft, the unpublished copy beside the map (`.scratch/wayfinder/<map>/design-draft.md`), says `draft`, which nothing under `docs/design/` ever does.
- `revision`: starts at 1; each Publish after the first adds 1.
- `changed`: the sections whose content changed in this revision (`[Decisions, Increments]`); empty on revision 1.

## Sections

- **Destination**: copied from the map's Destination, without the out-of-scope lines. Behaviours `B1`, `B2`… keep their map numbers. A behaviour is a use case in Löwy's sense: one trigger from one Client, carried by a call chain through the layers. A destination line that bundles two triggers is written as two behaviours. A behaviour in which one use case queues a deferred one (a queued Manager→Manager call) is still one behaviour. Two rules are checked in review only, because the document declares calls per service, not per use case: Clients do not call multiple Managers in the same use case, and Managers do not queue calls to more than one Manager in the same use case.
- **Decisions**: one line per current decision, each with its ticket's `scratch:` ref. A revised ticket appears only through its replacement. Errands never appear.
- **Services**: the services this map creates, changes or calls. Each row is one of two kinds:
  - A **declaring row** is for a service named in any increment's `Touches`, live or withdrawn: a withdrawn increment may already be delivered, so its change may be in the code, and the document records no delivery state. An increment that creates a service names it in its `Touches`. Its `Calls` cell is the service's **declaration**: `none` if it calls nothing, or the complete set of other services it calls directly in the code as it stands at Publish once the live rows' changes are made, never the change. A call that only a withdrawn row adds is in it only if that row was delivered; if in doubt, leave it out, since the import check catches a missing call and nothing catches an extra one. A queued call is written `<name> (queued)`.
  - A **referenced row** is for a service no increment's `Touches` names, live or withdrawn, listed only because a declaring row calls it. It has a Layer; its `Encapsulates`, `Introduced in` and `Calls` are blank. It is never a declaration.

  `Introduced in` names the increment that creates a new service, and is blank for a service no increment of this map creates; it is the only place a service is called new. If a live increment creates the service, it names that one, otherwise the withdrawn one; withdrawing the increment it names never blanks it. A declaring row whose `Introduced in` names a withdrawn row is **stranded**: no live row touches it (check 9), and its `Encapsulates`, `Introduced in` and Contracts rows (a Client has none) stay as in the previous revision. Its `Calls` follows the declaring-row rule like any other. `Encapsulates` is required for a new service. A blank `Calls` on a declaring row is a failure, never read as `none`. The 2-service rule counts `Touches` only, so referenced rows don't count toward it.
- **Contracts**: the operations of every service the map creates and of every service whose contract it changes (adds, removes or renames an operation, or changes one of its types), except Clients: a Client has no contracts, since no call edge reaches it. Like `Calls`, a service's rows are its complete contract once the map is delivered: a removed operation is simply absent. A stranded service's rows stay as in the previous revision, unless it is a Client. Contracts rows that an earlier revision has for a Client, stranded or not, are dropped in the next revision. The guideline is one or two contracts per service; `design-to-board` warns at three or more, never fails. Each row is one operation: a domain verb, its input type, its output type and its type pair. Input is blank when the operation takes nothing. The service's layer sets the type pair:

  | Layer | Type pair |
  |---|---|
  | Manager | `Command→Result` (a state change) or `Query→Result` (a read) |
  | Engine | `Facts→Plan` |
  | ResourceAccess | `Spec→Rows`; for a write, `Spec→Rows` when the caller needs what was stored, such as a generated identity, and `Spec` (Output blank) otherwise. A bare identity is a legal input |
  | Utility | blank |

  Operations read as business verbs, not CRUD. Operation count is per contract: the guideline is 3–5, and `design-to-board` warns at 12 to 19 operations and again at 20 or more, never fails. It also warns on a CRUD verb in an operation name, and when every operation on a Manager's contracts is `Query→Result`: a Manager with no state change to sequence is probably expendable, a pass-through to its ResourceAccess.

  An operation name is one or more words separated by single spaces. Each word is a lowercase ASCII letter followed by zero or more lowercase letters or digits. There is no leading or trailing space and no other character: no capitals, hyphens, apostrophes or punctuation. Operation names are unique within a service. So an operation name maps one-to-one to an identifier and back, and a consumer can report what it built in the document's own words. A hyphen in a settled term is written as a space in an operation name (`Import-direction check` is `import direction check`).

  An Engine's name is two or more words with no separator. Each word is an uppercase ASCII letter followed by one or more lowercase letters or digits. The last word is `Engine`. So the name reads one-to-one as spaced lowercase words (`ApiGatewayEngine` is `api gateway engine`).
- **Increments**: the map's Increments table, with `Decided by` as `scratch:` refs. Kind is `vertical (B<n>)`, `foundation → I<n>, …`, or blank (an increment with neither attribute), as squadra's glossary defines them. A foundation names rows in this table only; a map enables another map's increment through that increment's `Depends on: <map>:<ID>`. `Pulse` is described in [Pulses](#pulses). `Touches` holds service names only, each with a declaring row in Services. `Depends on` holds increment IDs, or `<map>:<ID>` for an increment in another map. `Order` puts the critical path first.
- **Rules and planning assumptions**: rule lines (the integration rule above) apart from resource lines. A line belongs here only if changing it would make Rich revise the map. Every document carries the three `Rule:` lines above as written: the integration rule, the Engine→ResourceAccess rule (DB-D20) and the build-by-layers rule (DB-D21). A map with a proving path adds its `Proving path:` line.

## Pulses

The build order is six layer pulses and a closing Behaviours pulse, always in this order. Each takes a `Pulse` value:

| Pulse | An increment in it touches |
|---|---|
| `Utilities` (Utilities and build infrastructure), then `Utilities 2`, `Utilities 3`… | one Utility, or no service for build infrastructure |
| `Resources` | no service |
| `ResourceAccess` | one ResourceAccess |
| `Engines` | one Engine |
| `Managers`, then `Managers 2`, `Managers 3`… | one Manager |
| `Clients` | one Client |
| `Behaviours` | no service; carries one behaviour |

A pulse with no increments doesn't exist and has no pulse milestone. Within a pulse no increment depends on another, so the pulse's increments can run at once.

**Numbered pulses.** Utilities and Managers are the only layers with legal same-layer calls: a Utility may call a Utility, and a Manager may queue a call to a Manager. So Utilities and Managers may take more than one pulse, numbered from the second: `Managers`, `Managers 2`, `Managers 3`…, in number order within the layer's place in the order. The first is never numbered `1`, because a published row's `Pulse` cell is frozen. When a service in one of these layers calls a same-layer service new in this map, the caller's increment goes in a later pulse of that layer. Each numbered pulse is a pulse in every sense in this section and in the checks, with its own pulse milestone (`Managers 2 complete: …`), which integrates that pulse, not the whole layer. An increment is in the k-th pulse of its layer (k > 1) only if it touches a service whose declaration calls a same-layer service introduced in the (k − 1)-th; every other increment stays in the first, so pulses stay as wide as possible. A cycle among new same-layer services has no pulse order: the map is a design defect and goes back to wayfinder.

Each layer pulse closes with one **pulse milestone**: integration and regression across that pulse. Its PR merges the integration tests across that pulse and is delivered when they and the existing suite pass. It is an increment with the same `Pulse` value, named `<Pulse> complete: <one-line intent>` (`Engines complete: …`); that exact prefix is what identifies it, since a `Resources` increment also touches no service. It touches no service and depends on every other increment in its pulse. Its Kind is `foundation → …` naming every increment of the next pulse, so check 12 enforces that every increment in the next pulse depends on it; the last layer pulse's milestone names the Behaviours rows, and has a blank Kind only if the map has no Behaviours rows. An increment in a later pulse depends on no other row of this map than that pulse milestone; an increment in the first pulse depends on no row of this map but proving-path rows.

**Behaviours.** A behaviour is observable only once its call chain runs over integrated layers, so no layer row and no layer milestone carries one. The Behaviours pulse comes after the last layer pulse and holds one row per behaviour the proving path doesn't carry. Each row has Kind `vertical (B<n>)`, touches no service, depends only on the last layer pulse's milestone, and delivers the end-to-end test that demonstrates B<n>. The test is committed to the repo. It fires B<n>'s trigger at its Client and checks the observable outcome, running over the real services, with no test double for any service in the map's Services table. The row is delivered when its PR merges with that test passing. Its PR adds tests only. A test is not a service, so the row's `Touches` stays blank. If B<n> can't pass without changing a service, the attempt fails and the map is revised: the defect belongs to a layer row, not to this one. A harness the tests need that the repo lacks is build infrastructure, built in the `Utilities` pulse. The Behaviours pulse has no pulse milestone: the map is done when its rows are. A behaviour the proving path carries keeps its `vertical (B<n>)` on the proving path's last row, which delivers the same test in the same PR as its code, and gets no Behaviours row. The layer milestones after it run that test as regression.

A **proving path** carries one behaviour through a subsystem whose decomposition hasn't been exercised, built ahead of the pulses. Its rows have a blank `Pulse` and are named in one Rules line, `Proving path: <subsystem>, <IDs>`, where `I1–I3` is short for I1, I2, I3. That line is how the pulse checks know to skip them.

**Execution complexity** is what check 5 limits: E − N + 2 over the map's live rows and the `Depends on` edges between them, after adding a virtual start node that feeds every row with no predecessor in the map and a virtual end node fed by every row with no successor in the map. For a pulsed map it comes to Σ(pulse width − 1) + 1: pulse milestones, numbered pulses and single-row pulses add nothing, and only parallel width counts.

## Increment identity

IDs `I1`, `I2`… are never renumbered or reused. A published row changes only its `Published` cell (`r1`, then `r1, withdrawn r2`); any other change to it is a withdrawal plus a new row with a new ID. Withdrawn rows stay in the table. The translator only ever creates and withdraws. Withdrawing a row never undoes delivered work: if its increment is already delivered, the translator leaves it delivered, and changing or undoing that work takes a new row.

A live row never depends on a withdrawn row. When Publish withdraws a row, it also withdraws every live row that depends on it, directly or through other rows (the withdrawal cascade).

A published foundation's `Kind` cell is frozen: withdrawing an increment it names doesn't change it. So adding or replacing a row in a published pulse withdraws that pulse's pulse milestone, if it has one, and the previous one (whose Kind names the pulse), and the cascade withdraws every later pulse, Behaviours included; Publish re-creates them under new IDs.

## Checks before `cleared`

Publish runs every check and sets `status: cleared` only when all pass. A failure is reported by name and the document is left as it was.

From the map:

1. No ticket on the map is `open` or `in progress`, and Fog is empty.
2. Every behaviour has a vertical increment, and every vertical increment names a behaviour.
3. Every `Decided by` ref appears in Decisions.
4. Every increment, operation and Engine is named in settled terms. Choose the context the destination belongs to (the `GLOSSARY-MAP.md` context whose description covers it; if unclear, ask). Then Publish runs wayfinder's script `scripts/settled_terms_check.py` on that context (the command is in SKILL.md, Publish step 1), with each increment name and behaviour and each operation in Contracts as its texts, and each Engine's name in Services as an `--engine` input. The script reads the rows domain-modeling's `Lookup` reads (`settled` and `reopened` rows of that context, case-insensitive), but reads every hyphen as a space in both the settled forms (Term and Rejected) and the texts. A form matches as whole words, its last word singular or plural; a Rejected form inside a longer settled Term in the text (`milestone` in `pulse milestone`) is that Term, not a hit. An Engine's name is read as its words (the Engine-name rule in Sections), and a hit whose span is only its `Engine` suffix doesn't count: the suffix is the layer's word, not the domain's. A name that breaks the rule fails. A `rejected-form` hit on a `settled` row fails. Reword to the Term if the text means the Term's concept; otherwise use a word that doesn't carry it. A form that keeps hitting in its everyday sense is a glossary question for Rich (Reopen, then a narrower Settle), never a waiver. A hit on a `reopened` row is an open question and passes. A term with no row is a plain word and passes; only a `GLOSSARY-SETTLED.md` row can fail this check. If two different Terms on those rows read the same as each other or as a Rejected form, the check fails: the vocabulary is ambiguous. The script names the context on its first line and exits non-zero on any failure. Publish names the context it read. If no listed context covers the destination, the repo has no `GLOSSARY-SETTLED.md`, or no row in it carries the chosen context (the script stops with exit 2 and says so; first check the context's spelling), no row applies: say so and pass.
5. Both limits hold; if either fails, the map is split per subsystem instead of published. (a) The execution complexity of the map's live rows, proving-path rows included and withdrawn rows excluded, is at most 12 ([Pulses](#pulses)). (b) The map's live rows touch at most three Managers (counted from their `Touches`, which list every Manager a live increment creates; withdrawn rows excluded: being a declaring row is about the document's truth, the limits about the work planned).

The translator's validation list (it fails loudly back to wayfinder if any of these fails, so wayfinder checks them first):

6. `format` is known and `status` is `cleared`.
7. IDs are unique, and withdrawn rows are still present.
8. Every `Touches` entry has a declaring row in Services.
9. A service with a non-blank `Introduced in`: it names exactly one increment, and that increment lists the service in its `Touches`. If it is live, every other live increment touching the service has a path of `Depends on` edges to it; if it is withdrawn (the service is stranded), no live increment touches the service.
10. Any two increments touching the same service have a path of `Depends on` edges between them.
11. Each increment's `Touches` count is within the rule (at most 2 changed services).
12. Each foundation increment's named increments depend on it.
13. Order is consistent with the edges.
14. A live row never depends on a withdrawn row.
15. Each Kind is blank, `vertical (B<n>)` naming a behaviour in Destination, or `foundation → I<n>, …` naming rows in the table, live or withdrawn. A failure is reported as malformed Kind, quoting the cell and naming the failed part (form, unknown behaviour or unknown row).

`Calls` (fail closed, so that leaving a cell out never quietly turns a service rules-only):

16. Every service named in a `Calls` cell has a Services row, and none is the row's own service, queued or not.
17. Every Services row has a Layer.
18. A declaring row's `Calls` isn't blank.
19. A referenced row's `Calls` is blank.

Call edges:

20. Every call edge obeys the composition rules: no call up or sideways, except a queued Manager→Manager call; Clients call only Managers and Utilities; no Engine→Engine and no ResourceAccess→ResourceAccess call; an Engine may call ResourceAccess; only a Manager→Manager call may be queued (the glossary's Queued call); any layer may call a Utility. A service's call to itself crosses no boundary, so it isn't a call edge; check 16 fails the entry.
21. When a declaring row A calls a service B that has an `Introduced in`, every live increment touching A has a path of `Depends on` edges to B's `Introduced in`. When B is stranded, check 21 asks for nothing: the dependency is either met by delivered history or impossible to meet, and the document can't tell which (T2-D16). If a live increment touches A, `design-to-board` warns once for the pair (stranded callee): the call holds only if B's withdrawn introducer was delivered. It is a warning, never a failure.

Contracts:

22. Every service with an `Introduced in`, except a Client, has rows in Contracts, and every Contracts row's service has a declaring row and isn't a Client.
23. Each operation's type pair is one its service's Layer allows (the table in [Sections](#sections)), and Output is blank exactly when the type pair is `Spec`.

Pulses (skipping the proving path's rows and rows published under version 1):

24. Every other live row has a `Pulse` from the table in [Pulses](#pulses) (a number only on `Utilities` or `Managers`, and never 1), and every row named in the `Proving path:` line has a blank `Pulse`.
25. Each increment in a pulse, apart from its pulse milestone, touches what the pulse allows (the table in [Pulses](#pulses)).
26. No increment depends on another increment in its own pulse, except the pulse milestone on the pulse's other increments.
27. Each layer pulse has exactly one pulse milestone, named `<Pulse> complete: …`, touching no service and depending on every other increment in its pulse. Its Kind names every increment of the next pulse (the next one in the order in [Pulses](#pulses) that has increments); the last layer pulse's names the Behaviours rows, and is blank only if there are none. The Behaviours pulse has no pulse milestone: each of its rows has Kind `vertical (B<n>)`, and none is named `Behaviours complete: …`. An increment in a later pulse depends on no row of this map but the pulse milestone of the previous pulse, and one in the first pulse on none but proving-path rows. A pulse milestone is the row whose Increment starts with `<Pulse> complete:`.
28. Numbered pulses are justified and ordered: an increment in the k-th pulse of its layer (k > 1) touches a service whose declaration calls a same-layer service introduced in the (k − 1)-th; no number is skipped; and the new same-layer services' calls have no cycle (a service naming itself is check 16's failure, not a cycle).
29. No behaviour has both a Behaviours row and a `vertical (B<n>)` row on the proving path.

From the previous revision (wayfinder only; the translator doesn't run it):

30. From revision 2 on, for every declaring row in the previous revision's Services table: a blank `Introduced in` stays blank; a non-blank one is unchanged or names a row whose `Published` cell is `r<N>` (first published in this revision) and that lists the service in its `Touches`; the service still has a declaring row; and if it is stranded, its `Calls` names no service its previous `Calls` didn't. When the previous revision's `format` is `wayfinder-design/1`, every one of its Services rows counts as a declaring row, and a clause that compares against a cell version 1 didn't have is skipped. That is the stranded-`Calls` clause only: version 1 had `Introduced in` but no `Calls`. Known gap: no check reads a stranded service's `Calls` in the first version-2 revision; only the declaring-row rule's "if in doubt, leave it out" protects it.

Operation names (the translator runs it, like checks 6–29):

31. Every operation in Contracts is named as [Sections](#sections) says: words of a lowercase ASCII letter then zero or more lowercase letters or digits, separated by single spaces; and no two Contracts rows of one service have the same operation.
