#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parent
MANIFEST = ".agents/memory-bank/install-manifest.json"
RUNNER = ".agents/memory-bank/scripts/mb-run.py"
BACKLOG_CHECK = ".agents/memory-bank/scripts/check-backlog.py"
UPDATE_CHECK = ".agents/memory-bank/scripts/check-updates.py"
REPOSITORY = "git@github.com:ixxvivxxi/memory-bank.git"
GO_SKILL = ".agents/skills/mb-go/SKILL.md"
COMMANDS = ("go", "status", "gate", "resume", "autopilot")


class InstallerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.source = self.base / "source checkout"
        self.project = self.base / "target project"
        self.project.mkdir()
        (self.source / "scripts").mkdir(parents=True)
        for name in ("install.sh", "install.py"):
            shutil.copy2(SCRIPTS / name, self.source / "scripts" / name)
        self.metadata = self.make(self.source / "release.json", json.dumps({"version": "0.1.0", "repository": REPOSITORY}))
        self.samples = {RUNNER: "scripts/mb-run.py", BACKLOG_CHECK: "scripts/check-backlog.py", UPDATE_CHECK: "scripts/check-updates.py"}
        for name in ("routes.json", "run.schema.json", "review.schema.json", "extra.json"):
            self.samples[f".agents/memory-bank/schemas/{name}"] = f"schemas/{name}"
        for command in COMMANDS:
            prompt = f"prompts/mb-{command}.md"
            self.samples[f".pi/{prompt}"] = prompt
        for command in (*COMMANDS, "other"):
            skill = f"skills/mb-{command}/SKILL.md"
            self.samples[f".agents/{skill}"] = skill
        for path in self.samples.values():
            self.make(self.source / path, path)

    def make(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def install(self, *args, project=None, code=0):
        result = subprocess.run([self.source / "scripts/install.sh", *args,
                                 project if project is not None else self.project],
                                cwd=self.base, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_preview_install_check_idempotency_and_self_containment(self):
        workflow = self.make(self.project / "memory-bank/workflow.md", "project-specific")
        run = self.make(self.project / "memory-bank/.run/TD-001.json", "state")
        times = [path.stat().st_mtime_ns for path in (workflow, run)]
        self.assertIn("Preview only", self.install())
        self.install("--check", code=1)
        self.assertEqual(sorted(p.name for p in self.project.iterdir()), ["memory-bank"])
        self.assertIn("Applied", self.install("--apply"))
        manifest_path = self.project / MANIFEST
        data = json.loads(manifest_path.read_bytes())
        self.assertEqual(data["version"], 2)
        self.assertEqual(data["release"], {"version": "0.1.0", "repository": REPOSITORY,
                                          "checkout_commit": None, "checkout_dirty": None})
        self.assertRegex(data["bundle_sha256"], r"^[a-f0-9]{64}$")
        self.assertEqual(set(data["files"]), set(self.samples))
        installed = [manifest_path]
        for dest, src in self.samples.items():
            path = self.project / dest
            installed.append(path)
            self.assertFalse(path.is_symlink())
            self.assertEqual(path.read_bytes(), (self.source / src).read_bytes())
            self.assertEqual(data["files"][dest]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            mode = 0o755 if dest in (RUNNER, BACKLOG_CHECK, UPDATE_CHECK) else 0o644
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)
            self.assertEqual(data["files"][dest]["mode"], mode)
        installed_times = [path.stat().st_mtime_ns for path in installed]
        self.assertIn("Up to date", self.install("--check"))
        self.assertIn("Up to date", self.install("--apply"))
        self.assertEqual([path.stat().st_mtime_ns for path in installed], installed_times)
        self.assertEqual([path.stat().st_mtime_ns for path in (workflow, run)], times)
        self.assertEqual(workflow.read_text(), "project-specific")
        self.assertEqual(run.read_text(), "state")
        (self.source / self.samples[GO_SKILL]).unlink()
        self.assertEqual((self.project / GO_SKILL).read_text(), self.samples[GO_SKILL])

    def test_upgrade_uses_previous_hash_and_does_not_prune(self):
        self.install("--apply")
        old = json.loads((self.project / MANIFEST).read_bytes())
        self.make(self.source / self.samples[GO_SKILL], "new upstream")
        (self.source / "schemas/extra.json").unlink()
        result = self.install()
        self.assertIn(f"UPDATE  {GO_SKILL}", result)
        self.assertIn("RETAIN", result)
        self.assertNotEqual((self.project / GO_SKILL).read_text(), "new upstream")
        self.install("--apply")
        self.assertEqual((self.project / GO_SKILL).read_text(), "new upstream")
        self.assertNotEqual(json.loads((self.project / MANIFEST).read_bytes())["bundle_sha256"],
                            old["bundle_sha256"])
        self.assertTrue((self.project / ".agents/memory-bank/schemas/extra.json").is_file())
        self.install("--check")

    def test_upgrade_v1_manifest_without_replacing_unchanged_files(self):
        self.install("--apply")
        path = self.project / MANIFEST
        data = json.loads(path.read_bytes())
        data.pop("release")
        data["version"] = 1
        data["files"].pop(UPDATE_CHECK)
        (self.project / UPDATE_CHECK).unlink()
        encoded_files = (json.dumps(data["files"], sort_keys=True, indent=2) + "\n").encode()
        data["bundle_sha256"] = hashlib.sha256(encoded_files).hexdigest()
        path.write_text(json.dumps(data))
        installed_skill = self.project / GO_SKILL
        before = installed_skill.stat().st_mtime_ns
        self.install("--check", code=1)
        self.install("--apply")
        self.assertEqual(installed_skill.stat().st_mtime_ns, before)
        self.assertEqual(json.loads(path.read_bytes())["version"], 2)
        self.assertTrue((self.project / UPDATE_CHECK).is_file())
        self.install("--check")

    def test_version_bump_updates_metadata_even_without_content_changes(self):
        self.install("--apply")
        path = self.project / MANIFEST
        old = json.loads(path.read_bytes())
        self.metadata.write_text(json.dumps({"version": "0.1.1", "repository": REPOSITORY}))
        self.install("--check", code=1)
        self.install("--apply")
        new = json.loads(path.read_bytes())
        self.assertEqual(new["release"]["version"], "0.1.1")
        self.assertEqual(new["bundle_sha256"], old["bundle_sha256"])

    def test_same_repository_can_switch_to_https_but_a_different_slug_cannot(self):
        self.install("--apply")
        path = self.project / MANIFEST
        public = "https://github.com/ixxvivxxi/memory-bank.git"
        self.metadata.write_text(json.dumps({"version": "0.1.0", "repository": public}))
        self.install("--apply")
        self.assertEqual(json.loads(path.read_bytes())["release"]["repository"], public)
        before = path.read_bytes()
        self.metadata.write_text(json.dumps({"version": "0.1.1", "repository": "https://github.com/other/memory-bank.git"}))
        self.assertIn("installed repository differs", self.install("--apply", code=1))
        self.assertEqual(path.read_bytes(), before)

    def test_unmanaged_identical_file_blocks_apply_without_partial_writes(self):
        self.make(self.project / GO_SKILL, self.samples[GO_SKILL])
        self.assertIn("unmanaged file", self.install("--apply", code=1))
        self.assertFalse((self.project / MANIFEST).exists())
        self.assertFalse((self.project / ".pi").exists())

    def test_managed_content_mode_and_deletion_are_local_changes(self):
        self.install("--apply")
        managed = self.project / GO_SKILL
        self.make(self.source / self.samples[RUNNER], "new runner")
        original_manifest = (self.project / MANIFEST).read_bytes()
        for edit in (lambda: managed.write_text("local edit"), lambda: managed.chmod(0o600), managed.unlink):
            with self.subTest(edit=edit):
                self.make(managed, self.samples[GO_SKILL]).chmod(0o644)
                edit()
                result = self.install("--apply", code=1)
                self.assertIn("managed file deleted or locally modified", result)
                self.assertEqual((self.project / MANIFEST).read_bytes(), original_manifest)
                self.assertEqual((self.project / RUNNER).read_text(), self.samples[RUNNER])

    def test_legacy_and_foreign_links_are_not_overwritten(self):
        skills = self.project / ".agents/skills"
        skills.mkdir(parents=True)
        own = skills / "mb-go"
        own.symlink_to("../../../source checkout/skills/mb-go")
        foreign = skills / "mb-gate"
        foreign.symlink_to(self.source / "skills/mb-status")
        broken = skills / "mb-resume"
        broken.symlink_to("not-there")
        output = self.install("--apply", code=1)
        self.assertIn("LEGACY LINK", output)
        self.assertEqual(output.count("FOREIGN LINK"), 2)
        self.assertFalse((self.project / MANIFEST).exists())
        self.install("--unlink", code=1)
        self.assertTrue(own.is_symlink())
        self.install("--unlink", "--apply", code=1)
        self.assertFalse(own.is_symlink())
        self.assertTrue(foreign.is_symlink())
        self.assertTrue(broken.is_symlink())
        self.assertEqual((self.source / self.samples[GO_SKILL]).read_text(), self.samples[GO_SKILL])

    def test_parent_and_leaf_symlinks_are_never_followed(self):
        outside = self.base / "outside"
        outside.mkdir()
        for dest in (".agents", ".pi/prompts", RUNNER, MANIFEST):
            with self.subTest(dest=dest):
                project = self.base / dest.replace("/", "_").lstrip(".")
                link = project / dest
                link.parent.mkdir(parents=True)
                link.symlink_to(outside / "missing")
                self.assertIn("symlink", self.install("--apply", project=project, code=1))
                self.assertTrue(link.is_symlink())
                self.assertEqual(list(outside.iterdir()), [])
        alias = self.base / "alias"
        alias.symlink_to(self.project)
        self.assertIn("symlink", self.install("--apply", project=alias, code=1))
        self.assertEqual(list(self.project.iterdir()), [])

    def test_multiple_projects_isolate_conflicts(self):
        other = self.base / "second project"
        other.mkdir()
        self.make(self.project / GO_SKILL, "unmanaged skill")
        self.install("--apply", other, code=1)
        self.assertTrue((other / MANIFEST).is_file())
        self.assertFalse((self.project / MANIFEST).exists())
        self.assertEqual((self.project / GO_SKILL).read_text(), "unmanaged skill")

    def test_bad_manifest_and_incomplete_source_block_install(self):
        path = self.make(self.project / MANIFEST, '{"version": 2}')
        self.assertIn("invalid install manifest", self.install("--apply", code=1))
        self.assertEqual(path.read_text(), '{"version": 2}')
        self.assertFalse((self.project / ".pi").exists())
        (self.source / "prompts/mb-go.md").unlink()
        self.assertIn("Cannot load installation sources", self.install("--apply", code=1))


if __name__ == "__main__":
    unittest.main()
