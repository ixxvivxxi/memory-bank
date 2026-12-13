#!/usr/bin/env python3
"""Report stable Memory Bank releases without changing the installation."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


MANIFEST = Path(".agents/memory-bank/install-manifest.json")
TIMEOUT = 30
VERSION = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
TAG = re.compile(r"refs/tags/v" + VERSION)
REPOSITORY = re.compile(
    r"(?:git@github\.com:|https://github\.com/)"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/"
    r"(?!\.{1,2}\.git$)[A-Za-z0-9_.-]{1,100}\.git"
)


class CheckError(Exception):
    pass


def load_release(project):
    try:
        data = json.loads((project / MANIFEST).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CheckError(f"Missing {MANIFEST}; install Memory Bank with the installer.") from exc
    except (OSError, ValueError) as exc:
        raise CheckError(f"Cannot read {MANIFEST}: {exc}") from exc
    schema = data.get("version") if isinstance(data, dict) else None
    if type(schema) is int and schema == 1:
        raise CheckError("Manifest schema 1 has no release metadata; update Memory Bank with the installer.")
    if type(schema) is not int or schema != 2:
        raise CheckError(f"Expected manifest schema 2 in {MANIFEST}.")
    release = data.get("release")
    if not isinstance(release, dict):
        raise CheckError("Manifest schema 2 requires a release object.")
    version, repository = release.get("version"), release.get("repository")
    if not isinstance(version, str) or not re.fullmatch(VERSION, version):
        raise CheckError("release.version must be a stable MAJOR.MINOR.PATCH version.")
    if not isinstance(repository, str) or not REPOSITORY.fullmatch(repository):
        raise CheckError("release.repository must be git@github.com:owner/repo.git or https://github.com/owner/repo.git.")
    if ("checkout_commit" not in release or "checkout_dirty" not in release
            or (release["checkout_commit"] is not None and not isinstance(release["checkout_commit"], str))
            or (release["checkout_dirty"] is not None and type(release["checkout_dirty"]) is not bool)):
        raise CheckError("release.checkout_commit must be a string or null and release.checkout_dirty a boolean or null.")
    return version, repository


def list_tags(repository):
    # Ignore Git configuration that could rewrite the URL, run credential helpers,
    # or use a different SSH command. Do not discover config from the target project.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    ssh = repository.startswith("git@")
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_TERMINAL_PROMPT="0",
        GIT_ALLOW_PROTOCOL="ssh" if ssh else "https",
        GIT_SSH_COMMAND=("ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes "
                         "-o UpdateHostKeys=no -o ConnectTimeout=10 -o ServerAliveInterval=10 "
                         "-o ServerAliveCountMax=1"),
        LC_ALL="C",
    )
    try:
        result = subprocess.run(
            ["git", "-c", "http.followRedirects=false", "ls-remote", "--tags", "--refs", "--", repository],
            cwd=Path(os.path.abspath(os.sep)), env=env, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", errors="replace", timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        raise CheckError(f"GitHub tag lookup timed out after {TIMEOUT} seconds.") from exc
    except FileNotFoundError as exc:
        raise CheckError("Cannot run git; install Git and make it available on PATH.") from exc
    except OSError as exc:
        raise CheckError(f"Cannot run git: {exc}") from exc
    if result.returncode:
        details = result.stderr.strip() or f"exit status {result.returncode}"
        hint = ""
        if ssh:
            hint = (" For private repositories, check that an SSH agent or default SSH key has read access "
                    "and that the GitHub host key is already trusted.")
        raise CheckError(f"GitHub tag lookup failed: {details}.{hint}")
    for line in result.stdout.splitlines():
        _, separator, ref = line.partition("\t")
        match = TAG.fullmatch(ref) if separator else None
        if match:
            yield ref.removeprefix("refs/tags/v")


def version_key(version):
    # Components have no leading zeros; length then ASCII digits is numeric order.
    return tuple((len(part), part) for part in version.split("."))


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")


def main(argv=None):
    parser = ArgumentParser(
        description="Check an installed Memory Bank release against stable GitHub tags (read-only).",
        epilog=("Exit 0 for a successful lookup, including newer releases and no stable tags; exit 1 on failure. "
                "SSH uses known host keys and an SSH agent or default SSH keys, without prompting. "
                "The checker does not download, run, or apply releases."),
    )
    parser.add_argument("project", nargs="?", type=Path, default=Path("."), help="project root (default: current directory)")
    parser.add_argument("--json", action="store_true", help="emit a JSON result, including lookup errors")
    args = parser.parse_args(argv)
    try:
        installed, repository = load_release(args.project)
        latest = max(list_tags(repository), key=version_key, default=None)
        if latest is None:
            status, message = "no_release_tags", "No stable release tags found."
        elif version_key(latest) > version_key(installed):
            status, message = "newer", f"Update available: installed {installed}, latest {latest}."
        elif latest == installed:
            status, message = "same", f"Installed version {installed} matches the latest stable release."
        else:
            status, message = "local_ahead", f"Installed version {installed} is ahead of the latest stable release {latest}."
    except CheckError as exc:
        if args.json:
            print(json.dumps({"status": "error", "error": str(exc)}))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"status": status, "installed_version": installed, "latest_version": latest,
                          "repository": repository}))
    else:
        print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
