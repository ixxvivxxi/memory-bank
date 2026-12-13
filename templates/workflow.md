# Memory Bank — Project adapter

This file defines project-specific paths, commands, policies, and evidence requirements. Reusable procedures live under `.agents/skills/`. For project policy, follow this adapter and the applicable `AGENTS.md` rather than examples in a skill. Keep the existing task, backlog, and history; the installer does not manage `memory-bank/`.

## Invocation and transitions

Use `mb-go <ID or description>` to start a routed run, `mb-status` to inspect it, `mb-gate <decision> [comment]` to record an explicit decision, and `mb-resume` to continue from disk. DSH: ask for the skill by name. Pi: use `/mb-go` and the other installed wrappers. Codex: use `$mb-go` and the other installed skills. Do not assume a standalone skill has a slash wrapper, and do not introduce unprefixed aliases such as `/plan`.

- During a routed run, `.agents/memory-bank/scripts/mb-run.py` owns stage transitions and is the only writer of `memory-bank/.run/`. Task artifacts preserve scope and evidence; they do not override the recorded stage. Never mix runners or edit run JSON to unblock a task.
- When a user requests a standalone stage, execute just that stage. `mb-van` without arguments shows backlog, `mb-focus` and `mb-remaining` are read-only, and `mb-feature` and `mb-autopilot` require explicit requests. Use the actual runner route for `mb-go`, not the standalone procedures' suggestions. Do not overwrite another unfinished task.
- `mb-archive` is separate and explicit. It archives the completed task, updates backlog and resets the completed task record under project policy; it is not part of `mb-go` and does not authorize a push.
- Keep command names, flags, IDs, and machine statuses (`VAN complete`, `PLAN complete`, etc.) unchanged. Chat replies, clarifications, gate questions, and summaries follow the user's language unless they ask otherwise. Use this project's existing conventions for artifact language: `<specify if needed>`.

## Memory files

<!-- Replace the examples with the files this project actually uses. -->

| File | Role | Budget |
| --- | --- | --- |
| `memory-bank/tasks.md` | Active task: goal, checklist, current status, next step, decisions and evidence links | Up to 150 short lines / 15 KiB |
| `memory-bank/<activeContext.md or context.md>` | Current constraints, blockers, decisions and links; not a run log | Up to 60 short lines / 8 KiB |
| `memory-bank/backlog.md` | Open/closed TD/FI items and module queues; IDs unique across the backlog | — |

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
- Named queues: `<sections or none>`.
- External sources of open work: `<files or none>`.

## Completion and revalidation

- Finish required reviews before final regression. Then freeze the source: fix only confirmed defects or mandatory violations, not optional polish.
- Use scoped checks during iteration without dropping required phase or final checks. After a change, identify what was affected and why a check needs repeating.
- Record command, date, environment, code fingerprint (including relevant uncommitted changes), result and log. A commit SHA alone does not identify a dirty worktree.
- For REFLECT or documentation changes, reuse a prior pass only when the relevant code, configuration, dependencies, fixtures and environment are proven unchanged and the log is available. Label it reused evidence. Rerun when proof is absent, inputs change, or the user requests it.
- A new failure on a required gate blocks progress. Report reproduced baseline issues and explicit exclusions separately; never present them as a pass. If a check hangs, gather new error, network or health evidence before increasing timeouts or retrying.

## Tools

Load the named skill through the host's available mechanism, or read its `SKILL.md` if it is not discoverable. Ask questions using the host's prompt tool or in chat. Do not invent tools or require multi-agent orchestration. If delegating, separate write ownership and have the lead review the final diff and tests. Preserve unrelated work and do not copy settings, hooks or permissions from another host.
