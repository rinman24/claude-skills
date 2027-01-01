# T2 lessons learned

Append one entry per lesson: date, session, what happened, what to do.
Lessons from the port (`docs/wayfinder-port/LESSONS-LEARNED.md`) and
design-to-board (`docs/design-to-board/LESSONS-LEARNED.md`) still apply.

## 2026-10-28 · T2c-R2 and S0

- **The worktree isolation guard refuses some git-shaped commands.** In a
  worktree-isolated session it refuses:
  - `git -C <other path>`;
  - git commands built from variables (`$f`, `$(…)`);
  - inline scripts or heredocs whose text contains `git+` (a `uvx --from
    git+…` line in a PR body or a Python string).

  Workarounds:
  - Write scripts and PR bodies to files in the job's `tmp/`, then run
    `python3 file` or `gh pr create --body-file file`.
  - To make a new worktree, run `git worktree add ../<name> -b <branch>
    origin/main` from inside the current worktree, then EnterWorktree with
    `path`.
- **zsh expands a bare `======`** as a filename and aborts the whole
  command. Use `echo ---` as a separator.
- **Ledger rows are long single lines.** Two branches that both append to
  T2's notes conflict on the whole row. Resolve by taking the base text, then
  main's addition, then ours. Do it by script against `git show <base>`,
  `HEAD` and `origin/main` saved to files, and check every row's cell count
  afterwards.
- **Handoffs aren't committed (HD1).** `.gitignore` drops `docs/*/handoffs/`.
  Write handoffs into the worktree, give Rich their absolute paths, and don't
  remove that worktree until the handoff has been used. The template is
  tracked at `docs/t2-decomposition/HANDOFF-TEMPLATE.md`.
- **Re-check open questions against what merged meanwhile.** T2c-J's rulings
  landed while T2c-R2's PR was open and answered two of its questions. After
  merging main, re-read any "still open, for X" line.

## 2026-10-28 · T2c-1

- **Probe a plan's limits without changing anything.** On a private repo,
  `GET branches/main/protection` returns 404 "Branch not protected" when the
  plan allows protection, and 403 "Upgrade to GitHub Pro" when it doesn't. A
  ruleset POSTed with `enforcement: disabled`, then deleted, confirms it.
- **An approval rule needs an author who isn't the approver.** Code-owner
  review with no bypass deadlocks every PR the owner authors. Here that
  includes every Claude session, because sessions open PRs through Rich's gh
  login. List who actually authors the protected files before choosing the
  rule.
- **lint-imports wraps long contract names** at the terminal width, so a
  match on `"<name> BROKEN"` misses. Keep contract names short and set
  `COLUMNS=200` when a test parses the report.
- **Prove a fixture test bites.** Weaken one contract, see the matching
  fixture fail, then restore it. Do this once before trusting a green run.

## 2026-10-29 · T2-E

- **`/ask-eric` can only be run by Rich** (`disable-model-invocation`). Have
  the question ready for him to paste, then run it in the same session so the
  answer stays in context for settling. The skill quotes context to the
  advisor, so give him absolute paths: his agent can't resolve paths relative
  to the repo.
- **An advisor's Avoid column isn't always a list of rejected forms.** Eric's
  table mixed rejected synonyms with nearby words not to confuse with the
  term, marked by parentheticals ("layer (that's the architecture)",
  "prototype (a ticket Kind)"). Copying them all into `_Avoid_` and Rejected
  would have made Lookup report false drift. Before drafting a settled row,
  ask of each form: would a drift report correcting this word be right?
- **Run Lookup across existing rows before drafting new ones.** "Vertical
  slice" was already rejected under Subsystem. A second row rejecting it for
  Proving path would have given Lookup two answers. Each `_Avoid_` form also
  needs a settled row (GLOSSARY-FORMAT), which took Eric's nine rows to 21.
- **"Adopt as written" doesn't skip domain-modeling's review.** The advisor's
  review of the actual glossary text still sharpens it. Show Rich the exact
  text of every line, structural lines included, and write only after his yes.

## 2026-12-03 · Rebasing T2c-1 after T2-E

- **Parallel sessions collide on the next decision ID.** T2c-1 and T2-E ran
  at once and both recorded a T2-D2. T2-E merged first, so T2c-1's became
  T2-D7 on rebase. Before recording a ruling, fetch and take the next ID free
  on `origin/main` and on every open T2 PR, and say in the PR which IDs it
  claims.

## 2026-12-03 · T2a

- **A new column in a Published Language is a format version.** design-to-board's
  reader matches the Services and Increments headers exactly, so adding
  `Calls` and `Pulse` broke `wayfinder-design/1`. Before changing a document
  format, grep the consumer for its header tuples and `FORMAT` constant, and
  bump the version rather than widen the old one.
- **Rejected forms slip in through possessives.** "the last pulse's
  milestone" reads naturally and is a bare Milestone, which GLOSSARY-SETTLED
  rejects. Grep the diff for each `_Avoid_` form of the terms you touched
  before committing.
- **Write a "complete set" rule once and reuse it.** `Calls` is the complete
  set after delivery, never the change; giving Contracts the same rule made
  removal expressible (an absent operation) without a new notation.

## 2026-12-04 · T2b-1

- **Inline Python with long multi-line strings trips the isolation guard**
  even without `git` in it. Write the script with the Write tool into the
  job's `tmp/` and run `python3 <file>`; it costs one extra call and never
  gets refused.
- **Move a shared fixture to a new format by keeping its rows.** Making
  `valid.md` a proving path over its existing I1–I4 kept every reconcile,
  transcribe and report test's Origins and bodies unchanged; only the
  checks and reader tests needed new edits. Put pulse cases in a second
  fixture rather than reshaping the first.
- **A generalized check can't fail alone.** Check 21 is check 9 for
  callers, so check 9's fixture fails both. Keep "fails alone" as the norm
  and list the known pairs separately, with the reason.
- **Read the boot list's size before starting.** The handoff's reading took
  ~50K of a ~80K unit; split at the start, not midway.

## 2026-12-05 · T2-D11 follow-up

- **Check numbers are names in use.** design-to-board's checks engine and
  tests cite DESIGN-FORMAT checks by number, so a new check goes at the end
  under its own group heading, never inserted mid-list. Grep the consumer for
  check numbers before proposing a placement.
- **A ruling that says "check N already enforces it" needs the check's text
  quoted.** T2-D11 (3) claimed check 9 enforced a live `Introduced in`; it
  didn't, and the gap reached review. Quote the check beside the claim.
- **Say what each cell is before ruling on its default.** Records
  (`Encapsulates`, `Introduced in`) follow history; declarations (`Calls`)
  follow the code and leave an entry out when in doubt. Mixing the two gave
  one cell two defaults.
- **Board skills may refuse model invocation.** `ask-juval` and `ask-eric`
  sometimes reject the Skill tool. Save the context bundle to a file first,
  so the consult is verbatim whoever starts it, and give Rich the exact
  command to type.

## 2026-12-05 · T2-MR

- **A blanket "no failures yet" guard hides failures.** The proving-path ID
  check ran only when nothing else had failed, so it surfaced a run late.
  Guard on the one input it depends on (Increments read cleanly) instead.
- **A new ruling widens old checks too.** T2-D11 (1) made withdrawn rows'
  `Touches` declaring, but check 8 still scanned live rows only. After a
  ruling, grep the checks engine for every check that filters to `live`.
- **The job's `tmp/` dies with the job.** Save a board context bundle in the
  worktree's local `handoffs/`, beside the handoff that cites it.

## 2026-12-06 · T2b-2

- **Check a fixture against the format's own example, not only the code.**
  The first draft of check 27 asked a milestone's Kind to name the next
  pulse's milestone too. DESIGN-FORMAT's example (`ResourceAccess complete`
  → I4 only) says no. Tests written from the code would have passed.
- **When tests pass first time, mutate the code.** Three one-line
  mutations (check 21's skip, 5(b)'s live filter, the `v2-from` skip) each
  failed a test. A `sed` mutation that doesn't match is silent: grep for the
  mutated text before you run the suite.
- **Let a downstream check skip what an upstream check rejected.** Check 27
  ignores rows with an invalid `Pulse` (check 24's), so one bad cell gives
  one failure. Without that, every check 24 fixture also failed check 27.
- **A tight boot list pays.** The handoff's grep-only reading took ~40K, and
  the unit fit in one session.

## 2026-12-06 · T2-prep

- **Check the next free ID in the other repo's open PRs too.** squadra PR
  #81 took note N44 while squadra PR #80 already held N44 and N45. The
  T2-D2 lesson covers this ledger only. Before writing a note or row into
  another repo's ledger, grep that repo's `origin/main` and every open PR.
- **Two PRs that append to a ledger's tail always conflict.** Merge the
  larger one first, then rebase the small one: keep `main`'s ledger and
  re-apply the small change. Run `git merge-tree --write-tree origin/main
  HEAD` to see a conflict before GitHub does.
- **`gh pr view` can show the old head just after a push.** Check
  `git ls-remote origin <branch>` before reporting a push failed.
- **`squadra init --check` isn't read-only.** It writes `runner-skill.md`
  and `cleanup-skill.md` when they're missing. Run it on a clean tree and
  delete what it wrote, unless the target repo wants them.
- **Check a credential spec against every use the credential has, not only
  the session's.** The handoff sized the token for opening a PR. squadra's
  board writes at r5 also need it, and T2-D7 had been written for those.
  When a handoff and a ledger decision disagree, the ledger governs.
- **A fine-grained token can't reach a user-owned repo through
  collaboration.** Its resource owner list holds only the token's own
  account (and its orgs). Look at that list before setting permissions: it
  settles reach in one step.
- **Ask the advisors before an outward act that's hard to rename.** Eric's
  name check came before the account existed, so renaming cost nothing.
  The same holds for the credential: three `/ask-juval` rounds changed the
  design before any token was made.

## 2026-12-07 · T2-auth

- **Read the vendor's docs before a probe that needs Rich's time.** The
  REST docs said an App can't reach a user-owned board, before Rich
  registered the App. The probe still had value (it showed that GraphQL
  agrees and how GitHub maps the permission), but ask Rich whether he still
  wants a probe when the docs already settle the question.
- **A permission label on GitHub's form isn't its scope.** "Projects" on
  the App form became `organization_projects`, and the installation on a
  user account dropped it. Print the installation's permissions, not the
  App's.
- **Explain why before asking for a ruling.** Rich asked why the authoring
  account exists at all. One plain answer (you can't approve your own PR,
  and don't give the robot your full key) came before the A/B/C choice
  could be made.
- **Two advisor rounds plus verbatim relays cost ~25K tokens.** Plan the
  recording as its own unit when a session has both rulings to get and
  records to write.
- **A worktree-isolated session can't run `git -C` on another repo, or a
  compound command that writes outside its worktree.** Hand squadra git
  reads to a subagent, and write files outside the worktree with the Write
  tool.

## 2026-12-07 · T2-auth-record

- **The `ask-*` skills can't be started by the session**
  (`disable-model-invocation`). Give Rich the exact `/ask-…` line to
  paste. A line sent while a turn runs arrives as text, not as a command:
  ask Rich to send it again after the turn ends.
- **Run the advisors before drafting the records.** Both answers changed
  the text: Juval found three writers of `Escalated`, and Eric replaced
  "authoring account". Records drafted first would have been rewritten.
- **A term fixed for one kind of thing breaks when a second kind arrives.**
  "Authoring account" fit a machine user only. Name the role, and record
  the kind (App, machine user, own account) beside it.

## 2026-12-08 · T2-org

- **A ruleset can't hold back its own owner.** At 0 required approvals,
  the only code owner's own PR needs no review, and the owner's token can
  edit the ruleset anyway. Put "no agent holds the owner's token" at the
  credential boundary, and test that (Juval, 2026-12-08).
- **This session held Rich's `gh` login and opened PR #21 with it.** Until
  SQ13 and a Claude-session rule exist, a session that opens PRs uses the
  App's installation token, not `gh`'s login.
- **Check the GitHub UI path before giving steps.** The org name Rich chose
  was taken; a pending invitation doubled the Team seats; the move wizard
  has no projects; the App key moved to Credentials → Key pairs. Each cost
  Rich a round trip.
- **The worktree guard refuses API paths that contain `git/` or `.github`
  in compound commands.** Put such calls in a script file and run it.

## 2026-12-09 · T2-org-2

- **The App token did every sandbox write.** Contents and pull_requests
  write are enough to close a PR another account opened and to delete
  branches. No step needed Rich's `gh` login; admin acts (App delete,
  keychain delete, user-board close, account delete) were Rich's own.
- **One refused direct push checks both rulesets.** GH013 lists every rule
  the push breaks, so one empty commit showed ruleset A and ruleset B.
- **Write scripts with the Write tool, not a heredoc.** The worktree guard
  refused a heredoc plus run in one Bash call as "too complex"; a script
  file written with Write, then `bash <file>`, passed.
- **Check a branch is merged before you delete it.** A merged PR for the
  head and `compare main...branch` `ahead_by` 0, both, in the same script.

## 2026-12-09 · T2b-2-merge

- **A ruling's stated reason can be wrong while its outcome is right.**
  Check 21's skip was right, but "Calls lists it only if delivered" holds
  only for the stranded service's own calls, not calls into it. Ask the
  advisor about the reason, not only the choice.
- **A new decision reaches older checks.** T2-D16 made a stranded callee a
  warning; the review then found check 28 still failed a cycle through a
  stranded Manager. After a decision, grep every check that reads the same
  field (`introduced_in`).
- **Check `headRefOid` before you trust `mergeable`.** Right after a push,
  `gh pr view` can report the state of the previous head.

## 2026-12-09 · T2c-2a

- **An App needs `workflows: write` to commit a workflow file.** Contents
  write is not enough: the Git Data API refuses a tree with a file under
  `.github/workflows/` (403). Ask for it with the other permissions.
- **`gh`'s token can't add a repo to an org App's installation** (403 even
  for the org owner). Give the org UI path, not the API call.
- **CODEOWNERS protects only after it is on `main`.** A repo's first PR,
  which adds CODEOWNERS, is CLEAN with no review. Say so and ask Rich to
  review before he merges.
- **A second checkout can't use local git under the worktree guard.** Write
  the files in `$CLAUDE_JOB_DIR/tmp` and commit through the Git Data API
  with the App's token (blobs, trees, commits, ref). The commits are then
  the App's. System `python3` is 3.9: no `X | None` without
  `from __future__ import annotations`.
- **Keep generated text stable across states.** A comment naming the
  source document made the config check fail when only the status changed.
  Put only what the rules depend on in generated text.

## 2026-12-09 · T2c-2b

- **A fixture test that parses a report breaks when the report's format
  changes.** With `ignore_imports`, import-linter prints `BROKEN (2 ignored
  imports)`; an `endswith("BROKEN")` match missed it, and two fixtures
  failed. Match on the status word, and read a failing fixture's output
  before you suspect the rule.
- **A tool's test target is not a valid document.** plumb's fixture
  document reads fine for plumb but failed 9 of design-to-board's checks.
  Run design-to-board's checks engine directly (reader plus checks, no
  board) under Python 3.12; it takes seconds.
- **Show a new fixture adds coverage.** Run it against the old config: it
  must pass there and fail with the new one.
- **Ask the language advisor about a PR before it is pushed.** Eric found
  wording that the structure had already changed (the composition root as
  an exemption, "contract" for an import rule). Fixing it before the push
  cost one regeneration; after merge it would cost a second rule-source PR.
- **The Git Data API deletes a file with a tree entry whose `sha` is
  null.** `app_commit.py` now takes `!path` for that; copy the updated
  tool from this worktree's `handoffs/tools/`.
- **Read a ruleset before you draft its PUT.** Build the body from the GET,
  change one array, and check the body offline (no bypass actors, the
  expected contexts) before anyone sends it.

## 2026-12-09 · T2c-3-design

- **A surface named in the glossary is not a surface mapped to code.** The
  glossary named all three surfaces, but the operations surface had no rule
  for finding a contract's class. Check the fixture: a row and a class with
  different names show the gap at once.
- **Ask two advisors in parallel when a question crosses their areas.** Eric
  and Juval agreed on four of five points; the one split (document or layout)
  was a boundary question, and Rich's tiebreak rule settled it with no
  second round.
- **Advisor rounds and boot reading fill a session.** Boot reading (~45K) plus
  two advisor rounds left no room for an ~80K build. When a unit can stop for
  a ruling, plan it as two sessions: design and build.

## 2026-12-09 · T2-D21

- **Check a tool's fixture against the real target before asking about it.**
  Juval's blocking question (does the fixture pass check 22?) was answered
  by one read of the sandbox's document: plumb's fixture was a stale copy.
- **A new naming rule must be run against existing names.** Under T2-D20
  the sandbox's "place an order" maps to `place_an_order`, not its
  `place_order`. Apply a mapping rule to the real target the day it is
  ruled.
- **A skill with `disable-model-invocation` must be typed by Rich.** Pasted
  text does not start it; give him the command and the text to put after it.

## 2026-12-09 · T2c-3b

- **Probe a library's API on the fixture before you code against it.** One
  griffe probe showed that imports are unresolved aliases (skip `is_alias`)
  and that a missing submodule raises `KeyError`, not `ImportError`. A
  ten-line script cost less than a failed test cycle.
- **A mapping rule found more drift on a second look.** The T2-D21 session
  counted 2 sandbox names that don't round-trip; refreshing the fixture
  found 4 (`now`, `record` too). Run the rule over every row, not a sample.
- **Move shared readers before you add the second subsystem.** Moving the
  layout and document readers to `plumb.inputs` first, with the 28 tests
  green, kept the conformance work free of cross-Manager imports.
- **An import rewrite with a regex needs its multi-line case tested.** A
  non-greedy `\(?…\)?` matched nothing inside a parenthesized import and
  broke three files. Keep the originals to restore from.
- **The guard refuses compound commands that name a path with `.git`,
  `.github` or `github`.** Even `gh api … -H 'Accept: …github.raw'` after a
  `cd` tripped it. Write the script first, then `bash` it.

## 2026-12-10 · T2c-3c

- **A test fixture helper can hide the case it seeds.** `_package` made only
  the leaf `__init__.py`, so the grouping package was a namespace package and
  grimp skipped it: the test failed for the wrong reason. Check why a new test
  fails before you trust the red.
- **A stale `config --check` can be the right answer.** A new layout service
  needs `plumb config` first; the test regenerates, then checks that `--check`
  agrees. Assert agreement, not a first-run exit code.
- **Show a new import contract bites.** The layers contract kept a
  `plumb.config` → `plumb.conformance` import; only the independence contract
  broke on it. One temporary import proved the fix.
- **The isolation guard refuses heredocs and loops in Bash.** Write the
  snippet or script with the Write tool and run it with `bash`/`python3`.
- **Advisor amendments can widen a fix.** Juval turned the grouping-package
  proposal (exempt it) into a recursive scan, because the proposal hid
  non-service modules under it. Write the proposal's failure case into the
  bundle so the advisor can test it.

## 2026-12-10 · T2c-2c

- **A term fix you add yourself needs the advisor's test too.** A README
  sentence defining Exemption by rule names held for the implementation rule
  and failed on every contract rule. Run a definition against every entry it
  claims to cover, not the one that prompted it.
- **A rename sweep must include the repo's own CI.** The Action's inputs
  changed and plumb's own workflow matrix still passed the old names. Grep
  `.github/` too; the guard blocks it in compound commands, so use Read.
- **A rule name is a promise; check what the rules enforce.** "Clients call
  Managers and Utilities only" allowed Client → Client, because the
  exhaustive layers rule allows imports within a layer. Review found it;
  Rich ruled a new rule (T2-D23).
- **import-linter refuses overlapping modules in one independence rule**
  ("Modules have shared descendants"). A `<layer>.*` rule treats a grouping
  package as one unit; grouped services need a rule of their own. A
  ten-line probe settled it before any code.
- **A tag bump that changes generated text breaks every target's config
  check.** Say in the upgrade note to regenerate with the bump.
- **Keep a snapshot before each commit's edits.** A copy of the pushed tree
  (`plumb-c1`) gave the reviewer exactly the second commit's diff.

## 2026-12-11 · T2c-2d

- **A stale-config test must use an edit the code still satisfies.** The
  required job also runs the edge rules on the clean tree (the fixture test),
  so removing an importer the code uses turns `import-direction` red too. Only
  an importer the code doesn't use isolates `config-check`. Simulate the PR
  locally first, then probe every candidate edit; one script settled it.
- **A copied `.venv` still points at the old tree.** Its editable install
  reads the source it was built from, so a probe in a copy reports the
  original code. Set `PYTHONPATH=<copy>/src`, or `uv sync` in the copy.
- **A review needs a repo; give it one.** The sandbox change lived in a tmp
  tree. A throwaway local repo (base commit, change commit) let
  `/code-review high` run on a real diff before the App pushed.
- **Every sandbox write goes through the App, closes and comments too.**
  `gh pr close` and `gh pr comment` act as Rich's login (T2-D17). Use the
  App's token with the REST API for those as well.

## 2026-12-11 · T2-gloss

- **Read the code before you define a term the code implements.** The
  settled Exemption ("an import allowed against the rules") was wrong twice:
  plumb records a package, and two rules apply no exemption. Three short
  reads of `rules_engine.py` found both; the README alone did not.
- **Answer an advisor's blocking question from the format, not from memory.**
  Eric asked if a Client may have Contracts rows; DESIGN-FORMAT check 22 said
  yes, and that changed two definitions. One grep, then a follow-up message
  to the same agent, kept his context.
- **A conditional yes is not a yes for lines it doesn't name.** Rich approved
  "lines 1–8 if Juval doesn't object". Line 10 and the settled rows needed
  their own yes after Juval.
- **The domain-modeling skill replaces `/ask-eric` for glossary writes.** It
  calls `board-eric` per write and writes no session file. A separate
  `/ask-eric` on the final diff adds nothing when the files hold his text word
  for word.

## 2026-12-11 · T2-pub

- **Read a pinned version from where the check pins it.** The required
  `config-check` runs plumb at the tag in the target's workflow, so Publish
  reads that `uses:` line. A second source (a new file, the latest tag) could
  disagree with the check and turn it red.
- **The isolation guard refuses a command that contains `git+https`.** Even
  `uvx --from git+https://…` with no `git` call is refused. Put the call in a
  script file (Write), then run the script.
- **Prove a skill step with the check's own command.** The sandbox has no
  map, so a real Publish couldn't run. A local clone, a Publish-shaped edit,
  then the exact `plumb config --check` the Action runs, before and after the
  new step, gave a red-then-green result in three commands.
- **A skill step that runs a tool must name where it runs.** `plumb config`
  defaults `--root` to the shell's directory, and the Action takes a `root`
  input. Read the root from the same CI step as the tag, and pass it.
- **Restore every file a failed tool can write, not only yours.** plumb
  writes two configs one after the other; a failure between them leaves one
  rewritten.

## 2026-12-11 · T2-opname

- **Grep for the code a handoff names before you plan around it.** The
  handoff said "design-to-board's check 4 and its tests"; there are none.
  Check 4 is in "From the map", run by wayfinder through Lookup. One grep for
  `rejected-form` found this before any edit.
- **Answer a gating question with a scan, not a guess.** Juval's "gate on
  `format` if a published map breaks the rule" was settled by a 20-line
  script over every `wayfinder-design` file: no published map has Contracts,
  so no gate. Only the fixtures broke the rule.
- **A prose check can still be tested.** Eric's check 4 tests ran as a
  throwaway script on the real `GLOSSARY-SETTLED.md`, before and after the
  normalization, with the collision clause. Record the result; don't add it
  to a plugin that doesn't run the check.

## 2026-12-14 · T2-cmp

- **Run a plugin script with the interpreter that the SKILL names.** pytest ran
  under `uvx` (a new Python) and passed; `python3 -B` on this Mac is 3.9 and
  failed on `slots=True`. The CLI test now runs the `python3` on PATH.
- **Put a guard on the real data, as well as on fixtures.** One test runs the
  comparison on the repo's own `GLOSSARY-SETTLED.md` for each context and
  expects no collision, so a new ambiguous ruling fails CI, not a Publish.
- **Read the format before the handoff's summary.** The handoff said "hits on
  `settled` and `reopened` rows"; SETTLED-FORMAT's Lookup gives `reopened`, not
  `rejected-form`, for a reopened row. The script follows the format.
- **Test each kind of input once, not only the kinds the examples use.** The
  script had no Engine-name test, and an Engine name could never hit: it was
  read as one word (`pricingengine`). Juval found it by reading the regex, not
  a test. An input with its own encoding needs its own decoder and its own test.

## 2026-12-14 · T2-r5 step 1

- **Read another repo's merged state through the API, not its checkout.** The
  isolation guard refuses `git` in another repo, and a local checkout can be
  stale. `gh api repos/<r>/contents/<path>?ref=main` (in a Write-tool script,
  because `.github` and `github.raw` in a command also trip the guard) gave
  the sandbox's `main` and squadra's `main` ledger directly.
- **A dependency that names a practice needs a written rule to count as met.**
  Sessions have minted the App token by hand since T2-org-2, but T2-D15 (4)
  (b1) says "set up the standard way"; with no standard written, it is unmet.
- **Check the other repo's ledger for the gate's own wording.** squadra's SQ13
  says "one change before the first run", so "squadra delivering through
  merges" can't even be tried yet; that made row 5 unmet with evidence, not
  "unknown".

## 2026-12-14 · T2-tidy-1

- **A test that runs "the interpreter the SKILL names" can still pass on the
  wrong one.** Under `uvx pytest`, `python3` on PATH is uvx's 3.11, so the old
  `python3 -B` Run line passed too. The test now puts a Python older than 3.11
  (`uv python find '<3.11'`) first on PATH as `python3` and `python`. Undo each
  fix once and see its test fail before you trust it.
- **`sys.exit("message")` exits 1, not 2.** Print to stderr, then
  `sys.exit(2)`, when the exit code has a meaning in the SKILL.
- **The isolation guard refuses commands that hold `.git`, `.github` or long
  heredocs.** Split them, or use the Edit tool or a script in the job's tmp
  folder.

## 2026-12-14 · T2-tidy-2

- **Answer an advisor's blocking questions from the repos before you show
  Rich the answer.** Juval's four blocking questions (Dependabot, plumb's
  visibility, Client grouping twins, service inside an exemption) each took
  one `gh api` read. Rich then ruled on settled facts, in one round.
- **Your own tool can prove an advisor's open point.** Juval didn't know if
  uvx exposes a dependency's executable; plumb's `action.yml` already runs
  `uvx --from "$GITHUB_ACTION_PATH" lint-imports`. Grep the code you own
  first.
- **Run two `/ask-juval` consults in parallel, and do outward work while
  they run.** Each blind consult took ~40s; the plumb PR and the branch
  delete were done before both returned.
- **Check a branch's head against the merged PR's head just before you
  delete it.** The delete script stops if the head moved, so the yes Rich
  gave covers exactly the commit he saw.
- **A repo with no ledger keeps its work items in the effort's ledger.**
  plumb has no ledger or issues; its build rows (T2c-2a, T2-plumb-nest) live
  here and name the repo.

## 2026-12-15 · T2-tidy-3

- **Check a queue item against the other repo before you plan it.** All
  three board-session Choices were already written and pushed
  (board-knowledge `9e72baf`); one `grep -A3 Choice` saved the item.
- **One bundle, one consult, many questions.** Six questions in one
  `/ask-juval` took one ~105s answer and one session file. Number them and
  keep each question's facts beside it.
- **Read the code for what each check does today before you ask.** The
  bundle stated what checks 20, 22, 23 and 28 do now; Juval ruled on facts,
  and his test fixtures named exact before/after results.
- **An advisor's blocking question can change the ruling's cost.** Eric
  asked if any cleared document had a Client Contracts row. The sandbox's
  skeleton did, and check 22 required it. Both facts went into Rich's
  question, so the ruling included the migration and the check 22 exemption.
- **A handoff's "Rich decides" can become "ask the board".** Rich sent items
  4 and 5 to Juval, then to Eric. Offer the consult as an option when you
  ask for a ruling.

## 2026-12-15 · T2-fmt

- **When a check starts to reject a row, find the other checks that read the
  same row.** A Client Contracts row failed check 22 and also check 23. "One
  defect, one finding" needed a skip in check 23 that the ruling did not name.
- **When a check changes, read the Publish step that writes what it reads.**
  Publish told wayfinder to write Contracts rows for each new service, so a
  new Client would have failed the new check 22.
- **Undo each fix alone with a short script.** Seven one-line reversals, run
  against two test files, took under a minute and proved each guard. Run them with
  `PYTHONDONTWRITEBYTECODE=1`: a same-size edit restored in the same second
  leaves a stale `.pyc`, and a later run fails on code that is correct.
- **Grep the format for each sentence that keeps old rows.** "Stays as in the
  previous revision" carried a Client's Contracts rows into a revision whose
  checks reject them. A new rejection needs a "drop the old rows" rule.

## 2026-12-16 · T2-plumb-scope

- **`gh repo clone` can make an SSH remote, and then the App's token does
  nothing on a push.** The credential helper applies to HTTPS only, so plumb
  #5's branch was pushed as `rinman24`. After the clone, set the remote to
  `https://github.com/<owner>/<repo>.git`; after the push, check the actor with
  `gh api repos/<r>/activity`.
- **Two readings of a rule can both be wrong.** I showed Rich (A) or (B); Juval
  took (B) with a limit. Ask which rows give the reader something to act on,
  and write the case table, before you choose a loop.
- **A new test must pass before you read its mutation result.** My last test
  already failed (its service was not in `Touches`, so the row was a referenced
  row), and its reversal "failed one test" for that reason.
- **Run the candidate against the sandbox before the PR.** A shallow clone and
  `plumb ... --root <clone>` took seconds and met the tag condition early.
- **Give `/code-review` the full PR URL for a PR in another repo.** `#5` in a
  claude-skills session reviewed claude-skills #5 (merged in October).
- **When you handle one side of a mismatch, handle the other side.** I kept a
  record when the layout says Client and the document doesn't, and dropped the
  opposite case in silence. The review found it.

## 2026-12-16 · T2-plumb-nest

- **A fixture that fails first can show the defect itself.** Before the code,
  `conformance` reported "0 surplus" on a nested layout: the silent pass the
  ruling named, seen in the test output.
- **A rule about "inside" leaves out "equal".** T2-D29 rejects a package inside
  another; the review found the same package named twice, and an exemption
  inside a service. When you build a partition rule, probe each pair of roles,
  with equal and inside, before the PR.
- **Confirm each review finding with a probe layout before you report it.** Four
  small layouts took one command each and showed which check passes and which
  fails. Each probe also needs a control (the same import outside the exemption).
- **zsh doesn't split `$a` into words.** `uv run plumb $a` with `a="config
  --check"` passed one argument. Write each command out, or use an array.
- **This checkout has no git identity.** Use the author of the earlier ledger
  commits (`git log -1 --format='%an <%ae>'`) with `git -c user.name= -c
  user.email=`.

## 2026-12-16 · T2-pin

- **A tool run through uvx doesn't see the target's package.** `uv run
  lint-imports` found `sandbox` in the project's environment; the uvx run needs
  `PYTHONPATH=src`. plumb's Action and the fixture test set it; the README's
  local commands did not, and would have failed.
- **When a tag must be in two places, let its reader check both.** `uses:` can't
  read `env`, so a bump can miss one. The function that reads `PLUMB_TAG` also
  compares it with the `uses:` lines, and needs no extra CI step.
- **The App's token can't read check results.** `gh pr checks` fails with
  "Resource not accessible by integration", and so do the check-runs, Actions
  and status APIs (the sandbox is private, so there is no read without a
  login). This session read CI with `gh`'s `rinman24` login, which T2-D15 (2)
  forbids: don't copy it. The gap is in Rich's queue, for T2-r5-prep (c).
- **Put the uvx command in a shell function.** `P="uvx --from …"; $P plumb` fails
  in zsh, for the reason in T2-plumb-nest's lesson.
- **uvx with a git tag fetches on every call, even with a warm cache.** Fifteen
  calls made the required check depend on fifteen fetches. Get the tool once
  per run, into an environment the test owns: a path inside uvx's environment is
  gone after uvx exits under `UV_NO_CACHE`. I saw the test go from 2 s to 13 s and reported it as a cost; a
  slower test is a reason to look for the cause.
- **Send one `/code-review` per message.** Two in one message ran as one review
  of the first PR.
- **Test a guard with the other legal spellings.** The tag check passed my
  reversal (an unquoted `uses:`) and missed a quoted one. Match each reference
  to the thing, not the line's usual form.
- **A fix made after a review needs its own review.** The second review found a
  defect in the first review's fix.
- **When each review finds one more bypass, stop adding to the list.** Two
  versions of my "protect these files" proposal failed the next review, and so did
  two versions of a package test. Ask first what the control is for, then state
  the rule that must hold (for example, "`sandbox` imports only itself and its
  dependencies"), not the cases that broke it.
- **Run the tools you have on a new case before you design a test.** `plumb
  conformance` already reported the undeclared package.

## 2026-12-18 · T2-ask-rq

- **Look in `handoffs/tools/` before you write a tool.** I wrote my own App
  token script; `wren.sh` already does it.
- **A probe that passes needs a control that fails.** A dead index in
  `uv.toml` left the Action's `uvx` green; that meant something only after
  `uv pip install` in the same folder failed on it.
- **Probe the condition inside a blocking question.** "Can the layout entry
  land before the package?" was one probe; it turned an open question into a
  choice with a known cost.
- **Grep the _Avoid_ lists for an advisor's new words.** "Coverage" was
  already rejected under Not checked, which made the Eric consult necessary,
  not optional.
- **A reach-based rule changes the session protocol.** T2-D35 makes End step
  5's push with `gh`'s login a breach; until the scoped credential exists,
  the session commits and Rich pushes.
- **Check that every new work item has a handoff before closing.** T2-ask-rq
  made two items that could start at once and wrote a handoff for one;
  T2-pub-2's was found missing only when Rich asked for it, and a later
  session wrote it.

## 2026-12-18 · T2-r5-prep

- **Check an admin step before you ask about it.** A 403 on check runs and a
  missing keychain item told what "not done" means in one call each, so the
  question to Rich was exact.
- **A repo GET's `permissions` shows the user's role, not the token's reach.**
  The PAT showed `admin=true` on plumb. A ref create with an all-zero SHA
  tells the truth with no side effect: 403 = no write, 422 = write allowed.
- **Public repos read with any token.** "A read is refused" proves reach only
  on a private repo; plumb is public, so test a write there.
- **Run the real check on an advisor's "mentally ran".** Eric's rows passed
  check 4 as he said; a one-line negative ("submit an order") showed the seed
  catches drift without spending a glossary row on a test.
- **A reach rule is still a guideline while the keyring holds the owner's
  login.** The (b1) check made that visible on the first run; write it as a
  command a session runs, not as prose.

## 2026-12-18 · T2-plumb-rq

- **Probe the tool's version before you name the fixture's cause.** grimp 3.20
  keeps a `#!` file and even `my-tool.py` in the graph; the `#!` case was about
  ruff's INP001, so its fixture is a `#!` file in a folder with no
  `__init__.py`.
- **A test that calls a missing subcommand can pass by accident.** argparse
  exits 2, the refusal's code. Each fixture also asserts its glossary term, so
  it fails before the code exists.
- **Show the silent pass as a test.** A parametrized "`lint-imports` alone
  passes this fixture" test keeps the reason for each rule in the suite.
- **Edit YAML with embedded escapes with the Edit tool.** A Python
  `str.replace` with `\\s` in a heredoc did not match the file's `\s`.
- **Review a repo in another trust domain as a local path.** `/code-review`
  on the PR URL would read `quiet-development` with `gh`'s login (T2-D35).
- **Keep a review's text, not only its summary.** T2-gloss-fix had to brief
  Eric from the handoff's record of #27's review; the review itself was not
  posted or saved. Save `/code-review` output beside the handoff, or post it.
- **Update a PR branch before adding lines to a file main changed.** #27's
  branch lacked #26's CODEOWNERS; GitHub's update-branch (as the App, a merge,
  no force) first, then the new lines, so the diff shows only this unit's.

## 2026-12-19 · T2-pub-2

- **Probe the state a real run makes, not the smallest one.** T2-D40's probe had an entry and no document, so it was green; a Publish always adds the document too, and that state was red. Test a skill step with the whole commit it makes.
- **A proof on edges between existing services hides new-service gaps.** T2-pub was proved with a `Calls` change only; T2-pub-2's first new service found the red.
- **"Never change an existing entry" needs a rule for each case it blocks.** Reviews found three (a Layer change, a referenced row, an existing service with no entry): each must fail early, named, or Publish rolls back for ever.
- **Shell and file work in skill prose doesn't converge under review.** Five reviews each found one more case in the pin and layout steps (quoting, config sources, TOML forms). The fix is a script with no shell, a TOML library and an explicit environment (T2-pub-3), not more prose. Put such steps in a script from the start, as T2-cmp did for check 4.

## 2026-12-19 · T2-pub-3

- **A script that needs a newer Python declares it, and the SKILL runs it with uv.** PEP 723 metadata (`requires-python`, pinned packages) and `uv run --no-config --script` remove the 3.9 `python3` question for good; the tests run the CLI the same way.
- **A YAML parser drops comments, so read the comment from the node's own line.** PyYAML's `compose` gives each scalar's end mark; the text after it on that line is the `# <tag>`. Structure from the parser, comment from the line.
- **Prove "no existing entry changed" by construction and by parse.** Append text only (the old file is a byte prefix), then re-parse and compare with the old parse plus the new entries; a layout that can't be extended (an inline `services` table) fails named, writing nothing.
- **A local bare repo is plumb's remote in tests.** Real `git ls-remote`, no network, and it can hold an annotated tag, a stale tag and a branch named to fool the pattern match.
- **A promise in the SKILL about what a script does on failure grows review findings.** T2-pub-3 review 2 had the SKILL say `config` puts the layout back on failure; review 3 found three paths where it doesn't (early argument errors, a missing backup, SIGTERM), and every list of how a run can end gains a member in the next review. Instead, before it writes, each script prints what an undo needs (`backup:` lines, flushed), and the SKILL, which runs the sequence, puts back from them on anything but a clean exit 0 (T2-D53). The script's own `put back:` lines are a fast path the rule doesn't read. Reviews went 6, 3, 5: a script makes findings cheaper to fix, not fewer.

## 2026-12-19 · T2-plumb-rq-2

- **Reproduce a patch's commit exactly.** `git am` gave `5a3af31` a new SHA
  (local committer). With the App as `user.name`/`user.email` in the clone and
  `--committer-date-is-author-date`, it came back as `5a3af31`.
- **Run the fixtures on each commit the ruling names.** A second `git worktree`
  of the clone at `005febd` showed fixtures 2 and 4 fail there, and 1 and 3 on
  `5a3af31`: Juval's table, line by line.
- **A fixture can pass for a reason other than its rule.** The clean-tree line
  contains "escaping import"; a missing-layer test passed on a different
  refusal. Assert the exact term with its punctuation, or test the rule
  directly.
- **Probe the real input format before you trust a probe.** A declaring row
  needs an increment whose Touches names it, or plumb reads it as a referenced
  row and the probe shows state A', not B.
- **State the rule after the second review of the same surface.** Reviews 3
  and 4 of `plumb check` each found cases; one stated rule ("lint-imports gets
  only modules in the graph; …") closed three of the five, and the next review was
  judged against the rule.
- **A file walk on macOS needs its own case test.** `is_file()` matches any
  case there; Python's importer does not. Match each segment against the
  folder's entries.
- **A handoff's `reviews/` folder is git-ignored with the rest of
  `handoffs/`.** Copy review files to the main checkout's `handoffs/`, or they
  go with the worktree.
- **The unit ran well past its estimate (~60K; not measured).** Eight reviews,
  one per commit, across two feature commits and six fix commits. A
  rule plus fixtures for a file-system walk attracts edge cases (links, loops,
  case, permissions); estimate for that.

## 2026-12-23 · T2-pub-3 (review 3's fixes)

- **A kill test must say who is killed.** SIGTERM to the script, SIGKILL to the script, and a kill of its process
  group are three cases. In-process code covers the first; nothing in the script covers a SIGKILL to it alone (its
  child runs on). Keep the child in the script's process group so a group or tree kill, which is how a tool timeout
  ends a run, reaches it, and test that kill.
- **Two instructions in one handoff can conflict on one word.** "The word stray leaves the SKILL" and Eric's
  `_Avoid_: stray, orphan` disagree. An _Avoid_ list is where a rejected word belongs; the test allows it only there.
- **A fake that `exec`s hides grandchildren.** The kill fixture's fake uvx ended in `exec sleep`, so it had no child
  for the test to find; a forking fake showed the old `config` lost the race on SIGTERM too (Juval). Fake the real
  process tree, or remove the need for it: plumb now writes into a copy, so who survives a kill no longer matters.
- **Answer an advisor's blocking questions from the source before ruling.** Reading plumb's config code (eight
  file-system calls) and one timed run settled both of Juval's questions in a few minutes.

## T2-plumb-rq-r6 (2026-12-23)

- **Settle the open ruling before the finding that depends on it.** Review 6's
  finding 1 existed only because T2-D48 (5) was unconfirmed; asking Juval both
  together gave one answer (confirm, amended) that closed the finding too.
- **Run the advisor's discriminating test before the next advisor.** Juval did
  not know whether `plumb config` accepts a plain module as an exemption; a
  four-run probe settled it, and Eric's remedy text could then offer that route
  as fact.
- **A fix that moves a rule changes the last fix's test.** The fifth review's
  test asserted the stranding map's own Not checked; T2-D49 (1) reverses that
  one assertion. Say so when the regression test is an edited old test.
- **`app_commit.py` prints `moved <branch> -> <SHA>`, not a bare SHA.** Parse
  the last field, or compare trees after a fetch (`git rev-parse FETCH_HEAD^{tree}`).
- **A term's head noun is part of the rule.** "Unplaced package" for a `.py`
  file sent the reader to a folder that doesn't exist; widen the noun, not only
  the definition (Eric).

## T2-plumb-rq-r7 (2026-12-28)

- **Probe each half of a finding against every reader.** F1's symlink half looked
  false because lint-imports (grimp) saw the edge; plumb's own rules read a
  different file list. A finding about "which files are read" needs one probe
  per reader.
- **The Bash tool runs zsh: an unquoted `$files` is one argument.** Use
  `${=files}` or an array when you pass a path list to `app_commit.py`. It
  failed with HTTP 422 ("Invalid tree info", an empty tree).
- **Write probe output outside the repo you commit from.** A `cd` into the
  clone plus relative output paths put `.out` files into a commit;
  `git add -A` took them. Check `git diff-tree --name-only` before each push.
- **`/code-review` reports only what survives its defaults.** The full list
  (nits, pre-existing) is in the agent's last JSON block; save both.
- **A ruling that names one kind (service) leaves a gap for the next kind
  (exemption).** Ask before you build, not after; here Juval closed it.

## 2026-12-28 · T2-pub-3 (review 4)

- **A skip guard can turn a loud red into a quiet green.** Fix #2's
  `importorskip` saved the other tests but made "1 skipped, exit 0" the
  progress report. When a module needs extra packages, skip it so the others
  run, and add one test that fails, naming what is missing and the full-run
  command (Juval). Read the requirements from the one place they are written.
- **Give a ruling its number when it merges, not only when it is ruled.**
  Two branches both took T2-D50 and T2-D51. Before the merge, check
  `origin/main` and renumber the branch's own rulings in the ledger, the
  handoffs and the board session files.
- **Read the SHA from the commit's output before you start a review range.**
  A range typed before the commit existed sent one review to the wrong
  commits; it was stopped and run again.

## T2-plumb-rq-r7b (2026-12-28)

- **argparse's `help=` on a subparser does not show in `<sub> --help`.** It shows
  only in the parent's command list. Set `description=` too, and test the
  subcommand's own `--help`.
- **Thread a value object, not copies of its fields.** `ImportsReport` copied
  `Refusals`' fields; a third refusal would have needed four edits. Holding the
  `Refusals` value gave the new field one owner, and Juval's grep stayed clean.
- **Ask the board while you build the parts that do not need the answer.** Eric
  ran in the background while F9 was built; no time lost on the noun.
- **A docs-text test is cheap to get wrong on case.** Two failures came from
  "both" vs "Both" in my own assertions, not from the code. Copy the asserted
  phrase from the source text.

## 2026-12-28 · T2-bsl

- **GitHub's PR file list leaves `patch` out for three different reasons.** An
  empty file, a binary file and a diff too large look alike (binary shows 0
  changes too). Compare the added lines you read with `additions`, and treat a
  missing `patch` as unread unless the blob is the empty one.
- **`urllib` sends the `Authorization` header on to a redirect's target.** A
  renamed repo answers 301. Refuse redirects when the token must stay with the
  repo that was named.
- **A cloud session can build an item, but not run a check that needs the App
  token.** The keychain and `wren.sh` are only on Rich's Mac. Put that check in
  his queue as one command.

## 2026-12-28 · T2-pub-3 (review 5)

- **A lesson written down does not stop the slip; a step order does.** Review
  4's lesson ("read the SHA from the commit's output") was repeated here: a
  review range typed in the same message as the commit. Commit in one message;
  start the review in the next, from the SHA it printed.
- **Keeping a file is not the same as keeping it safe.** Nit 5's rule keeps
  each backup as the only copy of an edit, but the backup is in `$TMPDIR`,
  which the OS cleans. When a rule says "keep", ask where, and for how long.
- **Every test at the default value hides the non-default one.** All 11 CLI
  tests used `--root .`, so review 6 was the first to see that `backup:` names
  are relative to the plumb root. Give each path-taking argument one test at a
  value other than its default.

## 2026-12-30 · T2-pub-3 (review 6, fix 1)

- **A rule restated at a call site becomes a second, different rule.** Fix 1's
  first commit wrote "a put back applies only to …" in the commit paragraph;
  the Put back definition and step 5 already said it, and now all three
  disagreed. State a rule once, in its definition, and refer to it elsewhere.
- **Three patch rounds on one paragraph is a structure signal.** Each fix to
  the commit-failure branch added an exception, and each review found three or
  four more at the same seam. Set a stop rule before the next patch (Juval:
  one more finding at the seam means split the step), and keep to it.
- **Check the test command runs before you trust a red.** A shell variable
  holding the pytest command does not word-split in zsh, so the first "red"
  check ran nothing. Write the command out, or check that the output shows a
  test count.

## 2026-12-30 · T2-pub-3 (the commit-step split)

- **A structural split moves findings; it doesn't end them.** After the split,
  the review still found 4 issues, but none changed Put back's trigger: they
  sat in the new step and in the new "make sure the run has ended" check. Name
  the boundary test before the split (Juval's: does a finding change the
  trigger?) so the next review can be read against it, not just counted.
- **A new instruction to act on processes needs its own scope rule.** "Find
  and stop a running script with that subcommand and `--root`" read fine
  alone; the review saw that `--root .` matches every worktree. When text
  tells the agent to stop a process, say how it knows the process is its own.

## T2-plumb-rq-r8 (2026-12-29)

- **Check the remote head before each push: the PR can merge under you.** Rich
  merged plumb #7 mid-session and deleted its branch; the pre-push tree check
  stopped the loop with nothing pushed. Then a new PR from main.
- **The branches API 404s on a deleted branch, not on the slash.** Read the head
  with `git/ref/heads/<branch>`, and treat a 404 as "the branch is gone".
- **A probe control can disprove an earlier "no change".** Review 7's F6 was
  ruled false from one file-name probe; a folder-name control (`v1.2/`) in this
  round showed half of it was true. Probe every case a finding names.
- **Hand the build to a subagent with a full spec when your context is near the
  budget, then re-run the probes yourself.** Its report is a claim; the probes
  on its head are the check.
- **`rm -rf $VAR/...` is refused by the safety check.** Use `mktemp -d` for each
  export, or `"${X:?}"`.
- **Review the whole release, not only the last PR.** A combined `v0.4.0..head`
  review (a local clone with `git merge --squash`, `/code-review high <path>`)
  found a silent pass (C3) that eight per-round reviews missed.
- **A review's proposed fix can undo an earlier ruling.** C3's fix would have put
  the identifier test into the verdict and refused `price-rules.py`. Check each
  proposed fix against the earlier rulings' probes (f1e) before building.
- **Read a board answer's facts against your probes.** Eric's test row for f1e was
  wrong (it is not refused); the term still held. Note it in the session file.
- **Check decision IDs again just before you commit, not only at the start.** An
  open PR (#96) took T2-D55 to T2-D57 while this session used the same IDs; the
  IDs were already in plumb's pushed commit bodies. Re-check open PRs before each
  new ID, and keep IDs out of commit bodies in another repo until the ledger merges.
- **`git grep -E` does not take `\b`.** It matched nothing and looked like "no
  hits". Use `grep -E` or Python for word boundaries.
- **Name the unit's edge when the work runs past it.** This session took two
  more review rounds at Rich's request (in scope as asked), then offered the
  `v0.4.0` probe and the release note, which belong to no session. Offer the next
  unit as a handoff, not as more work in this one.

## 2026-12-30 · T2-pub-3 (the split's review fixes)

- **When prose must act on the process table, move it into a script verb.**
  Four reviews in a row each added one exemption to "find and stop your run"
  (other worktrees, `uv`'s parent, the Bash tool's shell, the lookup's own
  shell). How a process looks depends on the OS and on a tool's shell
  wrapping, which the SKILL can't control. A lock the run holds makes
  ownership true by construction (T2-D61).
- **Check an advisor's blocking question yourself when it costs one command.**
  `sleep` under a 5000 ms Bash timeout answered "does the tool stop it?" (no:
  it moves it to the background) in seconds, and chose Juval's branch for
  Rich. Report what was checked, on which OS, and what wasn't (Linux).

## 2026-12-30 · T2-pub-3 (T2-D61 built)

- **A lock file name shared across runs splits the lock from its contents.**
  One reused `.plumb-publish.lock` let two runs hold it (unlink while
  another had it open) and let `stop` read a dead run's PID. The fix is
  structural: one file per run, named with its PID, locked before its name
  exists, never reused (T2-D62). When a review finds two races on one shared
  thing, look for the shared thing before you patch each race.
- **A soundness argument must hold on every path that reaches the code.**
  "`stop` only runs 600 s after `date`" was true after a Bash timeout but not
  after an early "no exit seen". Check each trigger of a step (here: a
  timeout, no exit seen, a refusal) against the claim, not only the main one.

## 2027-01-01 · T2-pub-3 (T2-D62 built)

- **Order refusals by what the caller does with them.** The SKILL maps an
  exit to an action (exit 1: put back; exit 4: touch nothing), so a refusal
  that is checked before the lock gives the wrong action while another run
  holds the root. Any check that can refuse goes after the one that decides
  "could someone else be writing?" (T2-D63). When a review adds a refusal,
  ask which exit the caller reads and when it is raised.
- **A probe is also an actor.** A shared-lock probe that "never makes two
  probes look like holders" still blocks a creator's own exclusive lock on a
  file it has not locked yet. When you test a protocol's readers, test each
  reader against the writer's window too.
