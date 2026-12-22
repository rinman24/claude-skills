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

If a repo's own instructions require different branch names, use those there. Rules 1 to 4 still apply.
