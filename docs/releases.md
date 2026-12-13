# Releases and updates

## Version and source

[`release.json`](../release.json) is the source of truth for the bundle version and upstream repository. The first release is `0.1.0`. Published versions use stable SemVer tags: `vMAJOR.MINOR.PATCH`. A version in the source file is not published until a matching tag exists on the remote. Do not move or reuse a published tag.

This bundle uses three independent version identifiers:

- **Release** (`release.version` in the install manifest): compared with published tags.
- **Manifest format** (`version` in the install manifest): installer bookkeeping. Format 2 adds release provenance and can upgrade a valid format 1 installation.
- **Run state format** (`version` in `.run/`): independent of the installer and release. A bundle upgrade does not rewrite it.

The manifest also records the source repository, checkout commit, whether the source checkout was dirty (if available), and hashes and modes for managed files. A clean checkout is not proof that it is tagged. An exported bundle may have no commit metadata. Use a clean tagged checkout for project installs; a dirty checkout is for development. The checker compares release numbers, not untagged commits.

## Check from a target project

From the target project root:

```sh
python3 .agents/memory-bank/scripts/check-updates.py .
```

This queries the manifest's GitHub repository for stable release tags and compares versions numerically. It does not clone, install, or change the project. Git is required. The public upstream uses HTTPS without credentials. If upgrading an installation that still points to SSH, run the installer once from the new public checkout; it can change transport for the same GitHub repository without touching run state. An unpublished release or a connection failure is not a successful claim that the project is current. Use `--json` for automation; a successful query exits `0` even if an update exists, and a failure exits `1`.

If a newer tag is available, check it out in the trusted **source** repository, inspect its release notes, and use the normal preview/apply/check flow in [AGENTS.md](../AGENTS.md#install-in-another-project). Do not switch a live project while a run is active. The separately named installer `--check` compares a target with the **current local source checkout** and checks for conflicts; it never queries the network. A format 1 installation needs a one-time installer upgrade before the remote checker is present.

## Conventional Commits

Use `type(scope): imperative summary` (scope optional). English examples:

- `feat(installer): record release provenance`
- `feat(updates): check published versions from the target project`
- `fix(runner): preserve state on a refused transition`
- `docs: explain project installation`
- `chore(release): prepare v0.1.0`

Use a breaking-change marker (`!` or a `BREAKING CHANGE:` footer) for incompatible behavior. Choose the next version deliberately: patch for compatible fixes, minor for compatible features, major for incompatible changes after `1.0.0`. Before `1.0.0`, call out breaking changes and bump the minor version for an incompatible release. Do not bump a version for unrelated changes that do not warrant a release.

## Publish a release

1. Review the intended changes and verify the source checkout's upstream URL matches `release.json`. Do not include unrelated edits.
2. Set `release.json` to the intended version. Update [`CHANGELOG.md`](../CHANGELOG.md) with user-facing changes and migration notes. Keep the two README versions aligned.
3. Run all installer, updater and runner tests; smoke-test install and check in a disposable project. Commit with Conventional Commits and ensure the worktree is clean.
4. With explicit publication authorization, tag the exact release commit, e.g. `git tag -a v0.1.0 -m 'Memory Bank v0.1.0'`, then push the intended branch and tag to the verified remote. Pushing only the branch does not publish a discoverable release.
5. After publication, run the installed update checker using an environment that can read the remote and confirm that it sees the new tag. If something is wrong after publication, publish a corrected version rather than rewriting the tag.
