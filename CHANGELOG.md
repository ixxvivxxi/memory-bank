# Changelog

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
