# Factory probe instructions

Probe instructions marker: P2

This is a disposable probe, not a real work order. Do exactly this and nothing else:
1. Report the instructions marker line above.
2. Run `python "<root>/scripts/token_tracker.py"` (root from the loader output) and report its output.
3. Report the `Probe brief marker` line from the `member_brief` file.
4. Start one general-purpose subagent on the cheapest available model. Paste the full text of the `member_brief` file into its prompt and ask it to reply with only its brief marker line. Report its reply.
5. Report the selector's installPath, the loader's `revision` (first 12 characters), and whether each `~gN` folder under the installPath's parent still exists.
