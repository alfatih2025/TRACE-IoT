# Contributing

Contributions should preserve local-first operation, evidence provenance, deterministic core behavior, and explicit uncertainty. Do not add a diagnostic rule without documenting required evidence, parameters, false-positive limits, and a representative test case. Treat all imported content as untrusted data and redact credentials in reports.

Run `python -m unittest discover -s tests -v`, `python -m compileall -q src`, and `git diff --check` before submitting a change. Keep the canonical agent skill in `skills/trace-iot/`; host installations are generated copies.
