# T2 · Löwy's decomposition across wayfinder, design-to-board and target repos: ledger

Goal: enforce the decomposition design-to-board's DB-D18–DB-D23 rule.
- Wayfinder decides the structure.
- design-to-board verifies the plan.
- Target-repo CI verifies the build with the import-direction check.
- A conformance check compares a delivered map with its design document.
- squadra stays naive.

This is T2 from the wayfinder port. Its row in `docs/wayfinder-port/LEDGER.md`
holds the history up to S0. This ledger is the source of truth from S0 on;
the port row only points here.

Branches: each session branches from `origin/main` as `docs/t2-<unit>` or
`feat/t2-<unit>`, in a new worktree under `.claude/worktrees/`. It ends with a
PR to main, as T2c-R, T2c-R2 and T2c-J did. This ledger lives on main.

## Starting decisions

Cite these by ID; don't copy them here.

- design-to-board `docs/design-to-board/LEDGER.md`:
  - DB-D18: where the decomposition is enforced;
  - DB-D19: `Calls`, the composition rules, contract operations and type pairs;
  - DB-D20: an Engine may call ResourceAccess;
  - DB-D21: build by layers, in pulses with milestones;
  - DB-D22: the import-direction check enforces declared edges through a
    per-service allow-list, with no baseline from the code graph;
  - DB-D23: T2c builds the sandbox skeleton and proves the conformance check
    on fixtures; sandbox r5; advisory until calibrated.
- Tool rulings: `research/T2C-TOOL-RESEARCH.md` and
  `research/T2C-STATE-OF-THE-ART.md`, their "Rulings" tables.
  - The service layout (the former "layer map", T2-D3) is target-owned.
  - gswa-backend is an example only.
  - import-linter is the CI tool.
  - The conformance check is built on grimp and griffe.
  - The tool has its own public repo with semver tags.
  - Output starts as plain text.
- Names: `~/Code/board-knowledge/sessions/2026-10-28-eric-decomposition-vocabulary.md`,
  Choice: proving path, conformance check, surplus, shortfall. Its follow-up,
  `2026-10-28-eric-decomposition-vocabulary-followup.md`, was adopted as
  written at T2-E ([T2-D2–T2-D6](#decisions)). The terms are settled in
  `docs/service-decomposition/GLOSSARY.md`, the Wayfinder glossary and
  `GLOSSARY-SETTLED.md`.
- [T2-D1](#decisions): protecting the rule sources.

## Repo facts

- **Target repo:** `quiet-development/squadra-sandbox` (was `rinman24/squadra-sandbox`).
  - Moved 2026-12-08 (T2-org) to the org `quiet-development` (Rich the only
    member and owner; GitHub Team, 1 seat, because a Free org has no rulesets
    on private repos). The rulesets, CODEOWNERS and the required check came
    across unchanged; the collaborator `agent-pr-author` did not.
  - Board: `https://github.com/orgs/quiet-development/projects/1`, a copy of
    the user board (Projects v2 boards don't move between owners; the move
    wizard lists no projects). Issue #8 re-added, Status Done; workflows as
    before. The old user board `rinman24/projects/1` was closed 2026-12-09
    (T2-org-2).
    `squadra.toml` points at the org (sandbox PR #19, merged 2026-12-08).
  - Agent PR author: App `agent-pr-author-wren` (id `6125505`, owned by
    the org), installed on the sandbox only (installation `190670265`):
    contents, issues, pull_requests write; organization_projects write;
    metadata read. Key: keychain item `agent-pr-author-wren-key`, account
    `Richs-MacBook-Pro` (base64 PEM). Probes 2026-12-08: repo read, board
    read, item edit all pass.
  - Ruleset `26103470` is **active** since 2026-12-08. Juval's test: (a)
    App PR #20 BLOCKED, then CLEAN after `rinman24` approved (2026-12-09);
    (b) `rinman24` PR #21 CLEAN with no review (no bypass found: at 0
    required approvals the only code owner's own PR needs no review), so
    T2-D15 dropped (b). Both closed unmerged by the App and their branches
    deleted (T2-org-2). The `rinman24` token can edit the ruleset (it
    enabled it). A direct push to `main` as `rinman24` is refused by both
    rulesets (GH013, T2-D15 (6), 2026-12-09).
  - Branches: only `main` since 2026-12-09 (T2-org-2 deleted the merged
    `feat/skeleton`, `chore/fleet-name` and `chore/org-board`).
  - Private, default branch `main`, cloned at `~/Code/squadra-sandbox`.
  - T2c-1 (2026-10-28) added the closed-layer skeleton in sandbox PR #17
    (`feat/skeleton`): package `sandbox`, `layer-map.toml`,
    `docs/design/skeleton.md` (provisional), `importlinter.composition.toml`,
    `importlinter.edges.toml`, `tests/test_bad_import_fixtures.py`,
    `.github/CODEOWNERS` and `.github/workflows/import-direction.yml`.
  - Rulesets on `main`, no bypass actors:
    - `26103469` "import-direction required", active: required status check
      `import-direction` from GitHub Actions (integration 15368).
    - `26103470` "rule sources: code-owner review", active since
      2026-12-08 (T2-org): a `pull_request` rule with code-owner review and
      0 approvals (T2-D15 (1)).
  - Since ruleset A, a commit reaches `main` only through a PR whose
    `import-direction` check passed. That includes the `[fleet] name`
    bookkeeping.
  - The plan allows rulesets on this private repo. Branch protection GET
    returned 404 "Branch not protected", not the 403 upgrade message, and a
    ruleset created as `disabled` was accepted.
  - The `import-edges (advisory)` job runs the allow-list and isn't required
    (DB-D23).
  - Board history is in `docs/design-to-board/LEDGER.md`, Repo facts.
  - `squadra.toml` has `[fleet] name = "sandbox"` (sandbox PR #18, merged
    2026-12-06, `562d149`). `tag_prefix` stays `"fleet:"`, so the board's
    labels didn't change. `squadra init --check --provider github` passes
    there (`config OK`) with squadra `396d2ef`.
  - The machine user `agent-pr-author` (id `365806368`, created
    2026-12-06) is retired (T2-D13 (6); Rich, 2026-12-09, T2-org-2): not a
    sandbox collaborator since the move, account deleted by Rich. It
    never held a token.
  - The probe App `agent-pr-author-app` (id `6102375`, on `rinman24`) was
    deleted 2026-12-09 (T2-org-2) with its keychain item `t2-auth-app-key`.
- **squadra on Rich's Mac:** `uv tool` install at `396d2ef` (squadra PR #79),
  reinstalled 2026-12-06 from `e89d938`. The version string stays `v0.1.0a1`.
- **gswa-backend:** an example only. Read it if useful; never edit it or run
  anything against it.
- **plumb:** the tool. It holds the config generator, the config check and
  the conformance check (T2-D3). The repo `rinman24/plumb` is free but not
  created yet; T2c-2 creates it, public, with semver tags.
- **squadra:** `rinman24/squadra`, public. Its side of T2 is its N39.
- **Board sessions:** `~/Code/board-knowledge/sessions/`.
  - Juval, 2026-10-28: `where-enforce-service-decomposition`,
    `engine-calls-resourceaccess`, `layers-vs-dependencies-agents`,
    `ci-strictness-sandbox-sequencing`.
  - Juval, 2026-10-09: `services-layer-enforcement`.
  - Eric, 2026-10-28: `decomposition-vocabulary`.

## Session budget

Same as the port: under ~100K tokens per session, hard ceiling 120K, ~80K
of planned work per unit, one unit per session. Near the ceiling, stop,
update this ledger and write the next handoff.

## How sessions hand off

Handoffs are prompt files in `handoffs/`. Under HD1 they stay out of git
(`.gitignore`: `docs/*/handoffs/`): each lives in the worktree of the session
that wrote it, and that session tells Rich the absolute path. Write them from
`HANDOFF-TEMPLATE.md`, which is tracked. To start a session, open a terminal
in `~/Code/claude-skills`, start `claude`, and give it the handoff (paste it,
or send its path). The handoff says which branch and worktree to create.

## Session protocol

Start:
1. Read the handoff prompt.
2. `git fetch`; branch from `origin/main` in a new worktree.
3. Read this ledger and `LESSONS-LEARNED.md`.
4. Mark the unit `in progress` in [Work items](#work-items).

End:
1. Update item statuses and the session log.
2. Update [Rich's queue](#richs-queue), and record his rulings in
   [Decisions](#decisions).
3. Append lessons to `LESSONS-LEARNED.md`.
4. Write the next handoff from `HANDOFF-TEMPLATE.md` into the main
   checkout's `~/Code/claude-skills/docs/t2-decomposition/handoffs/` (local,
   HD1), never a worktree's: removing the worktree deletes it. If the
   isolation guard refuses the write, give Rich the `cp` command.
5. Commit, push with
   `git -c credential.helper= -c credential.helper='!gh auth git-credential' push`,
   and open a PR. If main moved, merge `origin/main` into the branch; never
   rebase or force-push.
6. Tell Rich the PR, the handoff path and what's open in his queue.

## Status legend

`todo` · `in progress` · `done` · `blocked` · `dropped`

## Rich's queue

- [x] Review and merge T2a's PR (`docs/t2a-design-format`): DESIGN-FORMAT
  `wayfinder-design/2`. Then start T2b
  (`/Users/richinman/Code/claude-skills/.claude/worktrees/docs+t2a-design-format/docs/t2-decomposition/handoffs/T2b-design-to-board-checks.md`).
  T2c-2's handoff can be written once T2a merges.
- [x] Review and merge T2b-1's PR #41 (`feat/t2b-design-to-board-checks`). Merged 2026-12-06 (`4e078ea`).
- [x] DESIGN-FORMAT question from T2b-1 (withdrawn rows and declaring). `/ask-juval` ruled; adopted as T2-D11.
- [x] Review and merge PR #42 (`docs/t2-d11-declaring-rows`: T2-D11 and T2-D12
  wording). Merged 2026-12-06 (`b9433bb`).
- [x] Start T2b-2 from its handoff and the T2-D12 addendum. Done 2026-12-06.
- [ ] Review and merge PR #44 (`feat/t2b-2-pulse-checks`): checks 5 and
  24–29, check 9 and 21 per T2-D12, the `Behaviours` body. Plugin 0.5.0.
- [ ] Confirm the T2b-2 ruling on check 21 (addendum, open point): a stranded
  callee asks for nothing. Reason: under T2-D12 (3), a caller's `Calls` lists
  a stranded service only if its creator was delivered, so no row is left to
  depend on. The other option (report it once) would fail a document that
  T2-D12 makes valid. If you agree, record it as a decision; if not, take it
  to `/ask-juval`.
- [ ] Start T2c-2 from
  `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2c-2-plumb-config.md`.
- [x] `/ask-juval` on the five project-design items from T2a. Ruled as
  T2-D8 (2026-12-03) and written into DESIGN-FORMAT on T2a's branch.
- [x] `/ask-eric` on the words T2-D8 brings into Wayfinder, then `/ask-juval`
  on Eric's blocking question. Ruled as T2-D9 (2026-12-04) and applied on
  T2a's branch.
- [x] Start T2-prep beside T2b-2, from its handoff (`/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-prep-sandbox-readiness.md`). Done 2026-12-06; its T2-D7 steps 3–5 moved to T2-auth.
- [x] Start T2-auth from `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-auth-authoring-identity.md`. Done 2026-12-07 (part): rulings made, recording moved to T2-auth-record.
- [x] Start T2-auth-record from `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-auth-record.md`. Done 2026-12-07.
- [x] Review and merge PR `docs/t2-auth-record` (T2-D13, T2-D14) and squadra's PR `docs/n47-parallel-hosts` (N47, SQ12–SQ15). Merged: #47 and squadra #84.
- [x] Start T2-org from `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-org-move-and-app.md`.
- [x] Approve sandbox PR #20 (Juval's test (a)); don't merge it. Done 2026-12-09; #20 went CLEAN.
- [x] Rule on Juval's design for test (b) and answer his question 2 (do you author sandbox PRs yourself?); write the Choice in `~/Code/board-knowledge/sessions/2026-12-08-juval-code-owner-self-review-gap.md`. His question 1 is answered: yes, the `rinman24` token edits the ruleset.
- [x] Choose on Juval's follow-up. Adopted 2026-12-09 as T2-D15 (5)–(7).
- [x] In your own shell, check that a direct push to `main` of `quiet-development/squadra-sandbox` as `rinman24` is refused (T2-D15 (6)). Done 2026-12-09 (T2-org-2): an empty commit was refused with GH013, which named both rulesets ("Required status check `import-direction` is expected"; "Changes must be made through a pull request"). Local `main` reset to `a0b2c7e`.
- [x] Start T2-org-2 from `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-org-2-finish.md`. Done 2026-12-09.
- [x] Review and merge PR `docs/t2-org-2`. Merged: #49.
- [ ] Start T2-audit from `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-audit-post-merge.md`.
- [x] Write the Choice field in the two 2026-12-07 board sessions (Juval parallel hosts: (i′) adopted; Eric terms: five renames adopted).
- [x] Decide what to do with the probe App `agent-pr-author-app` on `rinman24` (id `6102375`, installed on the sandbox) and its keychain item `t2-auth-app-key`. Ruled 2026-12-07 (Eric, adopted): delete both in T2-org; the org registers `agent-pr-author-wren` fresh.
- [x] squadra: add Eric's note under Vertical in `~/Code/squadra/GLOSSARY.md`
  (T2-D9). squadra PR #81, merged 2026-12-06 (`c9e9e29`), as note N46.
- [x] Before the first squadra run in the sandbox (T2-D7). Done 2026-12-09 (T2-org-2); (b1) moved to T2-r5's dependencies. Steps 1–2 done
  2026-12-06 (`agent-pr-author`); steps 3–5 wait on T2-org (the org's App `agent-pr-author-wren`, T2-D13):
  1. [x] Create the agent authoring account as a machine user. Name it for its
     role. Keep "genshift" out of its login, display name and commit email.
     Check GitHub's terms on machine accounts first.
  2. [x] Add it to the sandbox as a write collaborator, never as a bypass actor.
  3. [x] Credential: the App's installation token (T2-D13), probed 2026-12-08 (T2-org).
  4. [x] Enable ruleset `26103470`. Active 2026-12-08.
  5. [x] Run Juval's test, as rewritten by T2-D15 (4): (b2) done 2026-12-09
     (#20 BLOCKED until you approved, then CLEAN; #20 and #21 closed in
     T2-org-2). (b1) is a T2-r5 dependency (SQ13 and the Claude-session
     credential rule).
- [x] Before sandbox r5, the bookkeeping carried from design-to-board S16
  (done 2026-12-06 in T2-prep):
  1. Add `[fleet] name` to `~/Code/squadra-sandbox/squadra.toml`, and merge
     it to the sandbox's `main` through a PR (ruleset A blocks direct pushes).
  2. Reinstall squadra at `main`.
  3. Run `squadra init --check --provider github` there.
- [ ] Three format questions from #41's reviews: a blank Contracts Input, a
  warning for more than two contracts, and whether a `Calls` entry may name
  its own service (a queued Manager or Utility self-call passes check 20).
  T2b-2 adds: check 28 counts a new Manager's or Utility's call to itself as
  a cycle. One ruling settles both.
- [ ] `/ask-juval` on check 30 (T2-D12(6)): its stranded-`Calls` clause
  compares with the previous revision's `Calls`, which a
  `wayfinder-design/1` previous revision doesn't have. Proposed: skip the
  clause when the previous revision is version 1. Context bundle (local):
  `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/ask-juval-check30-v1.md`.

## Work items

| ID | Item | Depends on | Est. | Status | Notes |
|---|---|---|---|---|---|
| S0 | Set up T2: this ledger, lessons, template, handoffs for T2-E and T2c-1; rule question 6 (T2-D1) | — | ~35K | done | |
| T2-E | `/ask-eric` follow-up, then settle terms with the domain-modeling skill | — | ~60K | done | T2-D2–T2-D6. Created the Service decomposition glossary; added three Wayfinder terms, six GLOSSARY-MAP lines and 21 settled rows |
| T2a | Wayfinder: DESIGN-FORMAT and the Publish step. Covers the `Calls` column and Services' declaring and referenced rows (T2-D4), contract operations and type pairs, DB-D20 and DB-D21 Rules lines, and the gap rulings (T2-D6) | T2-E | ~80K | done | Not split. DESIGN-FORMAT is now `wayfinder-design/2` (plugin 0.3.0): design-to-board's reader matches exact headers, so the new columns break version 1. Adds `Calls` and declaring/referenced rows, a Contracts section (Service, Contract, Operation, Input, Output, Type pair; the complete contract after delivery, like `Calls`), a `Pulse` column with pulse milestones named `<Pulse> complete: …` (Eric's first session wrote `<Layer> complete`; a pulse isn't a Layer, and two pulses have no Layer value), the `Proving path:` Rules line, and the DB-D20 and DB-D21 `Rule:` lines. Checks 16–27 are new: `Calls` 16–19 (fail closed), call edges 20–21, Contracts 22–23, pulses 24–27; check 4's `Lookup` now covers operation and Engine names, check 5 counts pulse milestones, and check 9 now asks for a path of `Depends on` edges rather than a direct one (pulse plans need it). The four Juval items, and a fifth found in review, are marked pending in the text. MAP-FORMAT gains `Pulse`; Publish builds the new sections |
| T2b-1 | design-to-board: the `wayfinder-design/2` reader and checks 16–23; check 9's path form; the three warnings | T2a | ~80K | done | Split from T2b at start, as its handoff allowed (boot reading ran ~50K). Reads `Calls`, Contracts, `Pulse`, the `Proving path:` line and `v2-from`; v2 only (T2-D10). Checks 16–23 fail back to wayfinder by name, one fixture test each; check 9 already used a `Depends on` path and check 21 reuses it. Warnings (operation count at 12 and at 20 or more per contract, CRUD verb, expendable Manager) go to the report's notes and block nothing. Type pairs are `TypePair.FACTS_TO_PLAN` etc. Every check's fix now says Publish missed it, since Publish runs them all. A service touched only by withdrawn rows still counts as declaring (DESIGN-FORMAT question in Rich's queue). Plugin 0.4.0 |
| T2b-2 | design-to-board: pulse checks 24–29, check 5's two limits, and the `Behaviours` row's issue body | T2b-1 | ~60K | done | Decisions T2-D8, T2-D9, T2-D10, T2-D11, T2-D12. Check 9 and 5(b) per T2-D12; fixtures in the T2-D12 addendum. Checks 24–29 skip proving-path rows and rows published before `v2-from`, as rows checked and as `Depends on` targets; check 27 also skips rows check 24 rejected, so each failure stays alone. A milestone's Kind names the next pulse's increments without that pulse's milestone (DESIGN-FORMAT's example). Check 5 counts all live rows, pre-v2 and proving path included; 5(b) from live rows' `Touches` only. Check 21 skips a stranded callee (T2b-2 ruling, in Rich's queue). Check 28's cycle always fails check 21 too (known pair). Second fixture `tests/fixtures/pulsed.md`; `valid.md` unchanged. A `Behaviours` row's body adds a `Deliverable:` line from its Kind and Pulse only. 227 tests pass; mutations of check 21, 5(b) and the `v2-from` skip each fail a test. Plugin 0.5.0 |
| T2-prep | Sandbox readiness beside T2b-2: r5 bookkeeping (`[fleet] name`, squadra reinstall, `squadra init --check`), squadra's Vertical note (T2-D9 (2)), and T2-D7's authoring account, ruleset `26103470` and Juval's test | — | ~40K | done (part) | Done: sandbox PR #18 (`[fleet] name`), squadra at `396d2ef`, `init --check` OK, squadra PR #81 (Vertical note, N46), `agent-pr-author` created and added to the sandbox and its board (Eric chose the name). Not done, moved to T2-auth: the token, ruleset `26103470` and Juval's test. The handoff's fine-grained token failed its reach probe, and three `/ask-juval` sessions reopened the credential design |
| T2-auth | Explore the agent authoring identity: GitHub App or machine user, one per trust domain (repo owner), and moving a fleet between hosts. Then the sandbox's token, ruleset `26103470` and Juval's test (T2-D7 steps 3–5) | T2-prep | ~60K | done (part) | Probe 2026-12-07: an App installation token reads the sandbox repo but not the user-owned board (GraphQL NOT_FOUND; GitHub's REST docs agree). Rulings 2026-12-07 (Rich): (A) an org Rich owns, with an App as its authoring account; parallel hosts (i′) per Juval with Eric's five renames. Not recorded yet in Decisions or squadra's ledger: T2-auth-record does it. Part D (credential, ruleset `26103470`, Juval's test) moves to T2-org, after the sandbox and board move to the org |
| T2-auth-record | Record T2-auth's rulings: T2-D13 (authoring account per trust domain; (A)), the parallel-hosts ruling (i′) with Eric's renames, and Part C on squadra's ledger. `/ask-juval` on Eric's blocking question (is Escalated charged?) and `/ask-eric` on the authoring account's name (must cover App, machine user and single user). Opens both PRs | T2-auth | ~50K | done | Juval: the charged count is Reaped plus Escalated (an Attempt is charged if it ran and failed). Eric: "agent PR author" replaces "authoring account"; names `agent-pr-author-<bird>`; the org's App is `agent-pr-author-wren`; the declined-claim record is `AttemptBudgetExhausted`. All adopted as written. T2-D13, T2-D14; squadra N47, SQ12–SQ15. Earlier notes: Sessions: `~/Code/board-knowledge/sessions/2026-12-07-juval-parallel-hosts-claim-contract.md`, `…/2026-12-07-eric-claim-lease-rehost-terms.md` |
| T2-org | Create the org Rich owns; move `squadra-sandbox` and its board there; register the org's App `agent-pr-author-wren` (T2-D13); delete the probe App `agent-pr-author-app` and keychain item `t2-auth-app-key`; then T2-D7 steps 3–5 (credential, enable ruleset `26103470`, Juval's test) | T2-auth-record | ~70K | done (part) | Done 2026-12-08: org `quiet-development` (Team), sandbox moved, board copied, sandbox PR #19, App `agent-pr-author-wren` registered and probed, ruleset `26103470` active. Juval's test: (a) half seen (#20 blocked), (b) failed (#21 CLEAN). `/ask-juval` (`2026-12-08-juval-code-owner-self-review-gap.md`): keep 0 approvals, move the invariant to the credential boundary, amend T2-D7, rewrite (b). Not ruled. Steps 7–8 left: T2-org-2 |
| T2-org-2 | Finish T2-org: Rich's ruling on Juval's (b) design; test (a)'s approval; close PRs #20 and #21; delete the probe App `agent-pr-author-app` and keychain item `t2-auth-app-key`; retire `agent-pr-author`; close the old user board; record | T2-org | ~40K | done | Done 2026-12-09: T2-D15 already ruled; direct push to `main` refused by both rulesets (GH013); #20 and #21 closed by the App and their branches deleted, with the merged `feat/skeleton`, `chore/fleet-name`, `chore/org-board`; probe App `6102375` and `t2-auth-app-key` deleted (Rich); `agent-pr-author` retired (Rich deleted the account); old board closed. App token script rewritten from the handoff (JWT from keychain, `unset GH_TOKEN`) and used for every sandbox write |
| T2-audit | The post-merge audit (T2-D15 (7)): flag any merged change to a code-owned path authored by `rinman24` with no review. Design the mechanism (Action on `push` to `main`, or a scheduled check) and where flags go | T2-D15 | ~30K | todo | |
| T2c-1 | Sandbox skeleton (DB-D23) and T2-D1 | — | ~70K | done | Sandbox PR #17, merged 2026-10-29. Hand-written import-linter configs until T2c-2's generator replaces them. Two configs: composition rules in the required `import-direction` job; the allow-list in a separate, non-required `import-edges (advisory)` job, not `continue-on-error`, because a job that stays green hides the findings DB-D23's calibration counts. The fixtures are a test in the required job, not fixture branches: branches rot as `main` moves and nobody runs them, while the test runs on every PR and fails if a config is weakened. Seven of the nine fixtures cover edge kinds (call up; Client→non-Manager; Manager→Manager; Engine→Engine; RA→RA; undeclared edge; implementation import), and two have unlisted importers (a package and a module). "No queued calls into Engines or ResourceAccess" isn't import-visible. Ruleset B is disabled until T2-D7's authoring account exists |
| T2c-2 | Create plumb's repo (`rinman24/plumb`). Build the config generator (`plumb config`): a per-service allow-list from each service's latest declaration, plus a rules-only tier (DB-D22). Build the config check (`plumb config --check`, T2-D2) and its separate CI job, and replace T2c-1's hand-written config | T2-E (name), T2a (format), T2c-1 | ~80K | todo | Includes the composite Action and the Azure step from T2C-STATE-OF-THE-ART §3 |
| T2c-3 | Conformance check in plumb (`plumb conformance`), proved on seeded fixtures: a known surplus edge, a shortfall, an undeclared operation and a missing module against a hand-written document; it must report exactly those (DB-D23) | T2c-2 | ~80K | todo | JSON is the record and Markdown is rendered from it, with three outcomes per surface: `match`, `surplus`, `shortfall` (T2-D2) |
| T2-r5 | Sandbox r5: the first map squadra builds, delivered through merges, then checked. Advisory until a run has zero check defects (DB-D23) | T2a, T2b, T2c-3, squadra delivering through merges, `[fleet] name`, T2-D13 (agent PR author, ruleset B enabled), squadra SQ13 (no fallback to `gh`'s login), T2-D15 (4) (b1) (a Claude session that opens PRs reports the App; needs the Claude-session credential rule), the sandbox's glossary seeded (T2-D6) | ~80K | todo | If squadra can't yet deliver through merges, that gap goes on squadra's ledger and T2c still closes on its fixtures |

## Open items

- **T2-D1 and the authoring account.** Resolved by T2-D7. The authoring account and
  enabling ruleset B are in Rich's queue, ahead of the first squadra run in
  the sandbox.
- **T2-D7's credential, reopened 2026-12-06 (T2-auth).** Resolved by T2-D13
  (2026-12-07): an org Rich owns, with the App `agent-pr-author-wren` as its
  agent PR author. T2-org carries it out.
- **For Juval (project design, from T2-E and T2a).** Resolved by T2-D8
  (2026-12-03): same-pulse edges, milestones against check 5, where a
  vertical increment sits, Query→Result at the Manager, and use case as
  B<n>. DESIGN-FORMAT carries the rulings; none is pending in the text.
- **For Eric (words, from T2-D8).** Resolved by T2-D9 (2026-12-04):
  `Acceptance` became `Behaviours`, "stage" was dropped for numbered pulses,
  Pulse was redefined, and Use case was amended. Behaviour, Layer pulse,
  Behaviours pulse, Execution complexity and Expendable Manager were added.
  Eric's blocking question (what a Behaviours row merges) went to Juval and
  is answered in T2-D9.

## Decisions

| ID | Decision | Status | Source |
|---|---|---|---|
| T2-D1 | The rule sources in each target repo are protected. These are the layer map, `docs/design/` and the generated import-linter config, plus any exemptions file. Rich is their CODEOWNER. A ruleset on `main` requires the import-direction check as a status check and code-owner review for those paths. No bypass actors: no Copilot coding agent and no agent account. Large organisations route boundary changes to a human owner (T2C-STATE-OF-THE-ART §1). Amended by T2-D7: an agent authoring account exists with write access only and is never a bypass actor; `CODEOWNERS`, the check's workflow and the fixture test are also code-owned | ruled 2026-10-28 (Rich, T2 S0); amended 2026-10-28 (Rich, T2c-1) | T2c-R2 question 6, as recommended. DB-D23's "advisory until calibrated" governs whether the edge gate blocks; T2-D1 governs who may change the rules |
| T2-D2 | Three checks, each defined by when it runs and what it can report, never by what it reads. The **import-direction check** runs on every PR and reports forbidden imports. The **config check** runs on every PR and reports a stale config; this was called the "drift check", a name now rejected because drift means code departing from the design. The **conformance check** runs once per delivered map and reports a **match**, **surplus** or **shortfall** on each of its three surfaces. These are also the JSON outcome values, and "conforms" in T2C-STATE-OF-THE-ART's Rulings now reads as match | ruled 2026-10-29 (Rich, T2-E) | Eric, `~/Code/board-knowledge/sessions/2026-10-28-eric-decomposition-vocabulary-followup.md`, adopted as written. T2c-R2 question 7, with framing (a) as the definition. Framing (b), that only the generator reads documents, is a fact about how plumb is built and goes in plumb's design notes. Surplus and shortfall are triaged as a document, squadra or check defect (DB-D23), which replaces "the defect goes to wayfinder" |
| T2-D3 | Names. The tool is **plumb** (`rinman24/plumb`), with three commands: `plumb config` generates the config, `plumb config --check` is the config check, and `plumb conformance` is the conformance check. The layer map is the **service layout**: the target-owned file that places each service at its repo path, names the composition root and records each exemption with its reason. One import-linter entry is an **import rule**. import-linter's own words (contract, layers, forbidden, protected) stay inside the generated config. The design document is authoritative for the layer of any service it declares. The service layout's layer applies only to rules-only services, and the config check fails if the two disagree | ruled 2026-10-29 (Rich, T2-E) | Eric, `~/Code/board-knowledge/sessions/2026-10-28-eric-decomposition-vocabulary-followup.md`, adopted as written. T2c-R2 question 8. Eric's naming test: "map" is settled in Wayfinder, and "contract" already means a service's public operations. The name was free, per Rich on 2026-10-29. Name metaphors (line, bob, true) never enter the glossary. T2-D1's "layer map" refers to the service layout |
| T2-D4 | `Calls` and absence. A `Calls` cell holds one of three things. `none` means the service is declared to call nothing. A list of names, such as `B, C (queued)`, is the complete set it calls, never the change. A blank cell means not declared, and it is legal only on a referenced service's row. A **declaring row** is for a service the map creates (`Introduced in`) or changes (named in a `Touches`). Its `Calls` cell is that service's **declaration**. A **referenced service** is one the map neither creates nor changes, listed only because a declaring row calls it. It has a Layer, and its `Encapsulates`, `Introduced in` and `Calls` are blank. It is never a declaration. Services becomes "the services this map creates, changes or calls", and the 2-service rule still counts `Touches` only. Publish runs four checks: every callee has a Services row, every row has a Layer, a declaring row's `Calls` isn't blank, and a referenced row's `Calls` is blank. DB-D22's "lists it" reads as "declares it" | ruled 2026-10-29 (Rich, T2-E) | Eric, `~/Code/board-knowledge/sessions/2026-10-28-eric-decomposition-vocabulary-followup.md`, adopted as written. DB-D22's two format consequences, which turn out to be one problem. A referenced row counted as a listing would put B into the edge-enforced tier with an empty allow-list. For T2a (format) and T2b (design-to-board checks) |
| T2-D5 | The **Service decomposition** context covers Löwy's Method as applied in target repos: layers, contracts, type pairs, call edges and the three checks. Its glossary is `docs/service-decomposition/GLOSSARY.md`, which check 4's `Lookup` resolves against. Context map: Wayfinder → Service decomposition and design-to-board → Service decomposition are Conformist. plumb → Service decomposition is Conformist, and plumb coins no terms. Wayfinder → plumb is Published Language. plumb → import-linter is an Anticorruption Layer: plumb's config generator is the only place the translation happens. Pulse, pulse milestone and proving path are Wayfinder terms | ruled 2026-10-29 (Rich, T2-E) | Eric, `~/Code/board-knowledge/sessions/2026-10-28-eric-decomposition-vocabulary-followup.md`, adopted as written. The term table as amended, with Layer and Composition rule added. Eric's review changed his "Conformist" for import-linter to Anticorruption Layer and reversed the plumb arrow to match the map's convention; Rich approved both. GLOSSARY-SETTLED gained 21 rows. Proving path rejects Spike and Pilot, and Vertical slice stays rejected under Subsystem. Type-pair words stay qualified in design-to-board code (`TypePair.FACTS_TO_PLAN`), never a bare `Plan`. The translation notes on Command and Spec are in the glossary |
| T2-D6 | Gap rulings, for T2a and T2b. (1) Use case: Löwy's term. In a design document it is a behaviour B<n>, and "one Manager per use case" is checked only in review. (2) Query→Result is a fourth type-pair kind, at the Manager only. A ResourceAccess read stays Spec→Rows. (3) A ResourceAccess write returns Rows when the caller needs what was stored, and nothing otherwise. A bare identity is a legal ResourceAccess input. (4) Increments get a `Pulse` column. (5) An edge is introduced conservatively: every increment touching A depends on B's `Introduced in`. (6) The naming questions plus the Engine question are DB-D19's "business verbs, not CRUD" test. The CRUD-verb lint is a warning, and check 4's `Lookup` extends to operation and Engine names. (7) The sandbox's glossary is seeded before r5. Eric's blocking question 2 and the gswa renames drop | ruled 2026-10-29 (Rich, T2-E) | Eric, `~/Code/board-knowledge/sessions/2026-10-28-eric-decomposition-vocabulary-followup.md`, adopted as written. Same-pulse edges, milestones against check 5, and Juval's confirmations of (1) and (2) are under Open items, for Juval. Operation-count thresholds, the pulse order, the "<Layer> complete: …" milestone names and the proving-path Rules line come from Eric's first session and go into DESIGN-FORMAT at T2a |
| T2-D7 | One agent authoring account, a machine user, authors every agent PR, from squadra and Claude sessions alike. It has write access only, is not a code owner and is never a bypass actor. `rinman24` stays the only code owner and approves. Consequence, accepted knowingly: no rule-source change authored as `rinman24` can land. squadra needs no code change because its token comes from `GH_TOKEN`; an App can replace the machine user later by minting the token outside squadra. Which to use follows who owns the board: a machine user (classic PAT with `repo` and `project`) when the board is a personal Projects v2 board, as the sandbox's is, because a GitHub App's installation token very likely can't reach a user-owned project; a GitHub App when the boards live in an organization (organization projects permission, per-repo installation, 1-hour tokens refreshed outside squadra). Rich chose the machine user for the sandbox (2026-10-29). Which agent opened a PR is PR metadata (a branch prefix or a label), not a second account. "genshift" stays out of squadra's repos: the account is named for its role. Meanwhile ruleset B (code-owner review) is built but disabled; it is enabled before the first squadra run in the sandbox, not before T2c-1 merges | ruled 2026-10-28 (Rich, T2c-1); credential superseded by T2-D13 (2026-12-07); consequence and step 5 amended by T2-D15 (2026-12-09) | Juval (`~/Code/board-knowledge/sessions/2026-10-28-juval-pr-authoring-identity.md`), option 1 plus option 3 for the interim. Wording since 2026-12-06: "authoring account", not "identity", which squadra's glossary keeps for what makes a Fleet, Increment or Attempt the same thing over time (Eric, `~/Code/board-knowledge/sessions/2026-12-06-eric-machine-account-login.md`, adopted by Rich). The account's login is `agent-pr-author`: no client, owner or "build" in it, since it authors for squadra and Claude sessions alike. Credential reopened 2026-12-06 (Open items, T2-auth). His blocking questions: squadra only opens PRs and never merges them (runner template; no `pr merge` in `src/squadra`); GitHub's terms on a machine account are to be checked when it's created. Juval also added `CODEOWNERS` and the workflow to the protected paths; T2c-1 added the fixture test on the same test (it is part of the required check) |
| T2-D8 | Juval's rulings on T2a's five project-design items. (1) **Same-pulse edges:** `Utilities` and `Managers`, the only layers with legal same-layer calls, split into numbered stages (`Managers 2`). Each stage is a pulse with its own milestone. An increment goes in stage k > 1 only if its service calls a same-layer service introduced in stage k − 1. A cycle fails back to wayfinder. DB-D21's "no dependencies inside a pulse" stands. (2) **Check 5:** the increment count is dropped. Two failing limits replace it: execution complexity (E − N + 2 with a virtual start and end node, over live rows) at most 12, and at most three Managers introduced or touched. The old "about 6" came from wayfinder SKILL.md's split rule. Its purpose, scope (one map per subsystem), was reconstructed from its remedy ("split per subsystem"), not remembered. Build-by-layers broke the link between row count and scope. (3) **Vertical increments:** a closing `Acceptance` pulse after the last layer pulse. It holds one `vertical (B<n>)` row per behaviour the proving path doesn't carry. Each row touches no service and depends only on the last layer milestone, and the pulse has no milestone. The last layer milestone's Kind names the Acceptance rows. Check 2 is unchanged. (4) **Query→Result at the Manager:** confirmed. The Method defines no type-pair kinds, and a Client's read must be a Manager operation (rule 6a). design-to-board warns when every operation on a Manager's contracts is Query→Result (the expendable Manager). (5) **Use case:** a B<n> is a use case in Löwy's sense, provided it is one trigger from one Client. "One Manager per use case" is replaced by his rules 6a and 6b, checked in review. Check 20 stays "Clients call only Managers and Utilities" | ruled 2026-12-03 (Rich, adopted as written) | Juval, `~/Code/board-knowledge/sessions/2026-12-03-juval-design-format-pulse-rulings.md`, both answers. The follow-up answer settles his blocking question on check 5 and makes the three-Manager limit a failure instead of the first answer's warning. Format consequences went into DESIGN-FORMAT: Sections, Pulses, checks 5 and 24–27, new checks 28–29. Wayfinder SKILL.md's split line and Publish step also changed. This amends T2-D6 (1), (2) and (5) and how DB-D19's "one Manager per use case" and DB-D21 read; the design-to-board ledger isn't edited. Reversal tests: if review or r5's conformance check finds a 6a violation that review missed, add an entry Manager to each Acceptance row so 6a becomes checkable. If interventions on sandbox runs cluster in the largest maps that passed check 5, add a work-row cap set from those runs. T2-D9 renamed `Acceptance` to `Behaviours` and replaced stages with numbered pulses |
| T2-D9 | Words and deliverables for T2-D8's pulses. (1) The closing pulse is `Behaviours`, not `Acceptance`. "Acceptance" already means design-to-board's sandbox run proving the tool, and r5 will have both. Its rows are "a `Behaviours` row". (2) `vertical (B<n>)` fits a row that touches no service: the vertical increment is the one whose delivery first makes the behaviour observable end to end. squadra's Vertical gets a one-line note saying so (squadra's ledger). (3) "Stage" is dropped as a duplicate concept. Utilities and Managers may take more than one pulse, numbered from the second (`Managers`, `Managers 2`), and never `Managers 1`, because a published `Pulse` cell is frozen. (4) Pulse is redefined as one step of the build order whose rows have no `Depends on` between them. A **layer pulse** touches at most one service per row and closes with a pulse milestone. The **Behaviours pulse** is the last pulse and has no milestone. (5) Use case is amended to Löwy's required behaviour: one trigger from one Client, carried by a call chain. **Behaviour** is added to Wayfinder. (6) Layer pulse, Execution complexity (rejecting cyclomatic complexity) and Expendable Manager are settled; "trigger" is a plain word. (7) Deliverables (Juval): a `Behaviours` row's PR merges a committed end-to-end test. The test fires B<n>'s trigger at its Client, runs over the real services with no test double for any service in the map's Services table, and adds tests only, so `Touches` stays blank. The row is delivered when the PR merges with the test passing. If the test can't pass without a service change, the map is revised. A harness the tests need is build infrastructure in `Utilities`. A proving path's last row delivers the same test with its code. A pulse milestone's PR merges the integration tests across its pulse and is delivered when they and the existing suite pass | ruled 2026-12-04 (Rich, adopted both sessions as written) | Eric, `~/Code/board-knowledge/sessions/2026-12-04-eric-t2d8-pulse-vocabulary.md`; Juval, `~/Code/board-knowledge/sessions/2026-12-04-juval-behaviours-row-deliverable.md`, which answers Eric's blocking question. Applied on T2a's branch: DESIGN-FORMAT (the Behaviours and Numbered pulses paragraphs, the pulse-milestone deliverable, checks 24 and 27–29), SKILL.md's Publish step, the Wayfinder and Service decomposition glossaries, GLOSSARY-MAP's design-to-board line, and GLOSSARY-SETTLED. In GLOSSARY-SETTLED, the 2026-10-29 Pulse row went settled → reopened → superseded on Rich's instruction; new Pulse, Behaviours pulse and Execution complexity rows were added. Pulse values T2b hard-codes: `Utilities`, `Utilities <n>`, `Resources`, `ResourceAccess`, `Engines`, `Managers`, `Managers <n>`, `Clients`, `Behaviours`, n ≥ 2. No mechanical check sees what a PR merges: design-to-board's issue body for a `Behaviours` row states the deliverable (Juval). No format version bump, since no `wayfinder-design/2` document has been cleared yet. The squadra Vertical note is pending in squadra |
| T2-D10 | design-to-board reads `wayfinder-design/2` only. Check 6 fails a version-1 document back to wayfinder, whose Publish rewrites it as version 2 with `v2-from`; rows published before that skip the pulse checks, so a board's existing Origins carry over. No dual grammar | ruled 2026-12-04 (Rich, T2b-1) | T2b's handoff left it open. No `wayfinder-design/2` document has been cleared yet, and the sandbox's `docs/design/skeleton.md` is provisional |
| T2-D11 | Withdrawn rows and declaring. (1) A service named in any increment's `Touches`, live or withdrawn, has a declaring row; a service never becomes a referenced row by withdrawal. A withdrawn increment may already be delivered and the document records no delivery state, so only "any `Touches`" is decidable from the document, and a declaration once made stays (fail closed, DB-D22). (2) Declaring is separate from limits: check 5(b) counts Managers from `Introduced in` and live rows' `Touches` only, matching 5(a). (3) `Introduced in` names a live increment (check 9 already enforces it) | ruled 2026-12-04 (Rich, adopted as written) | Juval, `~/Code/board-knowledge/sessions/2026-12-04-juval-withdrawn-rows-declaring.md`. T2b-1's code already does (1); his blocking question (does anything filter `Touches` to live rows?) is answered: 5(b) is T2b-2's, and the DB-D22 allow-list generator is plumb's (T2c-2), which must also take withdrawn rows as declaring. DESIGN-FORMAT wording in a separate docs PR (`docs/t2-d11-declaring-rows`). T2b-2 adds the Manager test: a Manager touched only by a withdrawn row doesn't count toward 5(b) |
| T2-D12 | Withdrawn creators (revises T2-D11(3); check 9 did not enforce a live `Introduced in`). (1) An increment that creates a service lists it in its `Touches` (check 9). (2) `Introduced in` names the live increment that creates the service if there is one, otherwise the withdrawn one; withdrawing it never blanks it. A declaring row whose `Introduced in` names a withdrawn row is **stranded**: no live row touches it (check 9), and its `Encapsulates`, `Introduced in` and Contracts rows stay as in the previous revision. (3) `Calls` is the declaration of the code as it stands at Publish; a call that only a withdrawn row adds is in it only if that row was delivered, and left out if in doubt, so an undelivered stranded service gets `none`. Records follow history, declarations follow the code. (4) A blank `Introduced in` means no increment of this map creates the service. (5) 5(b) counts Managers from live rows' `Touches` only. (6) New check 30, wayfinder only, from the previous revision: a blank `Introduced in` stays blank, a non-blank one is unchanged or moves to a row first published in this revision, every declaring row keeps a declaring row, and a stranded service's `Calls` gains no service. (7) Delivery state stays out of the document. Tripwire: at the second check 9 failure on a stranded service whose creator had been delivered in one map, or the third across maps, reopen T2-D11's premise (a `(delivered)` marker on withdrawn rows, `wayfinder-design/3`) | ruled 2026-12-05 (Rich, adopted as written) | Juval, `~/Code/board-knowledge/sessions/2026-12-04-juval-withdrawn-creator-introduced-in.md`, `2026-12-05-juval-withdrawn-creator-blocking-questions.md` and `2026-12-05-juval-stranded-service-calls.md`; Eric, `2026-12-04-eric-t2d11-referenced-row-wording.md` and `2026-12-05-eric-juval-rulings-vocabulary.md`. From PR #42's `/code-review` findings 1–4. Eric renamed Juval's "ghost" to "stranded" (true whether or not the creator was delivered); it stays out of GLOSSARY.md. Check 30 is numbered at the end, not inserted after check 5, because design-to-board's code and tests cite checks 6–29 by number. Publish step 2 keeps every previous declaring row; step 3 says "first published". The Contracts section's stranded-service clause rests on T2c-3's conformance check reporting a declared operation missing from the code as a shortfall; revisit if it doesn't. Code changes (check 9, 5(b), Juval's fixtures) go to T2b-2; check 30 has no translator code |
| T2-D13 | Agent PR author per trust domain. Supersedes T2-D7's credential part, and its term "authoring account". (1) A trust domain is the owner of a repository and its board. Always write it in full, never "domain". A fleet whose repository and board have different owners spans two trust domains, and that configuration is refused. (2) The agent PR author is the GitHub principal recorded as the author of the agent PRs opened in one trust domain. Never shorten it to "author" (git commits have their own author). Each trust domain has its own. Its kind is an App when the trust domain is an organization, or a machine user; a personal-account trust domain may use the user's own account with a PAT (adopter fallback), because GitHub's user-owned Projects v2 endpoints don't accept App installation tokens or fine-grained PATs. The kind and the mapping below live in this ledger, never in a name. (3) The trust domain registers, owns and controls it, and holds its keys. It never holds a grant in another trust domain, and squadra publishes no shared App. It has write access only, is not a code owner and is never a bypass actor; that trust domain's code owners approve. (4) A host holds credentials for exactly one trust domain, and each host has its own credential (its own PAT, or its own App key: an App has up to 25 keys, each revoked separately). squadra gets its token at each use from a credential Utility (static or App-minted) and refuses to start with no configured credential. It never falls back to `gh`'s own login (squadra SQ13). (5) Names: the stem `agent-pr-author` plus a neutral token, the first free one from the ordered list `wren`, `lark`, `heron`, `finch`. No trust domain name, owner, kind (`-app`, `-bot`) or digits. (6) Mapping: the org Rich owns → `agent-pr-author-wren`, an App registered by the org (T2-org; not the probe App). The org is `quiet-development`; App id `6125505`, installation `190670265` (2026-12-08). `rinman24` → `agent-pr-author`, machine user, historical: retired 2026-12-09 (T2-org-2), account deleted; `rinman24` has no agent PR author now. A solo user → the user's own login. (7) When the agent PR author is also the approver (the solo case), T2-D7's separation doesn't hold and agent PRs can't be told apart by author. Whether GitHub lets that person approve their own PR decides if the solo case can run under a required-review ruleset; open, for adoption docs | ruled 2026-12-07 (Rich, T2-auth: option (A)); names ruled 2026-12-07 (Rich, T2-auth-record) | Juval's draft T2-D7 text (`~/Code/board-knowledge/sessions/2026-12-06-juval-github-app-host-switching.md`), corrected for the T2-auth probe (an App can't reach a user-owned board; "Projects" is an organization permission) and the docs. Eric: "trust domain" by repository and board owner (`2026-12-07-eric-claim-lease-rehost-terms.md`); "agent PR author", the name scheme and the mapping (`2026-12-07-eric-agent-pr-author-naming.md`), adopted as written. The probe App `agent-pr-author-app` (id `6102375`, on `rinman24`) is in the wrong trust domain: deleted 2026-12-09 (T2-org-2) with the keychain item `t2-auth-app-key` |
| T2-D14 | Parallel hosts, squadra's ruling (i′) as T2 sees it. A fleet runs on exactly one host at a time, enforced by a fleet lease on the board; rehost moves it (squadra N47, ADR-0007). T2 consequence: T2-org moves the sandbox's board to the org before squadra writes any fleet lease, so the lease lands on the org board and nothing migrates. T2-r5 needs squadra's no-fallback guard (SQ13) when it runs on a machine logged in to `gh` as `rinman24` | ruled 2026-12-07 (Rich, T2-auth) | Juval, `~/Code/board-knowledge/sessions/2026-12-07-juval-parallel-hosts-claim-contract.md` section 4, with Eric's five renames (`2026-12-07-eric-claim-lease-rehost-terms.md`). The ruling itself, the contract and the build rows are squadra's (N47, SQ12–SQ15) |
| T2-D15 | The ruleset can't hold back its owner; the control is the credential. (1) Ruleset B (`26103470`) stays at 0 required approvals, code-owner review, no bypass actors. Its job: an App-authored change to a rule source needs `rinman24`'s approval. (2) The invariant is "no agent process ever holds `rinman24`'s token", enforced at the credential boundary: squadra through SQ13; a Claude session that opens PRs uses the App's installation token, not `gh`'s login. (3) T2-D7's consequence is replaced: a rule-source change authored as `rinman24` is Rich using owner authority he holds anyway; the control is that no agent holds that authority. (4) T2-D7 step 5 is rewritten: (b1) a Claude session, and later squadra, set up the standard way reports the App, not `rinman24`, and squadra refuses to start with no configured credential (SQ13's acceptance test); (b2) a rule-source PR opened by the App is blocked until `rinman24` approves (seen 2026-12-08/09: #20 BLOCKED, then CLEAN after approval). "The same change opened as `rinman24` is unmergeable" is dropped. (5) Admin operations (rulesets, org settings, App installations) are drafted by the agent and run by Rich in his own shell, outside any agent process. (6) Rich checks once, in his own shell, that a direct push to `main` as `rinman24` is refused. (7) A post-merge audit flags any merged change to a code-owned path authored by `rinman24` with no review; Rich reads each flag (his own edit, or a token leak). Work item T2-audit | ruled 2026-12-09 (Rich, T2-org); (5)–(7) ruled 2026-12-09 (Rich, T2-org) | Juval, `~/Code/board-knowledge/sessions/2026-12-08-juval-code-owner-self-review-gap.md`, adopted as written. His Q1: yes, the `rinman24` token edits the ruleset (this session enabled it). Q2 (Rich): rarely, small changes only, always a feature branch with a PR into `main`. Follow-up `2026-12-09-juval-count-zero-follow-up.md`: count 0 stands; the T2-org session ran the PUT, so his admin-operations amendment applies; adopted |

## Session log

Sessions before S0 (T2c-R, T2c-R2, T2c-J) are logged in
`docs/wayfinder-port/LEDGER.md`.

| Session | Date | Unit | Outcome | Handoff written |
|---|---|---|---|---|
| S0 | 2026-10-28 | S0 · set up T2 (branch `docs/t2-s0`) | Created this ledger, `LESSONS-LEARNED.md`, `HANDOFF-TEMPLATE.md`, and handoffs for T2-E and T2c-1 (local under HD1, in the `t2-s0` worktree). Units T2a–T2-r5 sized from DB-D18–DB-D23 and the T2c rulings. Rich ruled question 6 (T2-D1). The port ledger's T2 row now points here | `/Users/richinman/Code/claude-skills/.claude/worktrees/t2-s0/docs/t2-decomposition/handoffs/T2-E-eric-followup.md`, `/Users/richinman/Code/claude-skills/.claude/worktrees/t2-s0/docs/t2-decomposition/handoffs/T2c-1-sandbox-skeleton.md` |
| T2c-1 | 2026-10-28 | T2c-1 · sandbox skeleton (branch `docs/t2c-1-skeleton`; sandbox `feat/skeleton`) | Plan check passed. Identity conflicted: squadra and Claude sessions both open PRs as `rinman24`. Ran `/ask-juval` and Rich chose Juval's plan (T2-D7, first recorded as T2-D2 and renumbered when T2-E's T2-D2–T2-D6 merged first). Built the skeleton: sandbox PR #17, https://github.com/rinman24/squadra-sandbox/pull/17, open, CI green on both jobs, merge state CLEAN, waiting on Rich. Rulesets `26103469` (active) and `26103470` (disabled). Amended T2-D1 | None. T2c-2 waits on T2-E (the name) and T2a (the format); write its handoff once both are done |
| T2-E | 2026-10-29 | T2-E · `/ask-eric` follow-up and settled terms (branch `docs/t2-e-eric`) | Eric's follow-up session (`2026-10-28-eric-decomposition-vocabulary-followup.md`) was adopted as written, and the tool is named plumb. Rulings T2-D2–T2-D6. domain-modeling, with Eric's review, created `docs/service-decomposition/GLOSSARY.md` (29 terms) and added Pulse, Pulse milestone and Proving path to Wayfinder's glossary, six GLOSSARY-MAP lines and 21 GLOSSARY-SETTLED rows. `<tool>` replaced by plumb. Four project-design items went to Open items for Juval | `/Users/richinman/Code/claude-skills/.claude/worktrees/t2-e/docs/t2-decomposition/handoffs/T2a-design-format.md` |
| T2a | 2026-12-03 | T2a · DESIGN-FORMAT and Publish (branch `docs/t2a-design-format`) | Unit done, not split. DESIGN-FORMAT bumped to `wayfinder-design/2` with `Calls`, Contracts, `Pulse`, pulse milestones, the proving-path line, the DB-D20/DB-D21 `Rule:` lines and checks 16–27; MAP-FORMAT and Publish follow. A fresh-agent review against DB-D19–DB-D22, T2-D4 and T2-D6 found 13 items; 11 fixed, one rejected (queued calls follow the glossary's Queued call), one added to Open items for Juval (where a vertical increment sits). No new decision IDs claimed; the version bump is a consequence of the reader's exact-header match, noted in the T2a row | `/Users/richinman/Code/claude-skills/.claude/worktrees/docs+t2a-design-format/docs/t2-decomposition/handoffs/T2b-design-to-board-checks.md` |
| T2a-J | 2026-12-03 | `/ask-juval` on T2a's five project-design items (branch `docs/t2a-design-format`) | Juval ruled on all five (`2026-12-03-juval-design-format-pulse-rulings.md`), then answered his own blocking question on check 5 in a follow-up. Rich adopted both as written (T2-D8). DESIGN-FORMAT: stages, the Acceptance pulse, execution complexity, check 5 rewritten, checks 24–27 amended, checks 28–29 added, the pending notes removed. SKILL.md's split line and Publish step updated. Open item for Eric on the new words | T2b's handoff (local) updated in place |
| T2a-E | 2026-12-04 | `/ask-eric` on T2-D8's words, then `/ask-juval` on Eric's blocking question (branch `docs/t2a-design-format`) | Eric renamed `Acceptance` to `Behaviours`, dropped "stage", redefined Pulse, amended Use case and settled four terms. Juval ruled that a `Behaviours` row merges an end-to-end test and a pulse milestone merges its pulse's integration tests. Rich adopted both as written (T2-D9). Applied on T2a's branch: DESIGN-FORMAT, SKILL.md, both glossaries, GLOSSARY-MAP and GLOSSARY-SETTLED. The squadra Vertical note went to Rich's queue | T2b's handoff (local) updated in place |
| T2b-1 | 2026-12-04 | T2b-1 · design-to-board reader and checks 16–23 (branch `feat/t2b-design-to-board-checks`) | Split T2b at start. Rich ruled v2 only (T2-D10). Reader reads `Calls`, Contracts, `Pulse`, `Proving path:` and `v2-from`; checks 16–23 and three warnings added; fixture moved to v2 as a proving path over I1–I4, so reconcile tests keep their Origins. 185 tests pass; check 20's test shown to bite. Plugin 0.4.0 | `/Users/richinman/Code/claude-skills/.claude/worktrees/t2b/docs/t2-decomposition/handoffs/T2b-2-pulse-checks.md` |
| T2-D11-F | 2026-12-05 | T2-D11 follow-up: PR #42's review findings, `/ask-eric` and `/ask-juval` on withdrawn creators (branch `docs/t2-d11-declaring-rows`) | Rich ruled T2-D12 (revises T2-D11(3)). Eric's review of the two wording fixes found that check 9 didn't enforce a live `Introduced in`; that question went to Juval with findings 1 and 2. Five sessions: Eric (referenced-row wording), Juval (withdrawn creator), Juval (his blocking questions), Eric (vocabulary: "stranded", check 30), Juval (stranded `Calls`). DESIGN-FORMAT: declaring and referenced rows by `Touches`, `Introduced in` and stranded services, Contracts clause, 5(b), check 9, new check 30. SKILL.md Publish steps 2–3. Code changes go to T2b-2 through an addendum, since the T2b-2 handoff is in another worktree | `/Users/richinman/Code/claude-skills/.claude/worktrees/t2-d11/docs/t2-decomposition/handoffs/T2b-2-addendum-T2-D12.md` (copy into the `t2b` worktree; see Rich's queue) |
| T2-MR | 2026-12-05 | T2-MR · pre-merge `/code-review` of PR #41 and PR #42 (both branches) | No blocking bug in either. #41: 195 tests passed before; Rich approved check 8 over withdrawn rows (T2-D11 (1); found reading #42's DESIGN-FORMAT against #41's code), the proving-path failure collected with other grammar failures, and the 12–19 warning band, in `acd048f` (197 pass). #42: check 9's non-blank qualifier, the T2-D12 row's section reference, the trailing blank line, and two queue items (self-call as the third format question; `/ask-juval` on check 30 against a version-1 previous revision), in `5a2f808`. Check 21 with a stranded callee went to the T2b-2 addendum. Declined as re-litigating T2-D12: stranded `Calls` and delivery state; check 30 moving a live creator (check 9 blocks it) | None. Local: the updated T2b-2 addendum and `handoffs/ask-juval-check30-v1.md` (copy both before removing this worktree) |
| T2b-2 | 2026-12-06 | T2b-2 · pulse checks 24–29, check 5, `Behaviours` body (branch `feat/t2b-2-pulse-checks`) | Implemented checks 5 and 24–29, check 9 and 21 per T2-D12, and the `Behaviours` row's `Deliverable:` line. Decided check 21 skips a stranded callee (in Rich's queue). Fixed own bug before tests: a milestone's Kind excludes the next pulse's milestone. 227 tests pass; three mutations each caught. Plugin 0.5.0 | `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2c-2-plumb-config.md` |
| T2-prep | 2026-12-06 | T2-prep · sandbox readiness (branch `docs/t2-prep`; sandbox `chore/fleet-name`; squadra `docs/vertical-note`) | Part A done: sandbox PR #18 (`562d149`), squadra reinstalled `e89d938` → `396d2ef`, `init --check` OK (it writes `runner-skill.md` and `cleanup-skill.md` when missing; deleted). Part B: squadra PR #81 (`c9e9e29`); rebased twice after #80 and #82, note renamed N44 → N46 (#80 had taken N44–N45). Part C: terms checked (B.3), `/ask-eric` renamed the login `squadra-build-agent` → `agent-pr-author` and "identity" → "authoring account" (adopted). Account created, write collaborator, on the board. Token: the handoff's fine-grained spec conflicted with T2-D7; `/ask-juval` ×3 (T2-D7 governs → probe failed → org → trust domain per owner → GitHub App and host switching). Rich didn't adopt; T2-auth explores it | `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-auth-authoring-identity.md` |
| T2-auth | 2026-12-07 | T2-auth · authoring account and parallel hosts (branch `docs/t2-auth`) | Docs: an App's installation token can't reach a user-owned Projects v2 board; manifest registration works; up to 25 keys per App. Probe App `agent-pr-author-app` (id `6102375`): repo and issues pass, board read NOT_FOUND. Code read of squadra `9030cf3`: tick model unchanged; no atomic claim; two hosts on one fleet double-claim and relinquish or finalize each other's items. Rich ruled (A) (org) and (i′). `/ask-juval` (parallel hosts) and `/ask-eric` (terms: rehost, fleet lease, `end_claim`, `HeldBy`, trust domain in full), both adopted. Recording split to T2-auth-record (budget) | `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-auth-record.md` |
| T2-auth-record | 2026-12-07 | T2-auth-record · record T2-auth's rulings (branch `docs/t2-auth-record`; squadra `docs/n47-parallel-hosts`) | Rich ran `/ask-juval` (is Escalated charged? Reaped plus Escalated; the at-claim backstop is not an ending) and `/ask-eric` ("agent PR author"; `agent-pr-author-<bird>`, the org's App `agent-pr-author-wren`; `AttemptBudgetExhausted`). All adopted as written. T2-D13 (supersedes T2-D7's credential), T2-D14 (parallel hosts, T2's view). Open item closed. squadra: N47 and rows SQ12 (glossary, ADR-0007), SQ13 (credential, no fallback, env strip, adoption line), SQ14 (claim contract), SQ15 (`init --check` writes) | `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-org-move-and-app.md` |
| T2-org | 2026-12-08 | T2-org · org, move and App (branch `docs/t2-org`; sandbox `chore/org-board`) | Checks: Projects v2 boards don't move between owners (copy keeps fields, views, workflows; items re-added); a Free org has no rulesets on private repos (Team, $4/seat); `agent-pr-author-wren` free. Rich created `quiet-development` (`silent-development` was taken), Team with 1 seat (a pending invitation to `agent-pr-author` asked for 2; cancelled). Sandbox moved; board copied; sandbox PR #19. App registered (key under Credentials → Key pairs, not General), probes pass. Ruleset `26103470` active. Juval's test: (a) #20 BLOCKED, (b) #21 CLEAN. `/ask-juval`: keep 0, credential boundary, amend T2-D7, rewrite (b); not ruled | `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-org-2-finish.md` |
| T2-org-2 | 2026-12-09 | T2-org-2 · finish T2-org (branch `docs/t2-org-2`) | T2-D15 was already ruled. Rich's direct push to `main` was refused (GH013, both rulesets). The App closed #20 and #21 and deleted five branches (two test, three merged). Rich deleted the probe App and `t2-auth-app-key`, deleted `agent-pr-author` (retired, T2-D13 (6)) and closed the old board. T2-D7 step 5 done; (b1) is now a T2-r5 dependency | `/Users/richinman/Code/claude-skills/docs/t2-decomposition/handoffs/T2-audit-post-merge.md` |
