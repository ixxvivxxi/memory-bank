# Memory Bank — Project adapter

This file defines project-specific paths, commands, policies, and evidence requirements. Reusable procedures live under `.agents/skills/`. For project policy, follow this adapter and the applicable `AGENTS.md` rather than examples in a skill. Keep the existing task, backlog, and history; the installer does not manage `memory-bank/`.

## Invocation and transitions

Use `mb-go <ID or description>` to start a routed run, `mb-status` to inspect it, `mb-gate <decision> [comment]` to record an explicit decision, and `mb-resume` to continue from disk. DSH: ask for the skill by name. Pi: use `/mb-go` and the other installed wrappers. Codex: use `$mb-go` and the other installed skills. Do not assume a standalone skill has a slash wrapper, and do not introduce unprefixed aliases such as `/plan`.

- During a routed run, `.agents/memory-bank/scripts/mb-run.py` owns stage transitions and is the only writer of `memory-bank/.run/`. Task artifacts preserve scope and evidence; they do not override the recorded stage. Never mix runners or edit run JSON to unblock a task.
- `mb-go`, `mb-gate`, and `mb-resume` drive the whole route automatically through internal stages (VAN, PLAN, CREATIVE, BUILD, CHECKS, REVIEW, REFLECT) until a runner decision gate, a real question, a required permission/project-policy block, or completion. Do not add a confirmation or "next command" checkpoint after an internal stage. Only the runner's decision gates and explicit policy gates (for example production deploy, shared-data mutation, paid service, required design approval) stop for the user.
- When a user requests a standalone stage, execute just that stage. `mb-van` without arguments shows backlog, `mb-focus` and `mb-remaining` are read-only, and `mb-feature` and `mb-autopilot` require explicit requests. Use the actual runner route for `mb-go`, not the standalone procedures' suggestions. Do not overwrite another unfinished task.
- A completed run is automatically archived and locally committed when required evidence is recorded and project policy allows it, without a separate request and never with an automatic push. `mb-archive` remains available as an explicit command and for routes/policies where automatic archiving is not allowed.
- If this project has older instructions (in `CLAUDE.md`, `AGENTS.md`, or this file) requiring an "ok" after every stage, treat them as governing product/design deliverables, not as extra Memory Bank stage gates; update them so they do not contradict the route loop. Keep safety gates for actions with external side effects.
- Update warning: `mb-status`, `mb-go`, and `mb-resume` make a best-effort, read-only `check-updates.py` lookup and mention a newer stable release with the installer update route; no network result or lookup failure blocks work, and nothing is updated implicitly.
- Keep command names, flags, IDs, and machine statuses (`VAN complete`, `PLAN complete`, etc.) unchanged. Chat replies, clarifications, gate questions, and summaries follow the user's language unless they ask otherwise. Use this project's existing conventions for artifact language: `<specify if needed>`.

## Command output

End every command response that reports a run, stage, gate, archive, or failure (including standalone stage commands) with the same compact result block. Keep the field order and labels fixed across projects; use the exact labels below in chat, or the project's pinned translation when this adapter specifies one. Use `—` for a field that does not apply. A standalone stage command uses the same fields (with its stage name and `Mode: —` when no route is active). Do not replace the block with a different heading or prose summary. Pure list views (`mb-van` without arguments, `mb-focus`, `mb-remaining`) keep their list format.

Keep the block itself short: one sentence or phrase per field. Detailed evidence belongs in the linked archive/task/reflection; do not repeat the same commit, checks, review, or archive facts both in the block and in prose. If a longer explanation is useful, put it before the block as at most 3–5 short bullets and do not restate the block's fields there. Do not add a second summary of open items or bare IDs outside the `mb-focus` list.

```text
**Memory Bank — [ID] · [short title]**
Stage: `[stage]` · Status: `[status]` · Mode: `[mode]` · Level: [N]
Result: [what happened or the current state]
Checks: [last check command and exit/outcome, or —]
Review: [verdict and reviewer, or —]
Gate: [open question, or none]
Next: `/mb-go HOST-044` — [optional short explanation]
```

For no active run, keep it short:

```text
**Memory Bank — no active run**
Result: [state]
Next: `/mb-focus` — [optional short explanation]
```

`Next` must be the complete runnable command in the host's invocation syntax with actual IDs and arguments, wrapped in backticks: not just a stage name, label or `<ID>` placeholder. Use `/mb-go HOST-044` (not `mb-go` or `mb-go <ID>`), `/mb-resume`, `/mb-focus`, `/mb-archive`, and the host's `$mb-*` form for Codex. For an open gate, give each applicable full command with its effect in `Next`, e.g. `/mb-gate approve`, `/mb-gate reject <comments>`, `/mb-gate stop`, or `/mb-gate continue <answer>`; a placeholder is allowed only for input that only the user can supply. With no active run, prefer `/mb-focus` for a recommendation or `/mb-go <actual ID>` when a specific item is already chosen.

If a newer Memory Bank release is available, append one line at the very end of the response (after any `mb-focus` list): `Update: installed [X], latest [Y] — [update route].` A finished or archived run puts the archive link, commit hash, and new backlog IDs in `Result`; `mb-archive` still prints the `mb-focus` list after the block, ending with the recommended `/mb-go <actual ID>` command.

## Memory files

<!-- Replace the examples with the files this project actually uses. -->

| File | Role | Budget |
| --- | --- | --- |
| `memory-bank/tasks.md` | Active task: goal, checklist, current status, next step, decisions and evidence links | Up to 150 short lines / 15 KiB |
| `memory-bank/<activeContext.md or context.md>` | Current constraints, blockers, decisions and links; not a run log | Up to 60 short lines / 8 KiB |
| `memory-bank/backlog.md` | Backlog: the single file (default) or a short index when split; IDs unique across all backlog files | Keep small; move closed history out when it grows |
| `memory-bank/backlog/` | Optional split layout: open streams/queues in separate `.md` files and closed history in `closed.md` | Read only declared open files needed for the action |

Additional files that actually exist: `<e.g. progress.md, projectbrief.md, rules.md>`.

`creative/`, `reflection/`, and `archive/` record decisions, retrospectives and completed work.

### Reading and updates

1. Start with the task, context and standing project rules. Then read the requested procedure and only the plan or design notes relevant to the task. Do not scan all history. Search backlog by ID/topic and read the matching section.
2. Update the task and context after a mutating stage. The tool's temporary todo list is not project memory. Historical commands and paths are evidence, not current routing instructions.
3. Keep one owner for each fact: scope/checklist in the task, current constraints in context, details in the plan/design notes, completed history in archive. When a file grows, move details to a linked file rather than duplicating them. Replace current status/next instead of accumulating competing values. Keep 5–10 recent completions with only ID, date and link.
4. Installing or reorganizing Memory Bank is not REFLECT or ARCHIVE. It does not close an active task, authorize commit/push, or require running application checks on its own.

## Environment

- Start: `<command or script>`
- URLs: `<frontend URL>`, `<backend URL or health endpoint>`
- Check whether services already run before starting them. Do not bind a second instance to the same ports.
- Environment details (containers, tunnels, user, platform): `<...>`

## Checks

<!-- Enter real commands. Do not run these placeholders. -->

| Area | Command | When required |
| --- | --- | --- |
| Frontend unit/component | `<...>` | Frontend changes |
| Backend | `<...>` | Backend changes |
| Types/build | `<...>` | Before final regression |
| API contract | `<...>` | Contract changes |
| E2E | `<...>` | Separate data-mutating layer; confirm isolation first |
| Database migrations | `<...>` | When adding a migration |

Confirm isolation from shared and production databases before checks. Do not run migrations or seeders against shared data to verify UI or documentation.

## Visual evidence

- Screenshot directory: `<gitignored path, e.g. .audit/screenshots/>`. Store evidence there; do not commit screenshots unless project policy says otherwise.
- A task is **visual** when it changes what a user can see: a screen, component, layout, typography, image, visible state, or visible copy. Backend/API, documentation/configuration, and internal-refactor tasks with no visible change are **non-visual** and need no screenshots.
- For a visual task, capture 1–3 key screenshots during BUILD/browser verification or from the visual e2e/test output, and show them in chat as Markdown images `![<caption>](<path>)` (relative to the project root). Include the changed state and a relevant narrow/mobile width where that matters. Do not dump every test screenshot.
- If the browser or screenshot capture is unavailable, say that the visual check was skipped and why; never fabricate or imply a screenshot exists. Do not attach screenshots for non-visual tasks.

## Layout

| Area | Path |
| --- | --- |
| Frontend screens/pages | `<...>` |
| Shared primitives | `<...>` |
| Backend modules | `<...>` |
| Migrations | `<...>` |
| Generated artifacts (do not hand-edit) | `<...>` |
| Tests | `<...>` |

## Policies

### Database schema

`<Say what needs prior approval and what must accompany a change: migration, probe, call sites.>`

### Design / Figma

- Policy: `<none | code-first (sync after implementation) | hold (track debt in On Hold)>`
- Design source of truth: `<...>`

### Commits and release history

- Format: Conventional Commits; scopes: `<allowed scopes or none>`.
- Versioning: `<hook / manual / not used>`; changelog or release record: `<file or mechanism>`.
- Push, PR and merge only on explicit request. Deployment policy: `<...>`.

### Required procedures and feature orchestrator

- Before changing components: `<skill name or none>`.
- Before changing tests: `<skill name or none>`.
- Other required procedures: `<...>`.
- `mb-feature`: `<enabled | disabled>`.

## Living documentation

| Document | Owns | Update when |
| --- | --- | --- |
| `<...>` | `<...>` | `<...>` |

Treat archive, reflection, and progress as history: append rather than rewrite.

## Queues

- Backlog IDs: `TD-NNN`, `FI-NNN` `<plus project prefixes, if any>`.
- Backlog layout: `<single file memory-bank/backlog.md | split directory memory-bank/backlog/ with index memory-bank/backlog.md>`.
- If split, list each open-work file and its role/ordering, e.g. `memory-bank/backlog/registry.md` (named queue), `memory-bank/backlog/tech-debt.md` (`## Tech Debt`), `memory-bank/backlog/feature-ideas.md` (`## Feature Ideas`), and `memory-bank/backlog/closed.md` (closed history — never read for ordinary triage). Use one file per queue/category or split large sections by area; keep IDs unique across all files.
- Named queues: `<sections or none>`.
- External sources of open work: `<files or none>`.
- Reading rule: search by ID/topic and read only relevant entries/open files; `mb-remaining` reads all open files, never closed history.

## Completion and revalidation

- Finish required reviews before final regression. Then freeze the source: fix only confirmed defects or mandatory violations, not optional polish.
- Use scoped checks during iteration without dropping required phase or final checks. After a change, identify what was affected and why a check needs repeating.
- Record command, date, environment, code fingerprint (including relevant uncommitted changes), result and log. A commit SHA alone does not identify a dirty worktree.
- For REFLECT or documentation changes, reuse a prior pass only when the relevant code, configuration, dependencies, fixtures and environment are proven unchanged and the log is available. Label it reused evidence. Rerun when proof is absent, inputs change, or the user requests it.
- A new failure on a required gate blocks progress. Report reproduced baseline issues and explicit exclusions separately; never present them as a pass. If a check hangs, gather new error, network or health evidence before increasing timeouts or retrying.

## Tools

Load the named skill through the host's available mechanism, or read its `SKILL.md` if it is not discoverable. Ask questions using the host's prompt tool or in chat. Do not invent tools or require multi-agent orchestration. If delegating, separate write ownership and have the lead review the final diff and tests. Preserve unrelated work and do not copy settings, hooks or permissions from another host.
