---
name: mb-status
description: "Read-only Memory Bank status (mb-status): show the active run, current stage, checks, review, gate, recent decisions and next action without resuming or modifying anything."
---

# STATUS — Read the run, do not advance it

Use the user's language for the status summary unless they request another. Keep command names, flags and IDs unchanged; summarize raw CLI output rather than pasting it as the reply.

Read `memory-bank/workflow.md` and the applicable `AGENTS.md` in the target project. From the project root run `python3 "$PROJECT/.agents/memory-bank/scripts/mb-run.py" status "$PROJECT" --json`, where `PROJECT` is the absolute project root. If the installed runner is missing or the command fails, report it; don't infer state from old chat, start a run, or switch runners. Use the adapter's task/context and linked artifacts for supplementary evidence only. Do not write to the project or execute checks.

**Update warning.** Run `python3 "$PROJECT/.agents/memory-bank/scripts/check-updates.py" "$PROJECT"` once as a best-effort, read-only check (it uses the network and may time out). If it reports `Update available: installed X, latest Y`, append one concise warning with both versions and the project's update route (apply the installer, then `--check`). Do not check again in the same reply, do not install or modify anything, and stay silent for `same`, `local_ahead`, `no_release_tags`, or a lookup error — a failed lookup is not a run failure.

**Canonical output.** End with the project adapter's result block (`memory-bank/workflow.md` § Command output), or this default when absent. Keep the field order and labels fixed in the user's language; use the adapter's exact labels. Use `—` for fields that do not apply:

```text
**Memory Bank — [ID] · [short title]**
Stage: `[stage]` · Status: `[status]` · Mode: `[mode]` · Level: [N]
Result: [current state]
Checks: [last check command and exit/outcome, or —]
Review: [verdict and reviewer, or —]
Gate: [open question, or none]
Next: `/mb-resume` — [optional short explanation]
```

`Next` is the complete runnable command in the host's invocation syntax with actual IDs/arguments in backticks, not a stage label or `<ID>` placeholder; use `/mb-go HOST-044` (Codex: `$mb-go HOST-044`), `/mb-resume`, `/mb-focus`, `/mb-archive`, or the full `/mb-gate ...` command(s) for an open gate. With no active run, print `**Memory Bank — no active run**`, a one-line `Result`, and `Next`: `/mb-focus` for a recommendation, or `/mb-go <actual ID>` when a specific item is already known. Keep each remaining field concise; do not duplicate the same state in separate prose. Append the update warning as the last line of the response.

- If `active` is null, say there is no active run. Recommend `/mb-focus` for the current recommendation and list, or `/mb-go <ID or description>` when the user already chose work. Existing history is not an active task; don't reopen it.
- Otherwise show task title/ID, mode, current stage and status. Show the last check command, actual exit code, outcome and origin (executed, reported/manual, or absent); note if it predates the current attempt. Show the last review verdict, round, author and counts when available; label `by: self` as self-review. Link the relevant artifact or log, if recorded.
- Show a gate as open only when it has no `decision`. Convey its question without changing its meaning; translate it when needed and link the plan, evidence or clarification that prompted it. Summarize recent recorded decisions (choice, author, comment) from the current gate and the gate decision entries in `active.attempts` (with relevant task links); don't invent missing history or count the same decision twice.
- Give an immediately usable next action, not just the next route label. For an open gate, show the actual gate-specific command examples and effects specified in [mb-resume](../mb-resume/SKILL.md) § Report the stop or outcome: in particular, `question` needs `mb-gate continue <your actual answer>`, not a bare `continue`. Use host-supported syntax, warn not to submit secrets, and explain that `mb-gate` continues the run after recording the answer. For a runnable stage show `mb-resume`, including after a direct CLI answer; for a blocker explain what would unblock it. Do not silently run that command.
