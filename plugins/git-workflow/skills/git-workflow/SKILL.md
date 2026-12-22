---
name: git-workflow
description: Set up a typed feature branch in its own worktree, open the pull request, and clean up after the merge. Use before the first edit in any git repo, when work is ready to commit, push or become a pull request, and when a pull request has merged and its branch and worktree can go.
argument-hint: What is the change? Or "clean up"
---

# git-workflow

The rules and the branch types are in [RULES.md](../../RULES.md). They normally load when the session starts. If they aren't in your context, read that file first.

Go to the step that matches where the work is.

## 1. Start

See where you are:

```sh
git status --short --branch
git worktree list
git remote -v
git symbolic-ref --short refs/remotes/origin/HEAD   # the default branch
```

If the last command fails, run `git remote set-head origin --auto` and try again. The commands below use `main`; substitute the real default branch.

- **Already in a separate worktree, on a branch for this change:** keep using it. If the branch name doesn't follow the rules and hasn't been pushed, rename it with `git branch -m <type>/<short-description>`.
- **No `origin`, or no commits yet:** there is nothing to branch from or open a pull request against. Ask the user how to proceed.
- **Otherwise:** create the branch and worktree from the repo's main folder. Name the folder after the repo and the change:

```sh
git fetch origin
git worktree add --no-track -b feat/ledger-alerts ../<repo>-ledger-alerts origin/main
```

`--no-track` stops a plain `git push` from being aimed at `main`.

Make every edit in the new folder, and use its full path so that nothing lands in the main folder by mistake. Files that git ignores, such as `.env` and installed dependencies, aren't there: install dependencies again, and ask before copying a file that holds secrets.

Leave uncommitted changes in the main folder alone, because they may be the user's. If you made them for this change, move only those files across.

## 2. Open the pull request

When the change is finished and its checks pass:

1. Read `git status` and the full diff. Stage files by name, and leave out anything unrelated or secret.
2. Commit, then push the branch by name: `git push -u origin feat/ledger-alerts`.
3. Open a pull request into the default branch (`gh pr create`, or whatever the session has for the repo's host). Follow the repo's pull request template if there is one. Say what changed, why, and what you tested.
4. Give the user the link and stop. Don't merge, and don't turn on auto-merge.

The user's rules already ask for the pull request, so don't ask again before opening it, unless they said to wait. Put later fixes on the same branch.

If the push is refused, report the error. Never push to `main` instead.

## 3. Clean up after the merge

First confirm that the pull request was merged, not only closed, and that nothing is left behind:

```sh
gh pr view feat/ledger-alerts --json state,headRefOid
git rev-parse feat/ledger-alerts
git -C ../<repo>-ledger-alerts status --short
```

Go on only if the state is `MERGED`, the two commit ids match, and the last command prints nothing. Otherwise tell the user what is left. Then, from the main folder:

```sh
git worktree remove ../<repo>-ledger-alerts
git fetch origin
git branch -d feat/ledger-alerts
```

`git branch -d` can refuse when the local `main` is behind, or after a squash or rebase merge. The check above has already shown that the work is merged, so use `git branch -D` for that branch. Never use `--force` on `git worktree remove`.
