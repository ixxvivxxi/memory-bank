# memory-bank

English · [Русский](README.ru.md)

One shared set of Memory Bank procedures (`mb-*`) for all your projects, without drifting copies.

Inspired by [vanzan01/cursor-memory-bank](https://github.com/vanzan01/cursor-memory-bank). Both projects use the VAN → PLAN → CREATIVE → BUILD → REFLECT → ARCHIVE workflow and complexity levels. The [original project](https://github.com/vanzan01/cursor-memory-bank/tree/7d879d8f5079ad77d845fdc92ca03903dbbd3a85) implements it with Cursor commands and rules. This repository uses project-scoped **Agent Skills** for DSH and Codex, prompt wrappers for Pi, and a local Python runner for routes, gates, checks, review, and resuming runs. It also provides a standalone installer and release update checks.

## Layout

```text
skills/mb-*/SKILL.md      reusable procedures without project-specific details
templates/workflow.md     project adapter template
prompts/mb-*.md           thin Pi command wrappers
schemas/*.json            routes, run state, and review formats
scripts/mb-run.py         local runner; the only writer of run state
scripts/install.sh        self-contained project installer
scripts/check-backlog.py  read-only backlog checks
```

**Keep procedures and project policy separate.** A procedure explains how to work. A project's `memory-bank/workflow.md` supplies its test commands, ports, memory filenames, Figma and database policies, commit scopes, changelog, and ID schemes.

| Skill | Purpose |
| --- | --- |
| `mb-van` | Investigate the code, classify complexity from 1 to 4, and recommend a route. With no arguments, show the backlog. |
| `mb-plan` | Plan files, phases, checks, and acceptance criteria. |
| `mb-creative` | Explore real design alternatives and document the choice. |
| `mb-build` | Implement in phases and run the required checks. |
| `mb-reflect` | Review the verified outcome and capture evidence-based lessons, technical debt, and feature ideas. |
| `mb-archive` | Archive a completed task, update the backlog and relevant docs, and commit locally according to project policy. |
| `mb-focus` | Read-only: show the current focus and one actionable recommendation. |
| `mb-remaining` | Read-only: inventory all outstanding work. |
| `mb-feature` | Run an explicitly requested full-stack UI workflow. |
| `mb-autopilot` | Run an explicitly requested unattended backlog workflow. |

The shared [runtime contract](skills/mb-van/SKILL.md#runtime-contract) lives in `mb-van`; other procedures reuse it.

## Migration from the DSH plugin

The [migration plan (Russian)](docs/migration-from-dsh-memory-bank.md) records the move to a local runner, project-scoped commands, and DSH/Pi verification.

## Install in a project

If you are an agent, follow the [installation and upgrade instructions](AGENTS.md#install-in-another-project). Commands and skill text are in English. Replies, clarifications, and gate questions follow the user's language. Existing project artifacts keep their language.

From the root of this repository, with Bash and Python 3.10+ on Linux or macOS:

```bash
project="$HOME/projects/project-name"   # replace with the target path
scripts/install.sh "$project"           # preview only
scripts/install.sh --apply "$project"   # apply after reviewing the plan
scripts/install.sh --check "$project"   # exit 0 if the bundle is up to date
```

If the project does not have `memory-bank/workflow.md`, start from [the adapter template](templates/workflow.md) and fill in the project's actual commands, paths, and policies. The installer leaves existing adapters and run history in `memory-bank/.run/` untouched.

The installed bundle uses regular files in `.agents/skills/`, `.agents/memory-bank/`, and `.pi/prompts/`. You can track them in the target project's Git repository; the installed runner does not need a neighboring checkout. To upgrade, preview and apply again. The installer checks hashes and file modes against its manifest. It does not overwrite local edits, unmanaged files, or symlinks. Resolve conflicts before applying.

If the preview reports **legacy symlinks to this checkout**, preview their removal with `scripts/install.sh --unlink "$project"`. Then explicitly run `scripts/install.sh --unlink --apply "$project"` and preview installation again. Links from other sources are not removed. Before migrating a live project, make sure the old runner has no active run and save the previous procedures and state. Do not mix runners within a run. To roll back, restore the previous procedures and links; restore state only if incompatible, keeping any new run records separately. The installer does not disable the old plugin.

### Use from the target project root

- **DSH:** In a new session, use `/mb-go TD-012`, `/mb-status`, `/mb-gate approve`, or `/mb-resume`. You can also ask to apply the skill by name.
- **Pi:** Use `/mb-go TD-012`, `/mb-status`, `/mb-gate approve`, and `/mb-resume`. If prompted, authorize project-local files only for a project you trust.
- **Codex in ChatGPT:** Open the installed project as a local workspace. Start with `$mb-status`; then use `$mb-go TD-012`, `$mb-gate approve`, and `$mb-resume`. No separate plugin is needed. The workspace needs `python3` and write permission for state changes. Project skill discovery was checked against the [Codex source](https://github.com/openai/codex/blob/main/codex-rs/ext/skills/src/host_roots.rs), not tested in the app.
- **Without an agent:** `python3 .agents/memory-bank/scripts/mb-run.py status . --json` reads the run state. A direct `answer` call records the decision but does not invoke an agent; ask for `mb-resume` to continue.

If `mb-go` is missing, verify `.agents/skills/mb-go/SKILL.md` in the **target project**, not in this source checkout. For Pi, also verify `.pi/prompts/mb-go.md`. Run `scripts/install.sh --check "$project"` from this checkout, apply any pending install or update, then open a fresh session in the target project. In DSH and Pi, try `/mb-status`; in Codex, try `$mb-status`.

To process an explicit backlog list unattended:

| Host | Example |
| --- | --- |
| DSH | `/mb-autopilot TD-107 TD-111 FI-147` |
| Pi | `/mb-autopilot TD-107 TD-111 FI-147` |
| Codex | `$mb-autopilot TD-107 TD-111 FI-147` |

Autopilot follows the supplied order, reports tasks it cannot safely do, and never pushes. The standalone batch archives completed items and may commit locally according to project policy. It does not create a recurring schedule.

`mb-go` does not replace an active run. `mb-status` is read-only. `mb-gate` records an explicit decision and continues in the same turn. `mb-resume` picks up the run from disk without answering a gate on your behalf. A completed Memory Bank run of any route is automatically archived and committed locally when required evidence is recorded, no decision is unresolved, and project policy allows it. It never pushes automatically. If project policy does not allow automatic archiving, `mb-archive` remains an explicit command.

## Check for updates

From the installed project root:

```bash
python3 .agents/memory-bank/scripts/check-updates.py .
```

This queries stable tags from the repository recorded in the install manifest. It never writes to the project or applies an update. For the public upstream, the checker uses HTTPS and needs Git but no GitHub credentials. `mb-status`, `mb-go` and `mb-resume` also run this check as a best-effort read-only warning: if a newer stable release exists, they report the installed and latest versions and the update route; lookup failures never block work. See the [release and update guide](docs/releases.md) for versioning, Conventional Commits, and upgrading from an older manifest, and the [changelog](CHANGELOG.md) for release contents.

## Large backlogs

A small project can keep its backlog in `memory-bank/backlog.md`. For a large project, split open work into files under `memory-bank/backlog/` and keep `memory-bank/backlog.md` as a short index. Put closed history in `memory-bank/backlog/closed.md` so it is not loaded during normal triage. Declare the open files and their roles in the project adapter (`memory-bank/workflow.md` § Queues); skills then search by ID or topic and read only the relevant entry or open file. IDs remain unique across all files. Both layouts use the same `##` section and `- **ID** — ...` entry format.

## Backlog checks

```bash
scripts/check-backlog.py "$HOME/projects/project-name"
scripts/check-backlog.py --quiet "$HOME/projects/project-name"  # exit code only, for CI
```

The checker reports completed items in open sections, missing counterparts in `## Closed`, queue entries that still contain task text instead of a reference, and duplicate open records. In split mode it scans `memory-bank/backlog.md` and `memory-bank/backlog/**/*.md` together and resolves archive links relative to the split file or `memory-bank/`. It never writes to the backlog. Merging and moving records is part of ARCHIVE.

## Where to make changes

| Change | Edit |
| --- | --- |
| Reusable procedure or rule | The relevant skill here; reinstall updated files into target projects. |
| Runner transitions or state format | The runner and schemas, with matching tests. |
| Test command, port, path, Figma/DB policy, or commit scope | The target project's `memory-bank/workflow.md`. |
| Support for a new project | Configure its adapter and install the bundle. |

Do not put application-specific filenames, commands, ports, module names, or ID conventions in a shared skill. If a rule would not make sense in both a Laravel and an Ember project, it belongs in the adapter.

## What the adapter should capture

Examples from existing projects:

- **Context file:** `activeContext.md` or `context.md`.
- **REFLECT gate:** reuse verified evidence or require a fresh full PHPUnit run.
- **Level 3 UI:** use `mb-feature` or follow PLAN → CREATIVE → BUILD with the orchestrator disabled.
- **Commit scopes:** `client`/`server`, `web`/`api`, or no scope.
- **Changelog:** `CHANGELOG.md`, `docs/ai/changelog.md`, or `src/data/releases.ts` plus a version update.
- **Figma:** code-first with delayed publishing, on hold, or not used.
- **Database schema:** migration and probe, shared database approval, or numbered migrations and a probe.
- **Command output:** the adapter's `§ Command output` pins the result-block labels so `mb-status`, `mb-go`, `mb-gate`, `mb-resume`, `mb-archive` and standalone stages report the same structure across projects.
- **Visual evidence:** a gitignored screenshot directory and the rule to show 1–3 key screenshots during visual BUILD/tests; non-visual tasks need no screenshots.

## Background

This repository has its own Git history and release cycle. See the [landscape overview (Russian)](docs/landscape.md) for alternatives.
