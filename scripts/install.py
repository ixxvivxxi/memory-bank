#!/usr/bin/env python3
"""Install the Memory Bank project bundle using only the Python standard library."""

import argparse
from contextlib import contextmanager
from errno import EINVAL
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import uuid


SOURCE = Path(__file__).resolve().parents[1]
MANIFEST = ".agents/memory-bank/install-manifest.json"
COMMANDS = ("go", "status", "gate", "resume", "autopilot")
EXECUTABLES = ("mb-run.py", "check-backlog.py", "check-updates.py")
SEMVER = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
REPOSITORY = re.compile(
    r"(?:git@github\.com:|https://github\.com/)"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/"
    r"(?!\.{1,2}\.git$)[A-Za-z0-9_.-]{1,100}\.git"
)
COMMIT = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(file):
    data, mode = file
    return {"sha256": digest(data), "mode": mode}


def load_bundle():
    sources = {}
    skills = (SOURCE / "skills").glob("mb-*")
    for skill in sorted(skills):
        sources[f".agents/skills/{skill.name}/SKILL.md"] = skill / "SKILL.md"
    for command in COMMANDS:
        skill = f"mb-{command}"
        dest = f".agents/skills/{skill}/SKILL.md"
        sources[dest] = SOURCE / "skills" / skill / "SKILL.md"
        prompt = f"prompts/{skill}.md"
        sources[f".pi/{prompt}"] = SOURCE / prompt
    schemas = (SOURCE / "schemas").glob("*.json")
    for schema in sorted(schemas):
        sources[f".agents/memory-bank/schemas/{schema.name}"] = schema
    for name in ("routes.json", "run.schema.json", "review.schema.json"):
        sources[f".agents/memory-bank/schemas/{name}"] = SOURCE / "schemas" / name
    executables = {f".agents/memory-bank/scripts/{name}": SOURCE / "scripts" / name
                   for name in EXECUTABLES}
    sources.update(executables)
    return {dest: (path.read_bytes(), 0o755 if dest in executables else 0o644)
            for dest, path in sorted(sources.items())}


class Conflict(Exception):
    pass


@contextmanager
def directory(root_fd, parts, create=False):
    """Walk real directories relative to an open root; never follow links."""
    fd = os.dup(root_fd)
    walked = []
    try:
        for part in parts:
            walked.append(part)
            try:
                child = os.open(part, DIR_FLAGS, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, dir_fd=fd)
                except FileExistsError:
                    pass
                child = os.open(part, DIR_FLAGS, dir_fd=fd)
            except NotADirectoryError as exc:
                location = "/".join(walked)
                info = os.stat(part, dir_fd=fd, follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode):
                    target = os.readlink(part, dir_fd=fd)
                    raise Conflict(f"symlink at {location} -> {target}") from exc
                raise Conflict(f"not a directory: {location}") from exc
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def read_at(parent, name):
    try:
        info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode):
        raise Conflict(f"symlink -> {os.readlink(name, dir_fd=parent)}")
    if not stat.S_ISREG(info.st_mode):
        raise Conflict("not a regular file")
    with os.fdopen(os.open(name, FILE_FLAGS, dir_fd=parent), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode):
            raise Conflict("not a regular file")
        return stream.read(), stat.S_IMODE(opened.st_mode)


def snapshot(project, relative):
    *parts, name = relative.split("/")
    try:
        with directory(project, parts) as parent:
            return read_at(parent, name)
    except FileNotFoundError:
        return None


def put(project, relative, before, after):
    *parts, name = relative.split("/")
    with directory(project, parts, create=True) as parent:
        temp = f".mb-install-{uuid.uuid4().hex}"
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(after[0])
                os.fchmod(stream.fileno(), after[1])
            if read_at(parent, name) != before:
                raise Conflict(f"{relative}: changed since planning")
            if before is None:
                # Publishing with a hard link, unlike rename, cannot clobber a newcomer.
                os.link(temp, name, src_dir_fd=parent, dst_dir_fd=parent,
                        follow_symlinks=False)
            else:
                os.replace(temp, name, src_dir_fd=parent, dst_dir_fd=parent)
        finally:
            try:
                os.unlink(temp, dir_fd=parent)
            except FileNotFoundError:
                pass


def release_identity(data):
    version, repository = data["version"], data["repository"]
    if not SEMVER.fullmatch(version) or not REPOSITORY.fullmatch(repository):
        raise ValueError("expected a stable version and GitHub repository URL")
    return version, repository


def load_release():
    try:
        data = json.loads((SOURCE / "release.json").read_bytes())
        version, repository = release_identity(data)
    except (ValueError, KeyError, TypeError) as exc:
        raise Conflict(f"invalid release.json: {exc}") from exc
    commit = dirty = None
    try:
        env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
        repo_root = subprocess.check_output(
            ["git", "-C", str(SOURCE), "rev-parse", "--show-toplevel"],
            env=env, stderr=subprocess.DEVNULL, text=True, timeout=5).strip()
        if Path(repo_root).resolve() == SOURCE:
            revision = subprocess.check_output(
                ["git", "-C", str(SOURCE), "rev-parse", "--verify", "HEAD"],
                env=env, stderr=subprocess.DEVNULL, text=True, timeout=5).strip()
            if COMMIT.fullmatch(revision):
                commit = revision
                dirty = bool(subprocess.check_output(
                    ["git", "-C", str(SOURCE), "status", "--porcelain", "--untracked-files=normal"],
                    env=env, stderr=subprocess.DEVNULL, timeout=5))
    except (OSError, subprocess.SubprocessError):
        pass  # An exported bundle may not have a Git checkout.
    return {"version": version, "repository": repository, "checkout_commit": commit, "checkout_dirty": dirty}


def manifest(files, release=None):
    result = {"version": 1 if release is None else 2, "bundle_sha256": digest(encoded(files)), "files": files}
    if release is not None:
        result["release"] = release
    return result


def parse_manifest(existing):
    if existing is None:
        return {}, None
    try:
        data = json.loads(existing[0])
        files = data["files"]
        version = data["version"]
        if type(version) is not int or version not in (1, 2) or not isinstance(files, dict):
            raise ValueError
        release = data["release"] if version == 2 else None
        if version == 2:
            release_identity(release)
            if set(release) != {"version", "repository", "checkout_commit", "checkout_dirty"}:
                raise ValueError
            commit, dirty = release["checkout_commit"], release["checkout_dirty"]
            if (commit is not None and not COMMIT.fullmatch(commit)) or (dirty is not None and type(dirty) is not bool):
                raise ValueError
        if data != manifest(files, release):
            raise ValueError
        executable_paths = {f".agents/memory-bank/scripts/{name}" for name in EXECUTABLES}
        for path, entry in files.items():
            allowed = path in executable_paths or re.fullmatch(
                r"(?:\.agents/skills/mb-[^/]+/SKILL\.md|\.agents/memory-bank/schemas/[^/]+\.json|"
                r"\.pi/prompts/mb-[^/]+\.md)", path)
            if (not allowed
                    or "\0" in path or str(PurePosixPath(path)) != path
                    or set(entry) != {"sha256", "mode"}
                    or not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"])
                    or type(entry["mode"]) is not int or entry["mode"] not in (0o644, 0o755)):
                raise ValueError
        return files, release
    except (ValueError, KeyError, TypeError) as exc:
        raise Conflict(f"{MANIFEST}: unrecognized or invalid install manifest") from exc


def legacy_links(project, project_path, skills, apply=False):
    """List or remove only old directory symlinks to their exact source skill."""
    found = set()
    blocked = False
    try:
        with directory(project, (".agents", "skills")) as parent:
            for name in sorted(skills):
                try:
                    target = os.readlink(name, dir_fd=parent)
                except FileNotFoundError:
                    continue
                except OSError as exc:
                    # readlink returns EINVAL for existing non-links.
                    if exc.errno == EINVAL:
                        continue
                    raise
                found.add(f".agents/skills/{name}/SKILL.md")
                path = f".agents/skills/{name}"
                try:
                    expected = SOURCE / "skills" / name
                    target_path = project_path / ".agents/skills" / target
                    resolved = target_path.resolve(strict=True)
                    owned = expected.is_dir() and not expected.is_symlink() and resolved == expected
                except (OSError, RuntimeError):
                    owned = False
                if not owned:
                    print(f"  FOREIGN LINK  {path} -> {target} (kept)")
                    blocked = True
                elif apply:
                    if os.readlink(name, dir_fd=parent) != target:
                        raise Conflict(f"{path}: changed since planning")
                    os.unlink(name, dir_fd=parent)
                    print(f"  UNLINKED  {path} -> {target}")
                else:
                    print(f"  LEGACY LINK  {path} -> {target}")
    except FileNotFoundError:
        pass
    return found, blocked


def install(project, bundle, release, args, legacy):
    current_manifest = snapshot(project, MANIFEST)
    previous, installed_release = parse_manifest(current_manifest)
    def repository_slug(url):
        return url.removeprefix("git@github.com:").removeprefix("https://github.com/").casefold()

    if installed_release and repository_slug(installed_release["repository"]) != repository_slug(release["repository"]):
        raise Conflict("installed repository differs from this bundle's source; resolve explicitly")
    installed_version = installed_release["version"] if installed_release else "unversioned"
    print(f"  Release: {installed_version} -> {release['version']} ({release['repository']})")
    if release["checkout_dirty"]:
        print("  Source checkout has uncommitted changes; this is a development install.")
    desired = dict(previous)
    changes = []
    blocked = bool(legacy)
    for path in sorted(bundle.keys() | previous.keys()):
        if path in legacy:
            continue  # Reported separately; never traverse a legacy or foreign link.
        try:
            current = snapshot(project, path)
            if path in previous:
                if current is None or fingerprint(current) != previous[path]:
                    raise Conflict("managed file deleted or locally modified")
            elif current is not None:
                raise Conflict("unmanaged file (not adopted even if identical)")
            if path not in bundle:
                print(f"  RETAIN  {path} (no longer shipped; not removed)")
                continue
            wanted = bundle[path]
            desired[path] = fingerprint(wanted)
            if current == wanted:
                continue
            print(f"  {'UPDATE' if current else 'CREATE'}  {path}")
            changes.append((path, current, wanted))
        except Conflict as exc:
            print(f"  CONFLICT  {path}: {exc}")
            blocked = True
    if blocked:
        print("  No changes: resolve conflicts before applying.")
        return 1
    if (installed_release and installed_version == release["version"] and previous == desired
            and installed_release["repository"] == release["repository"]):
        wanted_manifest = current_manifest  # Keep the original provenance of identical content.
    else:
        wanted_manifest = (encoded(manifest(desired, release)), 0o644)
    if current_manifest != wanted_manifest:
        print(f"  {'UPDATE' if current_manifest else 'CREATE'}  {MANIFEST}")
        changes.append((MANIFEST, current_manifest, wanted_manifest))
    if not changes:
        print("  Up to date.")
    elif args.apply:
        for path, before, after in changes:
            put(project, path, before, after)
        print("  Applied.")
    elif not args.check:
        print("  Preview only; run with --apply to write files.")
    return int(args.check and bool(changes))


def main():
    parser = argparse.ArgumentParser(prog="scripts/install.sh", description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="write files; default is preview only")
    mode.add_argument("--check", action="store_true", help="verify installation; never write")
    parser.add_argument("--unlink", action="store_true",
                        help="only report legacy skill links; with --apply remove confirmed links")
    parser.add_argument("project", nargs="+", type=Path, help="existing project directory")
    args = parser.parse_args()
    if args.check and args.unlink:
        parser.error("--check cannot be combined with --unlink (use --unlink alone to preview)")
    try:
        bundle = {} if args.unlink else load_bundle()
        release = None if args.unlink else load_release()
        skills = {path.name for path in (SOURCE / "skills").glob("mb-*")}
    except (OSError, Conflict) as exc:
        print(f"Cannot load installation sources: {exc}", file=sys.stderr)
        return 1
    result = 0
    root_fd = os.open("/", DIR_FLAGS)
    try:
        for project_path in args.project:
            project_path = project_path.absolute()
            print(f"== {project_path}")
            try:
                with directory(root_fd, project_path.parts[1:]) as project:
                    fcntl.flock(project, fcntl.LOCK_EX if args.apply else fcntl.LOCK_SH)
                    legacy, foreign = legacy_links(project, project_path, skills,
                                                   apply=args.unlink and args.apply)
                    if args.unlink:
                        if not legacy:
                            print("  No legacy skill links found.")
                        result |= int(foreign)
                    else:
                        result |= install(project, bundle, release, args, legacy)
            except (OSError, Conflict) as exc:
                print(f"  CONFLICT  {exc}")
                result = 1
    finally:
        os.close(root_fd)
    return result


if __name__ == "__main__":
    sys.exit(main())
