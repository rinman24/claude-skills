# claude-skills

A personal [Claude Code plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces)
for distributing my own skills across repos, dev containers, and VMs from a
single source of truth.

A "marketplace" here is just this git repo plus a catalog file
(`.claude-plugin/marketplace.json`) — there is no separate hosted service.

## Install

Inside any Claude Code session (replace `rinman24/claude-skills`):

```
/plugin marketplace add rinman24/claude-skills
/plugin install local-backlog@claude-skills
```

Or from the command line:

```
claude plugin marketplace add rinman24/claude-skills
claude plugin install local-backlog@claude-skills --scope user
```

### Scope

- `--scope user` — available to you across all projects in this Claude Code
  install (recommended for a personal dev container).
- `--scope project` — committed for all collaborators on a repo.
- `--scope local` — just you, just this repo.

CLI flags change; confirm with `claude plugin install --help` if `--scope` is
not accepted.

### Verify

```
claude plugin validate .            # validate the whole marketplace
/plugin                             # confirm the plugin is listed and enabled
```

Update after editing: push to the repo, then
`claude plugin marketplace update claude-skills` in each environment.

## Plugins

### local-backlog

Sets up a personal, git-excluded backlog in the current repo. Invoke
`/local-backlog` once per repo and it will:

- create `BACKLOG.local.md` at the repo root (dated items, `(P1)`/`(P2)`/`(P3)`
  priorities, `## Open` / `## Done`), with the "promote real work to …" line
  pointed at the repo's tracker (Azure DevOps / GitHub / GitLab, auto-detected
  from the `origin` remote);
- write a `## Local backlog` section into `CLAUDE.local.md` so future sessions
  keep announcing changes, dating items, and sorting by priority — the part a
  one-shot skill can't do on its own;
- add `/BACKLOG.local.md` and `/CLAUDE.local.md` to `.git/info/exclude` (the
  *local* exclude — never the shared, tracked `.gitignore`).

It is idempotent and never overwrites an existing backlog. It has no hooks and
only reads/writes files. See
[docs/local-backlog-plugin-install-runbook.md](docs/local-backlog-plugin-install-runbook.md).

### grilling

A relentless interview that stress-tests a plan, decision, or idea before
anyone acts on it. Type `/grilling`, or Claude reaches for it on its own when
you ask to be grilled. It:

- maps the subject as a design tree and asks it in rounds: each round is every
  question whose prerequisites are settled, numbered, each with a short "why
  now" and a recommended answer you can accept by number;
- lets you ask what a question means instead of answering it, and re-explains
  it with a concrete example;
- looks facts up itself (read-only sub-agents) and puts only decisions to you;
- ends with a numbered decision summary and waits for your confirmation.

It never writes code or edits files, during the session or after it; building
is a separate step you start. Install with
`claude plugin install grilling@claude-skills --scope user`. See
[docs/grilling-plugin-install-runbook.md](docs/grilling-plugin-install-runbook.md).

Adapted from `grilling` in [mattpocock/skills](https://github.com/mattpocock/skills)
(commit `6fd9479`), MIT, Copyright (c) 2026 Matt Pocock; the upstream license is
in [plugins/grilling/LICENSE](plugins/grilling/LICENSE). Changes from upstream:
shorter questions with a "why now" line, recommendations that answer the
question as worded, a clarification path, a scope-split prompt for oversized
rounds, a decision summary at the gate, and a hard no-code rule.

### domain-modeling

Builds and sharpens a repo's domain language while you design. Type
`/domain-modeling`, or Claude loads it when terminology, `GLOSSARY.md` or a
naming question comes up. It:

- challenges terms that conflict with `GLOSSARY.md`, sharpens fuzzy ones,
  stress-tests boundaries with scenarios, and checks claims against the code;
- writes each term to `GLOSSARY.md` the moment it is settled and announces the
  write at the top of the next round, so you review every one;
- records each ruling in `GLOSSARY-SETTLED.md` (never pruned, never deleted),
  looks it up before asking any naming question, reports drift from it without
  reopening it, and reopens a ruling only when you say so;
- guards against bloat: a "term or spec?" test on every write, and a proposed
  pruning pass past about 40 terms or 150 lines;
- bootstraps a glossary for an existing codebase one module at a time, with
  read-only extractor sub-agents and your review of each slice;
- hands ADR-worthy decisions to the `adr` skill if it is installed.

Every glossary write, settlement and pruning pass is reviewed first by Eric
Evans via the `board-eric` agent from Rich's board of advisors. Where
`board-eric` isn't available, the skill still challenges and looks things up,
but writes nothing. Install with
`claude plugin install domain-modeling@claude-skills --scope user`. See
[docs/domain-modeling-plugin-install-runbook.md](docs/domain-modeling-plugin-install-runbook.md).

Adapted from `domain-modeling` in
[mattpocock/skills](https://github.com/mattpocock/skills) (commit `6fd9479`),
MIT, Copyright (c) 2026 Matt Pocock; the upstream license is in
[plugins/domain-modeling/LICENSE](plugins/domain-modeling/LICENSE). Changes from
upstream: the settled-term record and its operations, Eric's review of every
write, write announcements, the bloat guard, the brownfield bootstrap, and ADRs
moved out to a separate `adr` plugin.

### adr

Records architecture decisions, sparingly. Type `/adr`, or Claude loads it when
you ask to record a decision or when `domain-modeling` hands one over. It:

- writes an ADR only when the decision clears all three gates: hard to reverse,
  surprising without context, and the result of a real trade-off; when one
  fails it writes nothing and says which gate failed and why;
- follows the repo's existing ADR convention (location, numbering, template,
  status vocabulary, index file) when it finds one, and otherwise writes a
  one-paragraph `docs/adr/NNNN-slug.md`;
- writes straight away when you asked for the ADR, but only offers it when
  another skill or Claude itself raised it.

Install with `claude plugin install adr@claude-skills --scope user`. See
[docs/adr-plugin-install-runbook.md](docs/adr-plugin-install-runbook.md).

Adapted from `ADR-FORMAT.md` in `domain-modeling` in
[mattpocock/skills](https://github.com/mattpocock/skills) (commit `6fd9479`),
MIT, Copyright (c) 2026 Matt Pocock; the upstream license is in
[plugins/adr/LICENSE](plugins/adr/LICENSE). Changes from upstream: a separate
skill (upstream issue #557), detection of the repo's own ADR convention, a
named-gate refusal, and offer-before-write when the user didn't ask.

### prototype

Builds a throwaway prototype to settle one design question that talking can't.
Type `/prototype`, or Claude loads it when you ask to prototype or try variants
of something undecided. It:

- checks first that there is an open question, and stops on a settled design
  or a whole-app demo;
- for "does this logic feel right?", builds one double-clickable HTML file:
  a pure state model, a labelled state panel, free-play buttons and guided
  walkthrough tabs (competing models on tabs when the question names them);
- for "what should this look like?", builds 3–5 structurally different
  variants switched by `?variant=` and a floating bar: on an existing page, on
  a throwaway route, or in one self-contained HTML file when there's no app;
- hands it over and waits: the verdict is always yours, even when it runs
  headless or another skill asked it to resolve the question;
- after your verdict, records it, offers to keep the prototype on a
  never-merged `prototype/<name>` branch, and stops. It never folds the
  result into the real code.

Install with `claude plugin install prototype@claude-skills --scope user`. See
[docs/prototype-plugin-install-runbook.md](docs/prototype-plugin-install-runbook.md).

Adapted from `prototype` in [mattpocock/skills](https://github.com/mattpocock/skills)
(commit `6fd9479`), MIT, Copyright (c) 2026 Matt Pocock; the upstream license is
in [plugins/prototype/LICENSE](plugins/prototype/LICENSE). Changes from upstream:
the user gives every verdict (fixing upstream's known "agent picked the variant
itself" defect), no folding into the real code after the verdict, a question
check that turns away settled designs and whole-app demos, competing logic
models, a UI sub-shape for repos with no app, and a branch kept only on the
user's yes.

### wayfinder

Charts the way to one destination that is too big for a single session and
whose route is still foggy. Type `/wayfinder` (Claude won't load it on its
own). It:

- keeps a committed **map** under `.scratch/wayfinder/<map>/`: `map.md`
  (Destination, Increments, Decisions so far, Fog) plus one file per ticket;
- runs one operation per call: **Begin** (name the destination, survey the
  frontier, write the map and its first tickets), **Resolve** (one ticket per
  session, by its kind: grilling with `grilling` + `domain-modeling`, research
  by a read-only subagent, prototype through `prototype` with the user giving
  the verdict, or an errand as a checklist), **Revise** (only on your instruction),
  **Draft** (optional: writes the design document beside the map, so it can be
  reviewed before its rows are frozen), and **Publish** (checks, then writes
  `docs/design/<map>.md`);
- keeps the map small: every decision ticket unblocks a named increment, more
  than about 6 increments means a split per subsystem, and no increment
  changes more than 2 services;
- writes only the map, its design draft and the design document itself (`domain-modeling` and
  `prototype` write their own files). It never builds and never
  touches squadra's board; `design-to-board` transcribes a
  cleared design document.

Needs the `grilling`, `domain-modeling` and `prototype` plugins; `board-juval` is an
optional consult. Install with
`claude plugin install wayfinder@claude-skills --scope user`. See
[docs/wayfinder-plugin-install-runbook.md](docs/wayfinder-plugin-install-runbook.md).

Adapted from `wayfinder` in
[mattpocock/skills](https://github.com/mattpocock/skills) (commit `f3fc563`),
MIT, Copyright (c) 2026 Matt Pocock; the upstream license is in
[plugins/wayfinder/LICENSE](plugins/wayfinder/LICENSE). Changes from upstream:
a local committed map instead of an issue tracker, no Notes override (it never
builds), a design document of increments as the output, Revise, Draft and Publish
operations, over-charting rules, errands in place of tasks, the user always
picks a prototype variant, and strictly one ticket in progress per map.

### git-workflow

One set of git rules for every repo, so no project needs its own copy. It:

- loads [the rules](plugins/git-workflow/RULES.md) at the start of every
  session with a hook that only prints that file: work on a feature branch in
  its own worktree, name it `<type>/<short-description>`, reach `main` only
  through a pull request, and leave the merge to the user. It also covers
  typed commit messages, and rebasing before a merge commit instead of
  squashing;
- adds `/git-workflow`, which Claude also loads on its own before the first
  edit in a repo. It creates the branch and worktree, rebases and opens the
  pull request, and cleans up once the pull request has merged.

The rules are instructions to Claude, not enforcement; use branch protection
to block pushes to `main`. Install with
`claude plugin install git-workflow@claude-skills --scope user`. See
[docs/git-workflow-plugin-install-runbook.md](docs/git-workflow-plugin-install-runbook.md).

### goldfish

Reviews a pull request, or a plan before anyone builds from it, with small
reviewers that each start fresh and answer one question. Type
`/goldfish-pr <PR>` or `/goldfish-plan <map, issue or file>` (Claude won't load
either on its own), in the session that knows the project.

`/goldfish-pr`:

- finds the plan behind the pull request: from the branch to the board item, to
  the item's `Origin`, to the design document on the base branch;
- starts up to seven **goldfish**: Bugs (the built-in `/code-review high`), Plan
  match (does it deliver the plan, and nothing extra?), Architecture (does it
  keep the approved services and layers, beyond what plumb's import checks
  see?), Vocabulary (does it use the settled terms, with no rejected forms?),
  Zoom out (is it too complicated, or does it already exist?) and, when the
  change touches documents, Codebase details and Comprehension;
- sorts every finding as Already decided, Fix now, Later or Your call, using the
  repo's ledgers and ADRs and an admission rule;
- fixes what qualifies and repeats with new goldfish on the changes, until a
  round is clean or after three rounds. `--report-only` stops after one sort.

`/goldfish-plan` reads a Wayfinder design draft, a GitHub issue or a file, and:

- starts Codebase details (is what it says about the code true?), Comprehension
  (can a newcomer understand it?), Implementation readiness (which design
  decisions does it leave open?), Zoom out and Vocabulary;
- takes a plan that creates or changes a service to `board-juval`, the full
  architecture advisor;
- corrects only what needs no new decision. An open question goes to you, and in
  a map it becomes a ticket; it never publishes or touches a board.

Neither merges or publishes, and a goldfish that couldn't run is reported as `not run`,
never as clean. On a pull request `board-juval` is an optional consult, when the
design itself is in doubt. In both, a new term goes to Eric through domain-modeling. Install with
`claude plugin install goldfish@claude-skills --scope user`. See
[docs/goldfish-plugin-install-runbook.md](docs/goldfish-plugin-install-runbook.md).

The method, and the Zoom out, Codebase details, Comprehension and
Implementation readiness reviewers, are adapted from
[google/elephant-goldfish-model](https://github.com/google/elephant-goldfish-model)
(commit `b60338c`), Apache License 2.0; the license is in
[plugins/goldfish/LICENSE](plugins/goldfish/LICENSE). Changes from upstream: it
reviews code changes as well as plans, asks only for design decisions and not
for step-by-step instructions, adds the Plan match,
Architecture and Vocabulary reviewers, sorts findings against past decisions, and stops after
one clean round or three rounds in all.
