# Claude-session credential rule

T2-D15 (2), as restated by T2-D35; T2-D15 (4) (b1). Home ruled by Rich on 2026-12-18
(Juval, `~/Code/board-knowledge/sessions/2026-12-18-juval-blind-spot-script-rule-homes.md`).
`~/.claude/CLAUDE.md` carries the invariant and points here.

## The invariant

No agent process holds a credential that can reach `quiet-development`, other than the App's
installation token (`agent-pr-author-wren`). Pushes to claude-skills use the claude-skills-only
credential. Never fall back to `gh`'s login: a fallback is the defect. On a 403, find the missing
permission and give it to Rich as an admin step (T2-D15 (5)).

## 1. The (b1) check: run it first

Before any push, PR or CI read, run these. Never print a token.

```bash
# quiet-development: must print agent-pr-author-wren[bot] as the last pusher you made
( source ~/Code/claude-skills/docs/t2-decomposition/handoffs/tools/wren.sh >/dev/null 2>&1
  gh api repos/quiet-development/squadra-sandbox/activity --jq '.[0].actor.login' )
# claude-skills: must print rinman24, and the sandbox read must be refused (404)
( export GH_TOKEN=$(security find-generic-password -s claude-skills-ledger-pat -a rinman24 -w)
  gh api user --jq .login; gh api repos/quiet-development/squadra-sandbox --jq .name )
# gh's login: must give nothing
env -u GH_TOKEN -u GITHUB_TOKEN gh api user --jq .login
```

Pass: the App, the scoped credential, and nothing for `gh`'s login. If the last line prints a
login, the rule is a guideline in this environment, not a directive (T2-D35 (3)): follow it, and
say so in your report.

Result on Rich's Mac, 2026-12-18: the first two pass; the third prints `rinman24` (keyring).

## 2. quiet-development (sandbox, plumb): the App

- Token: `source ~/Code/claude-skills/docs/t2-decomposition/handoffs/tools/wren.sh` exports
  `GH_TOKEN` as the installation token (valid about 1 hour). It is local, not in git; the key is
  keychain item `agent-pr-author-wren-key`. Source it in a subshell `( … )` so the token goes when
  the step ends.
- Commit as the App: `handoffs/tools/app_commit.py` (Git Data API). With `git`, use an HTTPS
  remote: an SSH remote pushes as Rich.
- Open PRs with `gh pr create -R <repo>` under that token. Rich approves code-owned paths.
- CI reads with the same token: `gh pr checks <n> -R <repo>` (App has Actions, Checks and Commit
  statuses read-only, T2-D35 (1)).
- Check the actor after a push: `gh api repos/<repo>/activity --jq '.[0].actor.login'`.

## 3. claude-skills: the scoped credential

- Keychain item `claude-skills-ledger-pat` (account `rinman24`): fine-grained PAT, claude-skills
  only, Contents and Pull requests read and write, 90-day expiry (T2-D35 (2)).
- Push and open the PR:

```bash
git -c credential.helper= \
    -c credential.helper='!f() { echo username=x-access-token; echo "password=$(security find-generic-password -s claude-skills-ledger-pat -a rinman24 -w)"; }; f' \
    push -u origin <branch>
( export GH_TOKEN=$(security find-generic-password -s claude-skills-ledger-pat -a rinman24 -w)
  gh pr create -R rinman24/claude-skills --head <branch> … )
```

- Tested 2026-12-18: push to claude-skills allowed; sandbox read and GET of ruleset `26103469`
  refused (404); a write to plumb refused (403). plumb is public, so anyone can read it.
- If the item is missing or expired: commit, and Rich pushes from his own shell.

## 4. Where it is not yet a directive

- Rich's Mac: `gh`'s login is in the keyring, and a session runs as the same user.
- Billet berths (cloud VMs): `~/.claude/CLAUDE.md`, `wren.sh` and the keychain are not there.
  Provision them into the berth image, or build a berth with no `gh` login (Rich's queue).
