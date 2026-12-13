#!/usr/bin/env python3
"""Offline CLI tests for the installed read-only release checker."""

import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).with_name("check-updates.py")
SSH = "git@github.com:ixxvivxxi/memory-bank.git"
HTTPS = "https://github.com/owner/repo.git"
FAKE_GIT = '''#!/bin/sh
printf '%s\n' "$@" > "$FAKE_ARGS"
printf '%s\n' "$PWD" "$GIT_TERMINAL_PROMPT" "$GIT_ALLOW_PROTOCOL" "$GIT_CONFIG_COUNT" "$GIT_SSH_COMMAND" > "$FAKE_ENV"
printf '%s' "$FAKE_TAGS"
printf '%s' "$FAKE_ERROR" >&2
exit "$FAKE_STATUS"
'''


def tags(*names):
    return "".join(f"{'a' * 40}\trefs/tags/{name}\n" for name in names)


class CheckerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "project with spaces"
        bundle = self.project / ".agents/memory-bank"
        self.checker = bundle / "scripts/check-updates.py"
        self.checker.parent.mkdir(parents=True)
        shutil.copyfile(SOURCE, self.checker)
        self.manifest = bundle / "install-manifest.json"
        self.write_manifest()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        git = self.bin / "git"
        git.write_text(FAKE_GIT, encoding="utf-8")
        git.chmod(0o755)
        self.args = self.root / "args"
        self.env = self.root / "env"

    def write_manifest(self, repository=SSH, version="0.1.0"):
        self.manifest.write_text(json.dumps({
            "version": 2,
            "release": {"repository": repository, "version": version,
                        "checkout_commit": None, "checkout_dirty": False},
        }), encoding="utf-8")

    def invoke(self, remote="", error="", status=0, *, default_project=False, as_json=True, with_git=True, extra=()):
        command = [sys.executable, str(self.checker)]
        if not default_project:
            command.append(str(self.project))
        if as_json:
            command.append("--json")
        return subprocess.run(command + list(extra), cwd=self.project, capture_output=True, text=True, timeout=5,
                              env={**os.environ, "PATH": str(self.bin if with_git else self.root),
                                   "FAKE_ARGS": str(self.args), "FAKE_ENV": str(self.env), "FAKE_TAGS": remote,
                                   "FAKE_ERROR": error, "FAKE_STATUS": str(status), "GIT_CONFIG_COUNT": "99"})

    def snapshot(self):
        return {entry.relative_to(self.project): (entry.stat().st_mode, entry.stat().st_mtime_ns,
                                                   entry.read_bytes() if entry.is_file() else None)
                for entry in [self.project, *self.project.rglob("*")]}

    def test_numeric_newer_and_no_project_writes(self):
        before = self.snapshot()
        result = self.invoke(tags("v0.9.9", "v0.10.0", "v1.0.0-rc.1", "v02.0.0", "v3.0.0+build",
                                  "v4.0.0^{}", "5.0.0", "v6.0", "v７.0.0"), default_project=True)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(json.loads(result.stdout), {"status": "newer", "installed_version": "0.1.0",
                                                    "latest_version": "0.10.0", "repository": SSH})
        self.assertEqual(self.args.read_text().splitlines(),
                         ["-c", "http.followRedirects=false", "ls-remote", "--tags", "--refs", "--", SSH])
        cwd, interactive, protocol, config_count, ssh = self.env.read_text().splitlines()
        self.assertNotEqual(cwd, str(self.project))
        self.assertEqual((interactive, protocol, config_count), ("0", "ssh", ""))
        self.assertIn("BatchMode=yes", ssh)

    def test_other_success_states_over_https(self):
        self.write_manifest(repository=HTTPS)
        for remote, state, latest in ((tags("v0.1.0"), "same", "0.1.0"),
                                      (tags("v0.0.10"), "local_ahead", "0.0.10"),
                                      (tags("preview", "v1.0.0-beta"), "no_release_tags", None),
                                      ("", "no_release_tags", None)):
            with self.subTest(state=state):
                result = self.invoke(remote)
                self.assertEqual(result.returncode, 0)
                output = json.loads(result.stdout)
                self.assertEqual((output["status"], output["latest_version"]), (state, latest))
                self.assertEqual(self.env.read_text().splitlines()[2], "https")
                self.assertEqual(self.args.read_text().splitlines()[-1], HTTPS)

    def assert_failure(self, result, text):
        self.assertEqual((result.returncode, result.stderr), (1, ""))
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "error")
        self.assertIn(text, data["error"])

    def test_legacy_and_invalid_manifest_fail_without_git(self):
        for data, message in (({"version": 1}, "update Memory Bank with the installer"),
                              ({"version": True}, "schema 2"), ({"version": 2}, "release object"),
                              ({"version": 2, "release": {"version": "0.1.0", "repository": SSH}},
                               "release.checkout_commit")):
            with self.subTest(data=data):
                self.manifest.write_text(json.dumps(data), encoding="utf-8")
                self.assert_failure(self.invoke(), message)
        self.assertFalse(self.args.exists())

    def test_reject_unsafe_repository_forms_without_git(self):
        for repository in ("file:///tmp/x", "ext::x", "ssh://git@github.com/owner/repo.git",
                           "https://github.com.evil.example/owner/repo.git", "https://github.com:443/owner/repo.git",
                           "https://x@github.com/owner/repo.git", "https://github.com/owner/a/repo.git",
                           "https://github.com/owner/repo.git?x=1", "https://github.com/owner/%2e%2e.git",
                           "https://github.com/../repo.git", "git@github.com:owner/..git", SSH + "\n"):
            with self.subTest(repository=repository):
                self.write_manifest(repository=repository)
                self.assert_failure(self.invoke(), "release.repository")
        self.assertFalse(self.args.exists())

    def test_diagnostics(self):
        self.assert_failure(self.invoke(error="Permission denied (publickey).", status=128), "SSH agent")
        self.assert_failure(self.invoke(with_git=False), "install Git")
        self.assert_failure(self.invoke(error="Repository not found", status=128), "Repository not found")
        result = self.invoke(as_json=False, extra=("--unknown",))
        self.assertEqual(result.returncode, 1)
        self.assertIn("unrecognized arguments", result.stderr)
        result = self.invoke(tags("v0.1.0"), as_json=False)
        self.assertIn("matches the latest stable release", result.stdout)

    def test_timeout_without_waiting(self):
        checker = runpy.run_path(str(SOURCE))
        output = io.StringIO()
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("git", 30)) as run:
            with contextlib.redirect_stdout(output):
                code = checker["main"]([str(self.project), "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(run.call_args.kwargs["timeout"], 30)
        self.assertIn("timed out", json.loads(output.getvalue())["error"])


if __name__ == "__main__":
    unittest.main()
