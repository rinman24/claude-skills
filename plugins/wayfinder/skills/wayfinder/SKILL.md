---
name: wayfinder
description: Chart the way to one destination that is too big for a single session and whose route is still foggy. Keeps a committed map of tickets under .scratch/wayfinder/, resolves one decision ticket per session with grilling, domain-modeling and prototype, writes a design draft for review, and publishes a design document of increments for design-to-board. Itself writes only the map, its design draft and the design document (and, in a repo with plumb's service layout, adds each new service's layout entry and runs plumb to regenerate its import-linter configs); never builds.
disable-model-invocation: true
---

A loose idea has arrived, too big for one session, and the way from here to the **destination** is still in fog. Wayfinder charts that way as a **map** of **tickets**, resolves the **decision tickets** one session at a time, and publishes a **design document** that lists the **increments** squadra will build. Its vocabulary is in the plugin's [GLOSSARY.md](../../GLOSSARY.md); use those terms.

## What wayfinder writes

Wayfinder itself writes two things: the map, under `.scratch/wayfinder/<map>/` ([MAP-FORMAT.md](./MAP-FORMAT.md)), and the design document, at `docs/design/<map>.md` ([DESIGN-FORMAT.md](./DESIGN-FORMAT.md)). Both are committed. Until Publish, the map's folder can also hold a **design draft**: the design document as Publish would write it, for review. The skills it calls write their own files under their own rules: domain-modeling writes glossary files, and prototype writes throwaway prototype files under `.scratch/prototypes/<map>/` (outside the map folder, unless a UI prototype has to sit inside the app), which end up on a never-merged `prototype/<name>` branch or are deleted, never left on the current branch. In a repo that uses plumb's `service-layout.toml`, Publish also adds the layout entry of each service the map creates (it never changes or removes an existing entry), and runs `plumb config`, which writes the repo's two import-linter configs; they are generated, never hand-edited, and not a build. A layout entry places a service's package; it creates no package.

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

One mode, five operations. Pick the operation from what the user asked:

- `/wayfinder <loose idea>`: **Begin**.
- `/wayfinder <map> [ticket]`: **Resolve**.
- "revise …" naming a closed ticket: **Revise**.
- "draft <map>": **Draft**.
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
7. **Stop.** One ticket per session. If every ticket is closed and Fog is empty, say the map can be drafted for review (Draft), or published.

### Revise

Only when the user explicitly says a closed decision changed. Never revise on your own initiative, and don't design around a decision you think is wrong: put it to the user.

1. On the closed ticket: set `Status: revised` and add a `## Revised <date>` section saying what changed, linking the replacement.
2. Open the replacement ticket with `Replaces:` pointing back and the same `Unblocks:`; it is resolved in its own session. The replacement is a decision ticket (grilling, research or prototype), never an errand: it carries the decision. If a manual step has to come first, also open an errand whose `Unblocks:` names the replacement.
3. Rewrite the old ticket's line in Decisions so far to point at the replacement, and repoint every `Blocked by` that named the old ticket. In unpublished increment rows, replace the old ticket with the replacement in `Decided by`. A published row that names it can't be edited: list it as a dependent (step 4), and the next Publish withdraws it and adds a new row.
4. Flag dependents: list every ticket whose Resolution relied on the old decision and every increment it decided, in the map and in your reply.
5. Settled terms: scan `GLOSSARY-SETTLED.md` for rows whose `Ref` is the revised ticket's ref (a text search, not a Lookup), and have domain-modeling `Reopen` each one, with the user's revision as the reason.
6. If the design document is published, set its `status: revising` and change nothing else. Publish rewrites it. Don't run `plumb config`: plumb keeps the committed rules of a service in a `revising` document, so the config check still passes.

### Draft

Write down what Publish would write, while it can still change freely: a published row is frozen, and a design draft's isn't. Draft is optional; Publish works without one.

1. Run check 1 in [DESIGN-FORMAT.md](./DESIGN-FORMAT.md). If a ticket is `open` or `in progress`, or Fog isn't empty, name it and stop: there is nothing complete to review yet.
2. Write `.scratch/wayfinder/<map>/design-draft.md`, replacing any earlier one. It is the whole design document as Publish step 2 describes it, with three differences: `status: draft`; `Published` stays blank on every row not yet published; and nothing outside this file changes, so withdrawals are shown here and not made in the map. `revision` and `changed` say what the next Publish would set. Every Services and Contracts cell comes from a closed ticket, the code or the previous revision. When none of them gives it, don't fill it with a guess: name the gap to the user and ask whether to open a ticket for it.
3. Run the other checks on the draft, except the `cleared` half of check 6. Skip what Publish does about plumb. Name every failure. Fix one only by correcting the draft, or an unpublished increment row in the map together with the draft; a failure that needs a decision goes to the user. Leave the draft in place even when a check still fails.
4. **Stop.** Say which checks passed. When all of them do, say the draft can be reviewed: `/goldfish-plan <map>` if the goldfish plugin is installed, or the user's own reading. Never start the review or Publish yourself.

What a review changes follows the map's own rules. Draft rows and unpublished increment rows are edited freely, in both files at once. A question nobody has answered becomes a ticket, resolved in its own session. A closed decision changes only through Revise. After a ticket is opened or revised, the draft is out of date: run Draft again once the map is complete.

**At Publish**, when the map has a design draft: the map still decides. Compare the draft with the map and the tickets, name every difference to the user, and take from the draft only what they support. Then the document is written from it, so the Services and Contracts that were reviewed are the ones published. Delete `design-draft.md` in the same commit as the document.

### Publish

1. Run every check in [DESIGN-FORMAT.md](./DESIGN-FORMAT.md). If any fails, name each failure and write nothing. Check 4 is the one check run as a script: you choose the context, the script compares, and you name the context it read. From the repo root, give it the increment names, behaviours and operations on stdin, one per line: `python3 -B "${CLAUDE_PLUGIN_ROOT}/scripts/settled_terms_check.py" --context "<context>" --settled GLOSSARY-SETTLED.md --engine <name> …` (one `--engine` per Engine in Services). The four `Calls` checks (16–19) fail closed: a blank `Calls` on a declaring row is a failure, never read as `none`, and a callee with no Services row is a failure, never left out. Then find plumb's config check in the target's CI: the step with `check: config` that runs plumb's GitHub Action (`quiet-development/plumb@<ref>`) or its Azure Pipelines template (`version: <ref>`). Its `root` input (default `.`) is the **plumb root**. The ref is a full commit SHA (40 hex characters) with its tag in a comment beside it on the same line (`quiet-development/plumb@<SHA> # v0.5.0`, `version: <SHA> # v0.5.0`), or a bare tag (`@v0.4.0`), which is accepted for now. Then find the **pinned commit**, the one commit Publish runs plumb at:
   - Every plumb step in the CI must name the same ref, and with a SHA the same tag comment. Two SHAs, two tags, or a SHA with no tag comment is a failure, because Publish can't tell which plumb the check runs.
   - These values go into commands, whether they come from CI text or from the user (no config check), so check their form before any command runs, and fail on anything else: the SHA is exactly 40 lowercase hex characters (`^[0-9a-f]{40}$`), the tag matches `^v[0-9]+\.[0-9]+\.[0-9]+$`, and the plumb root is a relative path of letters, digits, `.`, `_`, `-` and `/`, with no `..` part. Use them only inside single quotes.
   - **A call to plumb's remote uses no git config and no credential: not the user's, not the system's, not the target repo's, not the environment's** (plumb is public). Run each one from `T`, a new empty temporary directory, in a clean environment: `cd "$T" && env -i PATH="$PATH" HOME="$T" GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null UV_NO_CONFIG=1 UV_PYTHON_INSTALL_DIR="$HOME/.local/share/uv/python" <command>` (the last variable only lets uv find its Pythons). Delete `T` after the call.
   - Resolve the tag at plumb's remote, in the clean environment: `git ls-remote https://github.com/quiet-development/plumb 'refs/tags/<tag>' 'refs/tags/<tag>^{}'`, and keep only lines whose ref is exactly `refs/tags/<tag>` or `refs/tags/<tag>^{}` (ls-remote also matches a branch whose name ends that way; any other matching line is a failure). Take the `^{}` line if there is one (an annotated tag). With a SHA pin, the tag must resolve to that SHA; a tag that doesn't resolve, or resolves to another commit, is a failure that names both values. With a bare tag, the commit it resolves to is the pinned commit.
   - Name it to the user as `plumb <tag> (<SHA>)`.

   If no config check is found but the repo has a `service-layout.toml`, ask the user for the tag and the plumb root before you write anything, and resolve the tag the same way.

   If the plumb root has `service-layout.toml`, a **new service** is a service with a declaring row in this revision's Services whose `Introduced in` names a live row, and no entry in the layout. An entry is a `services` table whose TOML key is the service's name, quoted or not (`[services.Clock]` and `[services."Clock"]` are the same entry). For each one, ask the user, before you write anything: its package; unless its Layer is Client, its contract module; and, unless its Layer is Client, the Protocol class each distinct `Contract` value in its Contracts rows binds to. A Client gets a package only, whatever its Contracts rows say. Its `layer` is the Layer in its Services row. Never derive or default an answer from the service's name or from other entries, and don't check the answers yourself: plumb checks the layout in step 5. Publish never changes an existing entry, so these are failures, named before you write anything, for the user to fix in the layout first: any Services row (declaring or referenced) whose entry's `layer` differs from its Layer; a referenced row, or a declaring row whose `Introduced in` is blank or names a withdrawn row (a stranded service), with no entry; and a `Contract` value with no binding in an existing entry, except for a Client (plumb binds nothing for a Client).
2. Write `docs/design/<map>.md` as `wayfinder-design/2`: the record and the contract built from the map, never a copy of `map.md`. From the decisions, Services gets a declaring row with its complete `Calls` (or `none`) for each service the map creates or changes, and a referenced row (Layer only) for each other service a declaring row calls. Services also keeps a declaring row for every declaring row in the previous revision, each stranded service with its `Encapsulates`, `Introduced in` and Contracts rows (none for a Client) as in the previous revision and its `Calls` by the declaring-row rule (DESIGN-FORMAT, Services). Contracts gets the complete contract of each new service and each service whose contract changes, except Clients, which have none: drop any Contracts rows the previous revision has for a Client. Increments carries the map's `Pulse` column, its pulse milestones, any numbered pulses, its Behaviours rows and any proving path, and Rules carries DESIGN-FORMAT's three `Rule:` lines plus the `Proving path:` line if there is one. Published rows already in the document keep their IDs; a changed row is withdrawn (`r1, withdrawn r2`) and replaced by a new ID. Withdrawing a row also withdraws every live row that depends on it (the withdrawal cascade in DESIGN-FORMAT's Increment identity).
3. Fill `Published` for every row first published in this revision (`r<N>`), in the document and in the map.
4. Set `status: cleared`, set `revision` (1, or one more than before) and `changed` (the sections that changed; empty on revision 1).
5. If the plumb root has `service-layout.toml`, first add the entry of each new service (step 1) at the end of the file, with your answers:

   ```toml
   [services."<name>"]
   layer = "<Layer>"
   package = "<package>"
   contract = "<contract module>"

   [services."<name>".contracts]
   "<Contract>" = "<Class>"
   ```

   A Client's entry has `layer` and `package` only. Never change or remove an existing entry. Then run `plumb config` at the pinned commit, never another (another commit can generate different text), by its SHA, never its tag, and name the plumb root as an absolute path, in the clean environment (step 1): `uvx --from 'git+https://github.com/quiet-development/plumb@<SHA>' plumb config --root '<absolute plumb root>'`. It checks the layout and rewrites `importlinter.composition.toml` and `importlinter.edges.toml` in the plumb root from the cleared documents and the layout. If it exits non-zero, report its message, put the document, the map, `service-layout.toml` and both configs back as they were (a config plumb created is deleted), and stop. Otherwise commit the layout, both configs, the document and the map, in one commit on the current branch: the target's required `config-check` compares the committed configs with plumb's output, so a Publish PR without them fails. Without `service-layout.toml`, skip this step.
6. Tell the user the document is cleared for `design-to-board`. Don't run it: it is a separate step the user starts.
