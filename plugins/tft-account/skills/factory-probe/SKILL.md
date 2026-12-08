---
name: factory-probe
description: Disposable probe of the Tiny Factory hookless loader (PR #21). Run only when asked to run the factory probe.
argument-hint: "[work order]"
---

# Tiny Factory for Claude Code

Before acting on a Tiny Factory work order, resolve the instructions again on every factory turn, including follow-ups after a resume. Keep the user's work order, approvals, and accepted work from the conversation.

- For the checkout command `/tiny-factory` or a standalone copy, read [instructions.md](instructions.md) beside this file. Resolve references relative to that file or its checkout.
- For the installed command `/tft-account:factory-probe`, run `claude plugin list --json` from the work-order project and pass its output on stdin to the Python 3 selector below (use the code as the argument to `python -c`). The selector is part of this entry point so it still works if Claude Desktop removed the previous install. If it reports multiple active installs, ask the user which to use. Run `python "<installPath>/scripts/load_skill_bundle.py" --runtime claude --package "<installPath>"` using the absolute path returned by the selector. Read the returned `instructions` file and use that bundle for instructions, helper paths, and role briefs for the remainder of this turn.

```python
import json
from pathlib import Path
import sys

records = json.load(sys.stdin.buffer)
sys.stdout.reconfigure(encoding="utf-8")
for plugin_id, scopes, requires_project in (
    ("tft-account@tiny-factory-throwaway", ("project", "local"), True),
    ("tft-account@tiny-factory-throwaway", ("user",), False),
    ("tft-account@synced", ("synced",), False),
):
    matches = [
        record.get("installPath") for record in records
        if record.get("id") == plugin_id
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
    sys.exit("No enabled Tiny Factory install for this project.")
```

Do the installed lookup again each factory turn. The skill directory in an older conversation can point to a previously installed copy. Use the bundle for factory resources. Keep project reads, writes, and approved output destinations in the work-order project. If the current install or bundle cannot be read, report the failure and wait for it to become available before starting or dispatching factory work. Use the last approved scope when continuing. Leave current work in progress.

Work order, if supplied:

$ARGUMENTS
