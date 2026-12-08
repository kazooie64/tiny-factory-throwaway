"""Resolve a coherent Tiny Factory instruction bundle from an installed plugin."""

import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time


SKILLS = {
    "codex": Path(".agents/skills/tiny-factory"),
    "claude": Path(".claude/skills/tiny-factory"),
}
SUPPORT = (
    "agents/lead.md",
    "agents/member.md",
    "agents/curator.md",
    "docs/knowledge-curator.md",
    "docs/pricing.md",
    "knowledge/README.md",
    "scripts/log_factory_run.py",
    "scripts/token_tracker.py",
    "tracker/README.md",
)


def file_stamp(path):
    stat = path.stat()
    return stat.st_ino, stat.st_size, stat.st_mtime_ns


def read_bundle(package, runtime):
    """Retry if the client replaces or rewrites the package during a read."""
    skill = SKILLS[runtime]
    required = [Path(name) for name in SUPPORT]
    required.append(skill / "instructions.md")
    if runtime == "codex":
        required.extend(
            skill / name for name in (
                "references/codex-runner.md", "references/estimate.md",
                "scripts/estimate.py", "scripts/runtime_forecast.py",
            )
        )
    for _ in range(6):
        try:
            before = package.stat()
            paths = list(required)
            if runtime == "codex":
                fixture = package / "tests/fixtures/native-forecast"
                paths.extend(path.relative_to(package) for path in sorted(fixture.rglob("*")) if path.is_file())
            stamps = {path: file_stamp(package / path) for path in paths}
            files = {path: (package / path).read_bytes() for path in paths}
            if os.path.samestat(before, package.stat()) and all(
                stamp == file_stamp(package / path) for path, stamp in stamps.items()
            ):
                return files
        except (FileNotFoundError, PermissionError):
            pass
        time.sleep(0.1)
    raise ValueError("Could not read a complete installed Tiny Factory bundle. Retry after the plugin update finishes.")


def snapshot(package, runtime, cache):
    files = read_bundle(package, runtime)
    digest = hashlib.sha256()
    for path, content in sorted(files.items()):
        digest.update(path.as_posix().encode() + b"\0" + hashlib.sha256(content).digest())
    revision = digest.hexdigest()
    parent = cache / runtime
    target = parent / revision
    parent.mkdir(parents=True, exist_ok=True)
    if not target.is_dir():
        with tempfile.TemporaryDirectory(prefix=".stage-", dir=parent) as scratch:
            staged = Path(scratch) / "bundle"
            for path, content in files.items():
                destination = staged / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)
            try:
                staged.rename(target)
            except OSError:
                if not target.is_dir():
                    raise
    return {
        "revision": revision,
        "root": str(target),
        "instructions": str(target / SKILLS[runtime] / "instructions.md"),
        "member_brief": str(target / "agents/member.md"),
        "curator_brief": str(target / "agents/curator.md"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, choices=SKILLS)
    parser.add_argument("--package", required=True, type=Path, help="Active package root reported by the client")
    args = parser.parse_args()
    try:
        package = args.package.resolve()
        try:
            bundle = snapshot(package, args.runtime, Path.home() / ".tiny-factory" / "skill-bundles")
        except OSError as exc:
            if not isinstance(exc, PermissionError) and exc.errno != errno.EROFS:
                raise
            cache = Path(tempfile.mkdtemp(prefix="tiny-factory-bundle-"))
            bundle = snapshot(package, args.runtime, cache)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(bundle))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
