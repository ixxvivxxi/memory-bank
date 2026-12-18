# Memory Bank maintainer and installation instructions

## Scope and language

- This repository is the source of the installable Memory Bank bundle, not the target project's task memory. Do not initialize a run here just to install it somewhere else.
- Keep skill bodies, frontmatter, prompt templates, command names, options and machine values in English. Reply, ask questions, and summarize gates in the user's language unless they ask for another. Do not translate commands, flags, IDs, paths, or quoted evidence. Keep the target project's existing artifact language and follow its adapter for new artifacts.
- `mb-go`, `mb-status`, `mb-gate`, and `mb-resume` are the primary workflow. The other skills are reusable phase procedures and optional entry points. Do not remove them just because there is no separate wrapper for each one. The local runner owns state transitions; never write `.run/` JSON by hand.

## Install in another project

Only apply changes when the user has asked to install or update. If they only ask for instructions, show the plan and stop. No profile plugin, shared user skill directory, or network service is required.

1. Resolve the requested target to an existing absolute project root. Read its applicable `AGENTS.md` and `memory-bank/workflow.md` if present. Inspect its working tree and existing `.agents/skills/`, `.agents/memory-bank/`, `.pi/prompts/` and `memory-bank/.run/` as applicable. Preserve unrelated work. If migrating an existing installation, confirm there is no active run under the old runner before switching; do not close, discard, or rewrite an active run to make installation possible. Record what will be replaced, and keep a recoverable copy of the previous install and state under the host's backup policy before switching a live project.
2. From this source checkout, set the target path explicitly and preview. Use a POSIX host with Bash and Python 3.10+; use WSL for the POSIX installer on Windows if needed, and run in an environment that can access the same project files.

   ```sh
   project="/absolute/path/to/target-project"
   scripts/install.sh "$project"
   ```

3. If the preview reports legacy links to matching skills in **this exact checkout**, preview their removal separately with `scripts/install.sh --unlink "$project"`. Only as part of an authorized cutover, run `scripts/install.sh --unlink --apply "$project"` and preview installation again. Do not remove links to a different checkout, unmanaged files, or local edits. Report the exact conflicts and resolve them explicitly before applying. Do not edit the manifest to adopt or force-overwrite a file.
4. Apply, then check. The installer copies self-contained files under `.agents/skills/`, `.agents/memory-bank/`, and `.pi/prompts/`; it does not create, replace, or delete anything in `memory-bank/`. The version and hashes are tracked in `.agents/memory-bank/install-manifest.json`. Repeat the same preview/apply/check sequence for upgrades.

   ```sh
   scripts/install.sh --apply "$project"
   scripts/install.sh --check "$project"
   python3 "$project/.agents/memory-bank/scripts/mb-run.py" status "$project" --json
   ```

5. Keep an existing `memory-bank/workflow.md`. If absent, copy [the adapter template](templates/workflow.md) to that path without overwriting a file, and fill it from actual project evidence: memory files and queues, commands and isolation, code layout, checks, review/commit policies, and living docs. Do not invent test commands or execute the placeholders. Explicitly document any unresolved prerequisites. An installed bundle without an adapter is not yet ready to run tasks.
6. Open a fresh session in the target project. Start with read-only status; verify discovery separately from runner output. Only start a real task on request. For a mutating smoke test, use a disposable project and its own adapter, not the live one.

   | Host | Read-only smoke test | Start when asked |
   | --- | --- | --- |
   | DSH | `/mb-status` | `/mb-go TD-012` |
   | Pi | `/mb-status` | `/mb-go TD-012` |
   | Codex in ChatGPT (local workspace) | `$mb-status` | `$mb-go TD-012` |

   Apply the same host syntax for `mb-gate`, `mb-resume`, and `mb-autopilot`. Test discovery of the Autopilot command without running it; a real batch requires an explicit scope. Do not promise slash commands in hosts that have not registered them. In Pi, authorize project-local files only for a trusted project. In Codex, use an environment with `python3` and the required workspace permissions. State which host was actually tested; loader discovery is not a full agent run.
7. Report the target, `--check` result, whether an adapter was configured, any blockers, and the next invocation in the user's language. Do not commit, push, disable the old plugin, or change global settings implicitly. For rollback, restore only the previous procedures and links; keep new run records separately before considering a state restore. Never alternate old and new runners within a run.

## Maintain the package

- `README.md` is the default English guide; `README.ru.md` is its Russian counterpart. Keep installation steps, examples, compatibility notes, and language-switch links in sync.

- Edit the canonical files here; update targets through the installer, not by patching installed copies. The shipped workflow is independent of historical notes and test fixtures. The pre-existing multilingual backlog parser and non-English test inputs are compatibility coverage, not localized commands or skill text.
- Use Conventional Commits (`type(scope): imperative summary`), and follow [the release guide](docs/releases.md) to bump `release.json`, update the changelog and publish a tag. Do not tag or push without authorization.
- Run `python3 scripts/test-install.py`, `python3 scripts/test-check-updates.py`, `python3 scripts/test-check-backlog.py` and `python3 scripts/test-mb-run.py`. Also preview, apply and check against a disposable project. To test the installed layout, run `MB_TEST_RUNNER=/absolute/path/to/disposable-project/.agents/memory-bank/scripts/mb-run.py python3 scripts/test-mb-run.py`.
