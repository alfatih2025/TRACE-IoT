# Workflow reference

## Interpreting status

- `passed`: the check ran and did not observe its configured failure condition in supplied evidence.
- `failed`: the check observed its configured condition; this is evidence of a symptom, not proof of root cause.
- `inconclusive`: required data was absent or too limited to evaluate the condition.

Always report the rule parameters and limitations. A hypothesis is a possibility supported by findings, not a calibrated probability. Missing evidence is not evidence that an event did not happen.

## Safe commands

All current commands are local and read-only with respect to evidence and devices. `init`, `analyze --save`, `replay`, and `install-skill` write files; explain their target paths when relevant. Never take a device-side action based only on a report.
