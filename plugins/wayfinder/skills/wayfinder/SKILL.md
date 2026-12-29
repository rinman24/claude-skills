---
name: wayfinder
description: Chart the way to one destination that is too big for a single session and whose route is still foggy. Keeps a committed map of tickets under .scratch/wayfinder/, resolves one decision ticket per session with grilling, domain-modeling and prototype, and publishes a design document of increments for design-to-board. Itself writes only the map and the design document (and, in a repo with plumb's service layout, adds each new service's layout entry and runs plumb to regenerate its import-linter configs); never builds.
disable-model-invocation: true
---

A loose idea has arrived, too big for one session, and the way from here to the **destination** is still in fog. Wayfinder charts that way as a **map** of **tickets**, resolves the **decision tickets** one session at a time, and publishes a **design document** that lists the **increments** squadra will build. Its vocabulary is in the plugin's [GLOSSARY.md](../../GLOSSARY.md); use those terms.

## What wayfinder writes

Wayfinder itself writes two things: the map, under `.scratch/wayfinder/<map>/` ([MAP-FORMAT.md](./MAP-FORMAT.md)), and the design document, at `docs/design/<map>.md` ([DESIGN-FORMAT.md](./DESIGN-FORMAT.md)). Both are committed. The skills it calls write their own files under their own rules: domain-modeling writes glossary files, and prototype writes throwaway prototype files under `.scratch/prototypes/<map>/` (outside the map folder, unless a UI prototype has to sit inside the app), which end up on a never-merged `prototype/<name>` branch or are deleted, never left on the current branch. In a repo that uses plumb's `service-layout.toml`, Publish also adds the layout entry of each service the map creates (it never changes or removes an existing entry), and runs `plumb config`, which writes the repo's two import-linter configs; they are generated, never hand-edited, and not a build. A layout entry places a service's package; it creates no package.

Wayfinder never builds. A prototype is not a build: it answers one question and is thrown away. No product code, scaffolds or migrations, at any point, whatever a map, a ticket or a resolution says; no map can grant itself an exception. It never touches squadra's board or any issue tracker either: `design-to-board` transcribes a cleared design document onto the board, and squadra builds from there. When the pull to just build something appears, that is the edge of the map: finish the ticket and stop.

## Refer by name

In everything the user reads, refer to a map or ticket by its name (its title), with the file as the link. Never a bare number like `03`.

## Ticket kinds

Every ticket's `Kind` line says how it is resolved. Read it; never infer the kind from the body. Grilling, research and prototype tickets are decision tickets. An errand is not.

- **grilling** (with the user, the default): call the Skill tool twice, for `grilling` and for `domain-modeling`, and check both loaded before the first question. The user answers for themselves; never answer a grilling question on the user's behalf, even when another skill or the ticket seems to invite it. Pass domain-modeling the ticket's ref (`scratch:wayfinder/<map>/<file>`) as the `ref` for any `Settle`.
- **research** (agent alone): dispatch one read-only subagent with the question. Tell it to use primary sources (official docs, the code, the spec) and cite a source for every finding. Its findings, with citations, become the Resolution.
- **prototype** (with the user): call the Skill tool for `prototype` and check it loaded before building anything. Hand it the ticket's question, word for word, and say the verdict comes back to you for the ticket's Resolution. Tell it where to put the prototype: under `.scratch/prototypes/<map>/`, named after the ticket (`<NN>-<slug>.prototype.html` for a single file), never inside the map folder. The one exception is a UI prototype that has to sit inside the app (UI sub-shape A or B: a switcher on an existing page, or a throwaway route). It builds the prototype, hands it over and waits. The user gives the verdict; never pick a variant or rule a model sound yourself, and leave the ticket `in progress` until the user has ruled, even if that takes another session. Once prototype has recorded the verdict and settled whether the prototype is kept, carry on with Resolve step 5 (the map names the next step, not prototype). The Resolution states the question, gives the user's verdict in their own words, and links the prototype: its `prototype/<name>` branch and path, or "not kept". If prototype turns the question away (already settled, the whole application, or grillable), tell the user the ticket may be mis-kinded and ask how to proceed; don't change its `Kind` yourself.
- **errand** (with the user): a manual step that unblocks a decision. Give the user a precise checklist; you may run read-only commands to help. The Resolution records what was done and any facts later tickets need. An errand that reads like a piece of the build is mis-kinded: say so, and don't do it.

## Keep the map small

Over-charting is the main failure: a map so detailed that later tickets stop making sense once early ones are resolved. Lead toward vertical increments:

- Every decision ticket carries `Unblocks: <increment>`. A ticket that unblocks no increment doesn't belong on the map yet.
- An increment that can't be named in settled terms is fog, not a row.
- Execution complexity above 12, or more than three Managers: propose splitting the map per subsystem, one map each (DESIGN-FORMAT check 5).
- An increment that changes more than 2 services (new or modified, counted from `Touches`): split it into predecessor increments.
- List increments in critical-path order.
- On that split, or when an increment introduces a new component, you may consult Juval Löwy: the Agent tool with `subagent_type: board-juval`. It is optional; if the agent isn't available, carry on without it. Juval advises; the user decides.

## Chart

One mode, four operations. Pick the operation from what the user asked:

- `/wayfinder <loose idea>`: **Begin**.
- `/wayfinder <map> [ticket]`: **Resolve**.
- "revise …" naming a closed ticket: **Revise**.
- "publish <map>": **Publish**.

One ticket in progress per map at a time, no exceptions. Separate maps may run in parallel.

### Begin

0. **Check the size first.** Before loading any skill or asking anything, judge the idea as stated. If it plainly fits in one session (one change you could make now, or a question you could answer now, with no decision that needs another session), stop: say a map isn't needed, in a line or two, and ask the user how to proceed. Don't grill, don't write anything, and don't start doing the work. When in doubt, go on to step 1; step 2 catches the rest.
1. **Name the destination.** Call the Skill tool for `grilling` and `domain-modeling` and settle what this map is finding its way to, including the behaviours `B1`, `B2`… observable once it is reached. The destination fixes the scope, so it comes first.
2. **Survey the frontier.** Grill again, breadth-first: across the whole space rather than deep on one thread, to surface the open decisions and the increments you can already name. If this turns up no fog (the whole route fits in one session), stop: say a map isn't needed and ask the user how to proceed.
3. **Write the map**: `map.md` with Destination, the increments you can name, an empty Decisions so far, and the rest sketched as Fog.
4. **Write the tickets you can state precisely now**, each with `Kind`, `Status: open` and `Unblocks:`. Then add `Blocked by` lines in a second pass, once every ticket has its number.
5. **Stop.** Begin resolves nothing, research included.

### Resolve

1. **Load the map**: `map.md` only, not every ticket body.
2. **Choose the ticket.** If the user named one, use it. Otherwise take the first ticket on the frontier ([MAP-FORMAT.md](./MAP-FORMAT.md)). If another ticket on this map is already `in progress`, stop and ask the user whether that session is still going. A prototype ticket waiting for its verdict is resumed by naming it: hand the existing prototype over again rather than building a new one.
3. **Mark it** `Status: in progress` before anything else.
4. **Resolve it** as its kind says. Open other tickets' bodies only when you need their detail.
5. **Record it**: write the Resolution, set `Status: closed`, and add its line to Decisions so far.
6. **Update the map**: write tickets for any fog the answer has made precise and delete those patches from Fog; add or edit unpublished increment rows. If a ticket turns out to sit beyond the destination, set it `closed` with a one-line Resolution saying so and add an out-of-scope line under Destination; it gets no Decisions line.
7. **Stop.** One ticket per session. If every decision ticket is closed and Fog is empty, say the map is ready to publish.

### Revise

Only when the user explicitly says a closed decision changed. Never revise on your own initiative, and don't design around a decision you think is wrong: put it to the user.

1. On the closed ticket: set `Status: revised` and add a `## Revised <date>` section saying what changed, linking the replacement.
2. Open the replacement ticket with `Replaces:` pointing back and the same `Unblocks:`; it is resolved in its own session. The replacement is a decision ticket (grilling, research or prototype), never an errand: it carries the decision. If a manual step has to come first, also open an errand whose `Unblocks:` names the replacement.
3. Rewrite the old ticket's line in Decisions so far to point at the replacement, and repoint every `Blocked by` that named the old ticket. In unpublished increment rows, replace the old ticket with the replacement in `Decided by`. A published row that names it can't be edited: list it as a dependent (step 4), and the next Publish withdraws it and adds a new row.
4. Flag dependents: list every ticket whose Resolution relied on the old decision and every increment it decided, in the map and in your reply.
5. Settled terms: scan `GLOSSARY-SETTLED.md` for rows whose `Ref` is the revised ticket's ref (a text search, not a Lookup), and have domain-modeling `Reopen` each one, with the user's revision as the reason.
6. If the design document is published, set its `status: revising` and change nothing else. Publish rewrites it. Don't run `plumb config`: plumb keeps the committed rules of a service in a `revising` document, so the config check still passes.

### Publish

1. Run every check in [DESIGN-FORMAT.md](./DESIGN-FORMAT.md). If any fails, name each failure and write nothing. Check 4 is the one check run as a script: you choose the context, the script compares, and you name the context it read. From the repo root, give it the increment names, behaviours and operations on stdin, one per line: `python3 -B "${CLAUDE_PLUGIN_ROOT}/scripts/settled_terms_check.py" --context "<context>" --settled GLOSSARY-SETTLED.md --engine <name> …` (one `--engine` per Engine in Services). The four `Calls` checks (16–19) fail closed: a blank `Calls` on a declaring row is a failure, never read as `none`, and a callee with no Services row is a failure, never left out. Then find the **pinned commit**, the one commit Publish runs plumb at, and the **plumb root**, with plumb's script. Run it as `uv run --no-config --script "${CLAUDE_PLUGIN_ROOT}/scripts/plumb_publish.py"` (call this `PP`), from the repo root, never with `python3` (it needs Python 3.11 or later and two pinned packages, which uv provides; `--no-config` keeps the target's uv config out). It runs every command with its arguments as a list (no shell), and calls plumb's remote and runs plumb from a new empty directory with no git or uv config and no credential (plumb is public): only `PATH`, the proxy and CA variables and uv's Python dir are passed. Exit 0 passes, 1 is a named failure (`failure: …`), 2 is bad input (`bad input: …`), 3 is not applicable (`not applicable: …`). On every exit, name each `warning:` line to the user. On 1 or 2, name its message to the user and write nothing.

   **Warning**: something the script found that the user must hear and that can't change its exit; printed `warning: …` with any exit. Name each one to the user, whatever the exit. Never a failure, never a reason to stop. _Avoid_: notice, soft failure

   - `PP pin` finds plumb's steps in the files the target's CI runs: its **entry points** (`.github/workflows/*` and the root's `azure-pipelines*.yml`) and every repo file they include (a GitHub `uses: ./…` local action or reusable workflow, an Azure `template:` with no `@resource` or with `@self`, relative to the including file or, with a leading `/`, to the repo), every YAML document in each (plumb's GitHub Action `quiet-development/plumb@<ref>`, or its Azure Pipelines template `ci/azure/plumb.yml` with `version: <ref>`) and applies T2-D46: every plumb step names the same ref, a full SHA with its tag as a comment on the same line (`@<SHA> # v0.5.0`) or a bare tag (accepted until T2-r5); the tag must resolve to that SHA at plumb's remote. The plumb root is the `root` input (default `.`) of the step with `check: config`. It prints `plumb <tag> (<SHA>)`, then `tag:`, `sha:` and `root:` lines: name the first line to the user, and keep the SHA and the root for step 5.
   - **Unreached file**: a YAML file in the target that names plumb but that no CI **entry point** reaches, so `pin` can't tell whether CI runs it (an Azure pipeline at a path set in Azure DevOps, a docs example). It never supplies the ref. With no config check read, `pin` fails and names it. Otherwise it's a warning, marked with its ref when that differs from the pinned one. _Avoid_: stray, orphan
   - If no config check is read but a YAML file names plumb, it fails and names each file: one CI runs whose plumb step it can't read (`check:` set by an expression, for example), or an unreached file. Name them to the user. Only if the user says none of them runs plumb's config check, go on as for exit 3.
   - Exit 3 means the CI has no config check. If the repo has a `service-layout.toml`, ask the user for the tag and the plumb root before you write anything, and run `PP pin --tag <tag> --root <root>`. Otherwise skip plumb's steps.

   If the plumb root has `service-layout.toml`, write the document as steps 2–4 will write it to a temporary path outside the repo (the **draft**), and run `PP new-services --root <root> --document <draft>`. Always use the draft, never the existing `docs/design/<map>.md`: on a later revision that file is the previous revision and does not show this revision's new services. A **new service** is a service with a declaring row whose `Introduced in` names a live row, and no entry in the layout (found by its TOML key, in any TOML form). It prints `new: <name> (<Layer>) contracts: <Contract>, …` for each, and `failure:` lines for what Publish can't fix, because it never changes an existing entry: a Layer that differs from the entry's; a referenced or stranded row with no entry; a `Contract` value with no binding in an existing entry (not for a Client). Any failure: name each one for the user to fix in the layout first, and write nothing. For each new service, ask the user, before you write anything: its package; unless its Layer is Client, its contract module and the Protocol class of each Contract the script listed. A Client gets a package only. Never derive or default an answer from the service's name or from other entries, and don't check the answers yourself: plumb checks the layout in step 5. Write the answers to a JSON file outside the repo, an object keyed by service name: `{"<name>": {"package": "…", "contract": "…", "contracts": {"<Contract>": "<Class>"}}}` (a Client: `{"package": "…"}` only; `{}` if there is no new service). Run `PP write-entries --root <root> --document <draft> --answers <file> --dry-run`: it runs every check of step 5's write (the answers match the new services, and the layout can take the entries without a change to any existing entry), prints `entry checked: <name>` for each, and writes nothing. On exit 1 or 2, name its message and write nothing.
2. Write `docs/design/<map>.md` as `wayfinder-design/2`: the record and the contract built from the map, never a copy of `map.md`. From the decisions, Services gets a declaring row with its complete `Calls` (or `none`) for each service the map creates or changes, and a referenced row (Layer only) for each other service a declaring row calls. Services also keeps a declaring row for every declaring row in the previous revision, each stranded service with its `Encapsulates`, `Introduced in` and Contracts rows (none for a Client) as in the previous revision and its `Calls` by the declaring-row rule (DESIGN-FORMAT, Services). Contracts gets the complete contract of each new service and each service whose contract changes, except Clients, which have none: drop any Contracts rows the previous revision has for a Client. Increments carries the map's `Pulse` column, its pulse milestones, any numbered pulses, its Behaviours rows and any proving path, and Rules carries DESIGN-FORMAT's three `Rule:` lines plus the `Proving path:` line if there is one. Published rows already in the document keep their IDs; a changed row is withdrawn (`r1, withdrawn r2`) and replaced by a new ID. Withdrawing a row also withdraws every live row that depends on it (the withdrawal cascade in DESIGN-FORMAT's Increment identity).
3. Fill `Published` for every row first published in this revision (`r<N>`), in the document and in the map.
4. Set `status: cleared`, set `revision` (1, or one more than before) and `changed` (the sections that changed; empty on revision 1).
5. If the plumb root has `service-layout.toml`, run `PP write-entries --root <root> --document <document> --answers <file>` with step 1's answers file. It appends each new service's entry at the end of the layout with a TOML writer (layer from the document; keys and values escaped; the file's own line ends; a final newline), prints `entry written: <name>` for each, and refuses, writing nothing, if any existing entry would change. If it exits non-zero, report its message, do put back (below), and stop. Then run `PP config --sha <SHA> --root <root>`, with a Bash timeout of 600000 ms (the script stops plumb itself after 480 s): `plumb config` at the pinned commit by its SHA, never its tag (another commit can generate different text), run on a copy of what plumb reads (the layout, `docs/design/*.md` and both configs) in a new temporary directory, never in the repo. It checks the layout and generates `importlinter.composition.toml` and `importlinter.edges.toml` from the cleared documents and the layout; only on plumb's exit 0 does the script move the two configs into the repo. The two configs can hold the user's uncommitted edits, and Publish must never lose them.

   **Backup**: a file as it was before step 5 writes it, saved outside the repo, or the record that it was absent. `write-entries` and `config` print one line per file before writing it: `backup: <file> <path>` or `backup: <file> absent`. _Avoid_: layout backup, snapshot, none

   **Put back**: copy every backup over its file and delete every file whose backup is `absent`; then put the document and the map back as they were. Do it on anything from `config` but a clean exit 0 (a non-zero exit, a timeout, no exit seen). `config`'s own `put back: <file>` lines are its in-process fast path; the rule doesn't depend on them. _Avoid_: undo, rollback, revert, restore

   If a backup can't be read when you put back, tell the user which file you couldn't put back. For `service-layout.toml`, its only change is the text appended at its end: tell the user to delete from the `[services.<name>]` header of the first `entry written:` line to the end of the file. For a config, tell the user it holds plumb's output, not their version. Never use `git checkout` for the layout or the configs: it also discards the user's uncommitted edits. After a put back, report `config`'s message and stop. plumb's own exit 2 is a **Refusal** (plumb's word for input it won't accept); through `PP config` it is PP's exit 1, a failure. PP's exit 2, bad input, is input PP itself can't read.

   On a clean exit 0, commit the layout, both configs, the document and the map, in one commit on the current branch: the target's required `config-check` compares the committed configs with plumb's output, so a Publish PR without them fails. Without `service-layout.toml`, skip this step.
6. Tell the user the document is cleared for `design-to-board`. Don't run it: it is a separate step the user starts.
