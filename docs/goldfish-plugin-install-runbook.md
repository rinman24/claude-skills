# Runbook: Install & verify the `goldfish` Claude Code plugin

Goal: review any pull request, and any plan before it is built, with small
reviewers that start fresh, and stop the loop on a rule instead of by feel.

## What the plugin does

```
plugins/goldfish/
├── .claude-plugin/plugin.json
├── LICENSE                          # Apache 2.0 (four reviewers are adapted from Google's)
├── agents/
│   ├── plan-match.md                # delivers the plan, and nothing extra?
│   ├── architecture.md              # keeps the approved services and layers?
│   ├── vocabulary.md                # settled terms, with no rejected forms?
│   ├── zoom-out.md                  # too complicated, or already exists?
│   ├── codebase-details.md          # is what it says about the code true?
│   ├── comprehension.md             # can a newcomer understand it?
│   └── implementation-readiness.md  # which design decisions are left open?
├── scripts/
│   ├── rejected_forms_in_diff.py    # finds rejected forms in added lines, code names too
│   └── settled_terms_check.py       # symlink to wayfinder's: one reader for the settled file
├── tests/                           # pytest
└── skills/
    ├── goldfish-pr/SKILL.md         # collect, review, sort, fix, repeat
    └── goldfish-plan/SKILL.md       # the same for a plan, before it is built
```

The agents can only read and search files. Bugs is the built-in
`/code-review`. Reports are saved in `.goldfish/` in the checkout, which the
skill hides from git through the local exclude file, never `.gitignore`.
Removing a worktree deletes its reports.

## Step A: Install

On each machine or dev container:

```bash
claude plugin marketplace update claude-skills
claude plugin install goldfish@claude-skills --scope user
```

The install copies the file the symlink points at, not the link (tested 2026-12-30, from
a path and from GitHub). Check it loads; this prints the usage line, and `Can't load
settled_terms_check.py` means the copy is missing:

```bash
python3 -B ~/.claude/plugins/cache/claude-skills/goldfish/*/scripts/rejected_forms_in_diff.py --help | head -1
```

Don't add `-I`: it drops the script's own folder from Python's path, so the import fails
even when the copy is there.

Start a new session afterwards. It needs `python3`, and `gh` signed in the way the repo
allows, and uses `board-juval` if that agent is installed.

To try an unmerged branch for one session:

```bash
claude --plugin-dir /path/to/claude-skills/plugins/goldfish
```

## Step B: Verify

1. `claude plugin list` shows `goldfish@claude-skills` enabled, and `/agents`
   lists `goldfish:plan-match`, `goldfish:architecture`, `goldfish:vocabulary`,
   `goldfish:zoom-out`, `goldfish:codebase-details`, `goldfish:comprehension`
   and `goldfish:implementation-readiness`.
2. In the worktree of an open pull request, run
   `/goldfish-pr <number> --report-only`. Expected: one table of findings with a
   group and a reason for each, a line saying which goldfish ran, and no
   changes to tracked files.
3. Run it on a pull request with no plan. Expected: it asks once, then reports
   Plan match as `not run`.

4. In a repo whose base branch has a `GLOSSARY-SETTLED.md`, that run also leaves
   `settled.md` and `terms.md` beside the reports, and the Vocabulary report accounts for each word in it.

5. On a Wayfinder map whose tickets are all closed, run `/wayfinder draft <map>`
   and then `/goldfish-plan <map> --report-only`. Expected: one table of findings
   from up to five goldfish and Juval, and no changes to tracked files. Without
   the `board-juval` agent it says that the architecture wasn't reviewed.

## Use

- Run it in the session that built the change, or one that has read the
  project's ledger. That session is the elephant that sorts the findings.
- `/goldfish-pr 98` runs the loop. Add `--plan <file or issue>` when the pull
  request has no board item.
- `/goldfish-plan billing` reviews the design draft of the map `billing`. It also
  takes a GitHub issue or a file. Run it before Publish, because published rows
  are frozen.
- Neither works with Azure DevOps yet.

## Changing it

Raise `version` in `plugin.json` in the same pull request, or installed copies
don't update. `settled_terms_check.py` is wayfinder's: the wayfinder runbook's
"Changing the shared script" says what a change to it needs. Run the tests with
`uvx pytest` at the repo root, which runs every plugin's. After changing a reviewer, run it on one change with planted
defects and one clean change. A reviewer that finds something in the clean one
is as wrong as one that misses a defect.
