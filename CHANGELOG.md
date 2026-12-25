# Changelog

## [0.7.0] — 2026-12-25

- Show 1–3 key screenshots in chat during visual tasks (BUILD, browser verification, visual tests and final/archive responses); non-visual tasks omit screenshots.
- Add a gitignored screenshot directory and visual-evidence rules to the adapter template and project adapters; report skipped capture explicitly instead of fabricating it.

## [0.6.2] — 2026-12-21

- Complete the `mb-focus` handoff after automatic archiving: print the full open-work list with a plain-language description for every ID and one self-contained recommendation; reject bare-ID mini-summaries.
- Make final command output readable: one concise result block, no duplicated commit/check/review facts in prose, and the update warning at the very end after the focus list.

## [0.6.1] — 2026-12-21

- Put a complete copyable next command with actual IDs and arguments in every result block (`/mb-go HOST-044`, `/mb-resume`, `/mb-focus`, full `/mb-gate ...` commands), and end `mb-focus` recommendations with `/mb-go <ID>`.

## [0.6.0] — 2026-12-21

- Add a canonical result block for Memory Bank command responses: task ID/title, stage, status, mode, level, result, checks, review, gate, and next action, with project adapters allowed to pin exact labels.
- Keep pure list views (`mb-van` without arguments, `mb-focus`, `mb-remaining`) in list format and preserve the `mb-focus` list after an archive block.

## [0.5.0] — 2026-12-18

- Support split backlog storage: optional `memory-bank/backlog/` files with `memory-bank/backlog.md` as a small index and `closed.md` as closed history; the checker and skills now handle both layouts and read only relevant open files.
- Keep `mb-go`, `mb-gate`, and `mb-resume` autonomous across internal stages: continue to the next route stage unless a runner decision gate, real question, required permission/policy block, or completion stops the run; standalone stage invocations remain one-stage.
- Warn about available Memory Bank updates from `mb-status`, `mb-go`, and `mb-resume` using a best-effort read-only `check-updates.py` lookup; lookup failures never block work.

## [0.4.0] — 2026-12-15

- Automatically archive and locally commit completed Memory Bank runs of every route when required evidence is recorded and project policy allows it; never push automatically. Explicit `mb-archive` remains available where automatic archiving is not permitted.

## [0.3.1] — 2026-12-14

- Show explicit, gate-specific reply commands and their effects whenever a run stops at a gate; never request secrets in a comment.
- Require the full configured test suite before reflection and manual or automatic archiving, not just checks scoped to recent changes.
- Present the complete plan for approval in the user's language, even when internal project documentation uses another language.

## [0.3.0] — 2026-12-14

- Automatically archive completed `review` runs from their verdict and evidence, including unresolved findings, and make a local commit when project policy permits. Never push automatically.
- Clearly report completed stages, the current stage, and the next action; continue automatically when possible instead of asking for a redundant command. Respect the active run before suggesting another task, and explain external blockers and safe continuation.

## [0.2.0] — 2026-12-14

- Automatically archive and locally commit successful, verified `quick` runs; summarize work and newly recorded backlog items. Never push automatically; project policy and unresolved decisions still take precedence.
- Allow finished review-only runs to be archived using their recorded verdict and evidence without inventing BUILD or REFLECT stages.

## [0.1.1] — 2026-12-14

- Use HTTPS for public release checks and allow existing installations to switch from SSH for the same repository without losing run history.
- Rework the reflection and archive templates around delivery evidence and document the project's relationship to the original Cursor workflow.

## [0.1.0] — 2026-12-13

- Migrate the Memory Bank workflow from the DSH plugin to a local runner and project-scoped skills. Install regular files with a preview and conflict checks instead of creating symlinks.
- Add `mb-go`, `mb-status`, `mb-gate`, `mb-resume`, and a batch `mb-autopilot` entry point. Keep the skills in English and chat in the user's language.
- Require fresh approval after a rejected plan, preserve gate decisions, and require fresh checks and review after rework.
- Record the release and its source in the manifest and check published versions from the installed project without writing to it.
- Add English and Russian installation guides. Valid format 1 install manifests are upgraded on apply without changing project workflow or run state.
