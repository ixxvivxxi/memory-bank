---
name: mb-autopilot
description: "Autonomous backlog runner: drives a batch of items through VAN→ARCHIVE unattended, skipping and flagging items that genuinely need the user's decision."
---

# AUTOPILOT — Autonomous Backlog Runner

Drives one or more items from the adapter's backlog files (`memory-bank/backlog.md` or a split `memory-bank/backlog/*.md` layout) through the full `mb-van → mb-plan → mb-creative → mb-build → mb-reflect → mb-archive` lifecycle **without stopping to ask the user anything**, using the Autonomous Decision Rule in place of every "ask the user" instruction those skills normally contain.

**Read `memory-bank/workflow.md` first** — the adapter supplies memory filenames, check commands, queue schemes and the policies that decide what must be skipped. The runtime contract lives in [mb-van](../mb-van/SKILL.md) § Runtime contract.

**Use this when:** the user wants a batch of backlog items worked through end-to-end with no supervision.

**Not for:** a single task the user wants to watch or steer (use `mb-van` normally) — Autopilot's whole point is *not* asking, so anything genuinely worth a live back-and-forth belongs outside it.

## Usage

Ask to apply the `mb-autopilot` skill and provide the scope.

`<scope>` is free text — parse it, don't pattern-match it rigidly. **English examples to localize into the user's language** (including the report examples below): use the user's language without asking them to switch languages; keep skill names, commands, flags, IDs, and enum values unchanged.

```
Apply mb-autopilot to booking and invoice bugs
Apply mb-autopilot to TD-107, TD-111, and TD-147
Apply mb-autopilot to registry tech debt, max 3 items
Apply mb-autopilot to all open tech debt
```

## Step 0: Parse Scope

Work out:
- **Module/keyword filter** vs. an **explicit ID list** vs. **"all"**
- **Item kind**: default to Tech Debt only; include Feature Ideas only if the scope clearly asks ("tasks and features", "everything")
- **Item cap**, if given ("max 3", "just a couple")

If the scope is too vague to build any queue at all — report it and stop. This is the one legitimate exception to "never ask": there is no task yet to apply the Decision Rule to.

## Step 1: Build the Work Queue

Before any writes, read installed runner status (`python3 .agents/memory-bank/scripts/mb-run.py status . --json`) and the adapter's task record. If either shows an active task, report it and stop; never interleave this standalone batch with a routed run. Inspect the worktree and stop if existing changes prevent safe isolation or local archiving.

For an explicit list of IDs, resolve each against the adapter's backlog or named queues, preserve the user's order, and do not substitute other tasks. An explicit ID is in scope regardless of kind. Report missing, ambiguous, closed, held, or blocked entries without changing them. Apply any cap to the resulting queue. The ordering below applies only to filter-based scopes.

Read `## Tech Debt` (and `## Feature Ideas` if in scope) from the adapter's open backlog files only; in a split layout use the files named in **§ Queues**, never closed history. For each open item — not `✅ Done`/`## Closed`, not in progress, not already tagged `⏸ Needs your decision` from a prior run — judge whether it belongs to the requested scope: by explicit ID, module keyword, file path mentioned in the text, or obvious subject matter. This is a one-time judgment at the *start* of the run, not something to re-litigate per item.

Order by ID ascending (oldest first) within Tech Debt, then Feature Ideas — **except**: if a cluster of items shares a discovery tag from one session (e.g. `_Discovered: manual testing · <date>_`, the user personally dictating them during a test pass) and the scope plausibly refers to that same session ("bugs I dictated", "bugs I found", a matching module name, or simply no more specific anchor), put that whole cluster **first**, ID-ascending within itself.

Rationale: a user asking to "work through the bugs" almost always means the ones they just personally reported, not whichever item happens to have the lowest ID — strict ID order silently buries a fresh, explicit bug list behind old architectural notes. Apply the item cap **after** this reordering.

If the queue is empty — report that plainly and stop. Do not invent a task.

## Step 2: The Autonomous Decision Rule

Auto mode is what makes this run unattended. Apply [mb-van](../mb-van/SKILL.md) Step 2.6's Decision Rule at every choice point in every stage: pick a recommended default and record it as an `### Assumptions` entry; back out cleanly via the Skip Procedure below when no default exists. The standing guardrails there apply unchanged, plus whatever the adapter's **§ Policies** marks as paused or gated.

**What Autopilot adds on top:**
- Building and prioritizing the work queue (applying `mb-van` directly to TD-107 has no queue).
- Continuing to the **next queued item** after a skip instead of stopping. A standalone invocation that hits rule 2 ends there; Autopilot's point is that one undecidable item does not stop the whole batch.

## Step 3: Skip Procedure

When Step 2 lands on "skip", do this before moving on — leave nothing half-done:

1. Stop making further changes to this item immediately.
2. `git status` / `git diff` — identify exactly which files this item touched since its `mb-van` started.
3. Revert only this item's exact edits, including within files that also contain unrelated changes. Remove only files this item created that have not been edited by anyone else. Do not use blanket restores or cleans. If ownership is uncertain or rollback cannot be verified, stop the batch and report the remaining changes.
4. Restore the task and context sections changed by this item to their pre-item state without disturbing other notes. Do **not** create reflection/archive docs for a skipped item.
5. Update the item's entry in its owning backlog file in place (the adapter's § Queues identifies the file in a split layout): prepend `⏸ **Needs your decision**` and append a short, concrete write-up of exactly what is undecided and the candidate options — framed the way an `ask_user_question` prompt would be, so the user can resolve it in one read later by applying `mb-van` to the item ID. The backlog file is what `mb-van` and `mb-focus` already read, so this is sufficient storage.
6. Note it in the run report as skipped, with the one-line reason.
7. Continue to the next item.

## Step 4: Per-Item Pipeline

Load each stage procedure in order and execute it with the current runtime tools. No per-stage model switching or provider configuration is implied.

For each item, in order:

1. Load/read **mb-van** with the item ID or description, then continue — full fidelity, exactly as a manual invocation. Apply the Decision Rule at every choice point.
2. Route per VAN's complexity table:
   - Level 1 → **mb-build**
   - Level 2 → **mb-plan** → **mb-build**
   - Level 3, technical refactor → **mb-plan** → **mb-creative** → **mb-build**
   - Level 3 needing the feature orchestrator or a paused design integration, **or Level 4** → skip via Step 3. Level 4's cross-cutting scope is not a good unattended fit even where design is not the blocker; treat a genuinely multi-day system change as a judgment call and skip it, noting why.
3. Load/read **mb-reflect**, then continue.
4. Load/read **mb-archive**, then continue — it commits locally per its own Step 6. **Never push.**
5. Continue to the next queued item.

Each item must fully reach archive (or be cleanly skipped) before the next starts — never leave two items' changes interleaved in the working tree.

## Step 5: Opportunistic Adjacent Tech Debt

For an explicit list, never add unlisted tasks. For any other scope, do not pick up adjacent work unless the user explicitly authorized it and it fits the batch cap. If authorized and a clearly scoped, low-risk issue turns up in the same file or module:

- **Trivial and in the same file already being touched** (one-line fix, no design decision) — fold it into the current item's change, documented in the same commit/changelog line, not a separate archive entry.
- **Substantial enough to deserve its own archived record, but clearly adjacent** (same component tree, context warm) — finish and archive the current item first, then insert it as the *next* item ahead of the originally-scoped remainder. Resume the original order once it is done.
- Never let an opportunistic pickup *replace* something in the requested scope — it is additive, prioritized by proximity.

## Step 6: Stop Conditions and Explicit Scheduling

A direct invocation is a bounded run: stop when the queue is exhausted, the cap is reached, checks remain failing, the repository has unexpected pre-existing changes, permissions block progress, or there is insufficient budget to finish another item safely. Report exactly where and why; never leave two active items interleaved.

**Do not create schedules or recurring jobs merely because this skill mentions overnight execution.** Only an explicit user scheduling request authorizes the harness's scheduling tools, with a confirmed time zone where needed. A scheduled invocation handles one queued item, reports remaining work, and does not create or modify its own schedule. Slash-command names from other harnesses are not APIs here.

## Step 7: Run Report

At the end of every invocation:

```
AUTOPILOT — <scope>

Completed (N):
  ✅ TD-107 — <one-line summary>  → archive/archive-<id>.md

Skipped, decision needed (M):
  ⏸ TD-124 — <one-line: what's undecided>  → backlog (flagged)

Optional adjacent work picked up (K):
  ✅ TD-XXX — <one-line, found while working on TD-107>

Stopped: [queue exhausted | cap reached | reason]

To continue: ask to apply `mb-autopilot` with the same scope; the queue will be rebuilt.
```

If a pattern emerges across *multiple* skipped items (three items blocked on the same unresolved product question), call it out explicitly rather than leaving the user to notice it across separate entries.

**Every ID in the report carries a plain-language clause.** The user asked for a batch and comes back hours later; they did not read the entries and cannot tell from `TD-343` alone whether it matters. Write what the problem was in their terms:

- ✗ `Completed: TD-341, TD-342` · `⏸ TD-340 — answer needed (options in the backlog)`
- ✓ `✅ TD-341 — the same list of internal fields was duplicated across three files; moved it to a shared location`
- ✓ `⏸ TD-340 — renaming contract resources needs a decision: two models share the name `contract` after the change. Options (a) and (b) are recorded in the backlog`

A skipped item's line must name **what is undecided** concretely enough to answer without opening the backlog file — the same bar `mb-focus` sets.

---

## Related procedures

- `mb-archive` — [mb-archive](../mb-archive/SKILL.md)
- `mb-build` — [mb-build](../mb-build/SKILL.md)
- `mb-creative` — [mb-creative](../mb-creative/SKILL.md)
- `mb-focus` — [mb-focus](../mb-focus/SKILL.md)
- `mb-plan` — [mb-plan](../mb-plan/SKILL.md)
- `mb-reflect` — [mb-reflect](../mb-reflect/SKILL.md)
- `mb-van` — [mb-van](../mb-van/SKILL.md)