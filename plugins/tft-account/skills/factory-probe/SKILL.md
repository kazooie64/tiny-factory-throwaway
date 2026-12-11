---
name: factory-probe
description: Disposable probe of the Tiny Factory hookless loader (PR #21). Run only when asked to run the factory probe.
argument-hint: "[work order]"
---

# Tiny Factory for Claude Code

Before acting on a Tiny Factory work order, resolve the instructions again on every factory turn, including follow-ups after a resume. Keep the user's work order, approvals, and accepted work from the conversation.

- For the checkout command `/tiny-factory` or a standalone copy, read [instructions.md](instructions.md) beside this file. Resolve references relative to that file or its checkout.
- For the installed skill, run `claude plugin list --json` from the work-order project and pass its output on stdin to the Python 3 selector below (use the code as the argument to `python -c`). Pass Claude's own **Base directory for this skill**, when supplied, as the first argument after the code. Use only the base provided with the loaded skill. If the CLI is unavailable and Claude supplied that base, pass `[]` on stdin. If the selector reports multiple active installs, ask the user which to use. Run `python "<package>/scripts/load_skill_bundle.py" --runtime claude --package "<package>"` using the absolute package path returned by the selector. Read the returned `instructions` file and use that bundle for instructions, helper paths, and role briefs for the remainder of this turn.

```python
import json
from pathlib import Path
import re
import sys


def current_synced_base(base):
    # The CLI's synced copies alternate between name and name~gN folders.
    # The bucket manifest names the current generation.
    for package in base.parents[:3]:
        bucket = package.parent
        manifest = bucket / "manifest.json"
        if bucket.parent.name.lower() != "synced" or not manifest.is_file():
            continue
        name = re.sub(r"~g\d+$", "", package.name)
        try:
            plugins = json.loads(manifest.read_bytes()).get("plugins", [])
        except (OSError, ValueError, AttributeError):
            return base
        for plugin in plugins:
            if isinstance(plugin, dict) and plugin.get("name") == name:
                generation = plugin.get("generation") or 1
                if not isinstance(generation, int):
                    return base
                folder = name if generation <= 1 else f"{name}~g{generation}"
                current = bucket / folder / base.relative_to(package)
                return current if (current / "SKILL.md").is_file() else base
        return base
    return base


records = json.load(sys.stdin.buffer)
sys.stdout.reconfigure(encoding="utf-8")
for scopes, requires_project in (
    (("project", "local"), True),
    (("user",), False),
):
    matches = [
        record.get("installPath") for record in records
        if record.get("id") == "tft-account@tiny-factory-throwaway"
        and record.get("scope") in scopes
        and record.get("enabled") is True
        and (not requires_project or record.get("projectEnabled") is True)
    ]
    if not matches:
        continue
    if len(matches) != 1:
        sys.exit("Multiple active Tiny Factory installs at the selected scope.")
    path = matches[0]
    if not isinstance(path, str) or not Path(path).is_absolute():
        sys.exit("Tiny Factory's active install has no absolute package path.")
    print(path)
    break
else:
    if len(sys.argv) > 1:
        base = Path(sys.argv[1])
        if base.is_absolute():
            base = current_synced_base(base)
        if base.is_absolute() and (base / "SKILL.md").is_file():
            for package in base.parents[:3]:
                manifest = package / ".claude-plugin" / "plugin.json"
                if manifest.is_file():
                    if json.loads(manifest.read_bytes()).get("name") != "tft-account":
                        sys.exit("The loaded skill belongs to a different plugin.")
                    if not (package / "scripts/load_skill_bundle.py").is_file():
                        sys.exit("The loaded Tiny Factory plugin has no bundle loader. Retry after the update.")
                    print(package)
                    sys.exit(0)
    sys.exit("No enabled Tiny Factory marketplace install or usable loaded skill base.")
```

Do the installed lookup again each factory turn. The skill directory in an older conversation can point to a previously installed copy. For a copy the CLI synced from claude.ai, the selector follows the sync manifest to the current copy. Use the bundle for factory resources. Keep project reads, writes, and approved output destinations in the work-order project. If the current install or bundle cannot be read, report the failure and wait for it to become available before starting or dispatching factory work. Use the last approved scope when continuing. Leave current work in progress.

Work order, if supplied:

$ARGUMENTS
