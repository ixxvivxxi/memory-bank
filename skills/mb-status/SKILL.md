---
name: mb-status
description: "Read-only Memory Bank status (mb-status): show the active run, current stage, checks, review, gate, recent decisions and next action without resuming or modifying anything."
---

# STATUS — Read the run, do not advance it

Use the user's language for the status summary unless they request another. Keep command names, flags and IDs unchanged; summarize raw CLI output rather than pasting it as the reply.

Read `memory-bank/workflow.md` and the applicable `AGENTS.md` in the target project. From the project root run `python3 "$PROJECT/.agents/memory-bank/scripts/mb-run.py" status "$PROJECT" --json`, where `PROJECT` is the absolute project root. If the installed runner is missing or the command fails, report it; don't infer state from old chat, start a run, or switch runners. Use the adapter's task/context and linked artifacts for supplementary evidence only. Do not write to the project or execute checks.

- If `active` is null, say there is no active run. Suggest `mb-go <ID or description>` or `mb-go` for backlog suggestions. Existing history is not an active task; don't reopen it.
- Otherwise show task title/ID, mode, current stage and status. Show the last check command, actual exit code, outcome and origin (executed, reported/manual, or absent); note if it predates the current attempt. Show the last review verdict, round, author and counts when available; label `by: self` as self-review. Link the relevant artifact or log, if recorded.
- Show a gate as open only when it has no `decision`. Convey its question without changing its meaning; translate it when needed and link the plan, evidence or clarification that prompted it. Summarize recent recorded decisions (choice, author, comment) from the current gate and the gate decision entries in `active.attempts` (with relevant task links); don't invent missing history or count the same decision twice.
- Give a next action, not just the next route label: `mb-gate <decision> [comment]` for an open gate (see [mb-gate](../mb-gate/SKILL.md) for choices); `mb-resume` for a runnable stage, including when a direct CLI answer has already been recorded; or the actual blocker and what would unblock it. Do not silently run that command.
