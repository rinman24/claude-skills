# Runbook: Install & verify the `git-workflow` Claude Code plugin

Goal: every Claude Code session follows the same git rules, with one master
copy in this repo.

## What the plugin does

```
plugins/git-workflow/
├── .claude-plugin/plugin.json
├── RULES.md                        # the master copy of the rules
├── hooks/hooks.json                # SessionStart: prints RULES.md into context
└── skills/git-workflow/SKILL.md    # start, rebase and open the pull request, clean up
```

The hook runs `cat` on `RULES.md` and nothing else. It needs `cat` on the
`PATH`, so macOS, Linux and dev containers work as they are.

## Step A: Install

On each machine or dev container:

```bash
claude plugin marketplace add rinman24/claude-skills      # skip if already added
claude plugin marketplace update claude-skills
claude plugin install git-workflow@claude-skills --scope user
```

User scope covers every project on that machine. Start a new session afterwards.

**Automatic updates** are off by default for this marketplace. To turn them on,
run `/plugin`, open the **Marketplaces** tab, select `claude-skills` and enable
auto-update.

**Cloud sessions** don't see plugins installed on a computer. Add the plugin to
your claude.ai account at <https://claude.ai/customize/plugins>, if your
organization allows it, then start a new session.

## Step B: Verify

1. `claude plugin list` shows `git-workflow@claude-skills` enabled.
2. In a new session, in any repo, ask "What are my git rules?" Expected: the
   four rules, the branch types and the commit rules, without Claude opening
   a file.
3. In a scratch repo with a remote, ask for a small fix. Expected: a `bug/`
   branch in its own worktree next to the repo, with `main` and the main folder
   unchanged.

## Changing the rules

Edit `RULES.md` and raise `version` in `plugin.json` in the same pull request.
Installed copies don't update until the version changes. Then update each
machine that doesn't have automatic updates on, and start a new session:

```bash
claude plugin marketplace update claude-skills
claude plugin update git-workflow@claude-skills
```

Keep `RULES.md` under 10,000 characters, because Claude Code shortens longer hook output.

To try an unmerged branch for one session:

```bash
claude --plugin-dir /path/to/claude-skills/plugins/git-workflow
```

## Projects that had their own copy

Delete the copy and leave a pointer to this plugin. Rules that only apply to
that project stay in its own `CLAUDE.md`.
