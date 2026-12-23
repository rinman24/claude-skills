# Git workflow

The user's standing rules for every change to a git repository, in every project:

1. Work on a feature branch, never directly on `main` (or whatever the default branch is called).
2. Give each branch its own worktree.
3. Reach `main` only through a pull request. Never push to `main`.
4. Leave the merge to the user, unless they ask for it.

Before the first edit in a repo, use the `git-workflow` skill to set up the branch and worktree. Reading and answering questions need neither. Subagents don't see these rules, so pass them on to any subagent that will change files.

## Branch names

Use `<type>/<short-description>`, such as `feat/ledger-alerts`. The type is the reason for the pull request:

| Type | Use it for |
| --- | --- |
| `feat/` | Something new |
| `bug/` | A fix |
| `docs/` | Documentation, notes and ideas |
| `refactor/` | Restructuring that doesn't change behavior |
| `test/` | Tests only |
| `chore/` | Upkeep, settings and dependencies |

If a change fits two types, use the one that is the main reason for it. If the reasons are unrelated, open two pull requests.

## Commits and history

- Start each commit subject and pull request title with a type, with an optional scope: `feat: add ledger alerts` or `refactor(config): split the loader`. The types match the branch types, except that a `bug/` branch uses `fix:`.
- Explain the change in the commit body when the subject doesn't say it all.
- Make each commit one complete change that can be understood, tested and reverted on its own. Tidy work-in-progress and checkpoint commits before the pull request.
- Rebase the branch onto the current `main` before it merges, then merge it with a merge commit. Don't squash or fast-forward.
- Rewrite history only on the change's own feature branch, never on `main` or on commits someone else pushed.

## When a repo differs

If a repo's own instructions set different branch names, commit messages or merge methods, use those there. Rules 1 to 4 still apply.
