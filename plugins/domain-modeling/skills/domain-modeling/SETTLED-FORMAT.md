# GLOSSARY-SETTLED.md Format

`GLOSSARY-SETTLED.md` is the settled record: one row per naming ruling, at the repo root, shared by every context. It answers one question deterministically, without a network or a tracker: has this naming question already been ruled on here?

It is separate from `GLOSSARY.md` because the two have opposite retention rules. The glossary gets pruned; rulings are permanent.

## Structure

```md
# Settled terms

Rulings domain-modeling must not reopen on its own initiative. Match Term or Rejected within the same Context, under the readings in SETTLED-FORMAT.md. Reopen only on explicit user instruction; a reopened row is superseded when the term is settled again. Never delete.

| Term | Rejected | Context | Ruling | Status | Settled | Ref |
|---|---|---|---|---|---|---|
| Order | Purchase, Transaction | Sales | Use Order for a customer's request to buy | settled | 2026-10-06 | gh:org/repo#123 |
| Site, Campus | | Generation | Not synonyms; a Campus groups Sites | settled | 2026-10-06 | session:2026-10-06 |
| Module | Unit | Generation | Use Module for a swappable battery block | reopened | 2026-09-01 | session:2026-09-01 |
```

The rows above are illustrative, not rulings. Copy the header line exactly when creating the file.

## Columns

- **Term**: the chosen term. A distinction ruling ("these are different things") lists every term it separates here, comma-separated, and leaves `Rejected` empty.
- **Rejected**: the forms ruled out in favour of `Term`, comma-separated. Mirrors `_Avoid_` in `GLOSSARY.md`, but survives pruning.
- **Context**: the bounded context, named as in its `GLOSSARY.md` heading (`# {Context Name}`). A single-context repo still fills it in.
- **Ruling**: one line a person can read. Not a definition and not rationale; the "term or spec?" test applies. Rationale lives behind `Ref`.
- **Status**: `settled`, `reopened`, `superseded` or `withdrawn`.
- **Settled**: the date the row was written, `YYYY-MM-DD`.
- **Ref**: an opaque `scheme:locator` pointing to where the argument happened: `gh:`, `scratch:`, `backlog:`, `session:`. Never follow it during a lookup. A caller such as wayfinder passes its own ticket ref; with no caller ref, use `session:<date>`.

## Readings

Two forms are the same form when any reading of one equals any reading of the other. Each form has three readings:

1. **Prose:** hyphens read as spaces, case ignored. `Wi-Fi` reads `wi fi`; `WiFi` reads `wifi`.
2. **Split:** a new word starts at a capital after a lowercase letter or digit, at the last capital of a run of capitals followed by a lowercase letter (`HTTPServer` is `http server`), but not before a plural `s` (`userIDs` is `user ids`), and at a digit after a letter (`ApiV2` is `api v 2`); then read as prose. `WiFi` reads `wi fi`; `GitHub` reads `git hub`.
3. **One capital:** each word (between spaces and hyphens) given a single leading capital and the rest lowercase, then split. `IPv4` reads `ipv 4`.

| Forms | Same form? | Matching reading |
|---|---|---|
| `Wi-Fi`, `WiFi` | yes | `wi fi` |
| `GitHub`, `Git hub` | yes | `git hub` |
| `GitHub`, `Github` | yes | `github` |
| `IPv4`, `ipv 4` | yes | `ipv 4` |
| `Wi-Fi`, `wifi` | no | — |

Sameness is checked pair by pair and does not chain: `WiFi` is the same form as `Wi-Fi` and as `wifi`, but those two are not the same form as each other. The readings are mechanical, so they miss a spelling with no capital or hyphen to split on; Eric's review of every Settle is where those are caught.

Apply these readings by hand; the forms are short. `settled_terms_check.py` (wayfinder) implements them, and its tests check every row of the table above. This section is the definition: where the two disagree, the script is wrong. A wayfinder test reads the table above by its three columns (the two forms, `yes` or `no`, the matching reading): keep them.

## Rules

- Rows are never deleted and never edited, except the `Status` cell, which only moves forward:
  - `settled` → `reopened` → `superseded`
  - `settled` or `reopened` → `withdrawn`
- The bloat threshold does not apply to this file, and pruning `GLOSSARY.md` never changes it.
- Git history on the file is the audit trail (who, when, which PR).
- Within one Context, among the `settled` and `reopened` rows, and under § Readings:
  - no two Terms are the same form, whether on one row or on two;
  - no Term is the same form as a Rejected form, on its own row or any other;
  - a Rejected form may appear on more than one row. A word used for several things is ruled out for each of them (Service decomposition rejects `Coverage` under both `Not checked` and `Unread file`).

  The record rules on words, not spellings. A Term fixes its own spelling, and a spelling variant is never a Rejected form.

## Operations

Three operations, all owned by domain-modeling. Grilling never calls them.

### `Settle(term, rejected, context, ruling, ref)` (command)

Called at the same moment `GLOSSARY.md` is written, after Eric reviews it.

Before appending, read every form of the proposed row under § Readings, against each other and against the live rows in this context, and hold the row to § Rules:

- A Rejected form that is the same form as the Term: drop it. The Term already fixes the spelling. If the variant is worth warning about, note it in the `GLOSSARY.md` entry ("written Wi-Fi").
- Two Terms of the row that are the same form, or a Term that is the same form as a live Rejected form or a live Term written differently: refuse. Either another ruling already covers the word, which the user must reopen first, or the two forms can't be told apart aloud, and the user should pick a Term that can be.

Then append a `settled` row. If a `reopened` row covers any of these forms in this context, flip that row to `superseded`. Re-settling the same ruling after a reopen still appends a new row with the new ref, so the reconfirmation is on record.

Settle never overrides a `settled` row. If one covers the form in this context, the user has to reopen it first.

### `Lookup(form, context)` (query, no writes)

Match `form` under § Readings against `Term` and `Rejected` on rows whose status is `settled` or `reopened`. `superseded` and `withdrawn` rows are history; Lookup ignores them. Return exactly one answer:

| Answer | When | What the skill does |
|---|---|---|
| `settled-term` | `form` is the single `Term` of a `settled` row in this context | Use it. Don't ask. |
| `rejected-form(→ term)` | `form` is in `Rejected` of one or more `settled` rows in this context; name every Term | Report drift ("Drift: code uses Purchase; settled as Order on …"; with two rows, "Drift: code uses Coverage; settled as Not checked (…) and Unread file (…)") and continue. Don't ask. |
| `distinct-from(other)` | `form` is one of several `Term`s of a `settled` distinction row in this context | Don't ask, and don't propose merging them. |
| `reopened` | the matching row in this context is `reopened` | The question is open: ask it, and don't enforce the old ruling. |
| `ruled-in(other context)` | no row in this context, but one in another | Information only. Mention it if it helps; don't enforce it here. |
| `unsettled` | no match | Ask the question if it matters. |

Drift reports never use the word "reopen".

### `Reopen(form, context, reason, ref)` (command, explicit user instruction only)

Run only when the user says to reopen or revisit a ruling. Flip the matching `settled` row to `reopened`; write no new ruling. Lookup returns `reopened` until a later Settle supersedes the row.

If the user says the concept has gone with no replacement (for example, the reference architecture changed), flip the row to `withdrawn` instead. Lookup then ignores it.

Put `reason` and `ref` in the announcement of the change; the row itself keeps its original `Settled` and `Ref`.
