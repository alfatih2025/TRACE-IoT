# Architecture

The MVP is a Python package with a CLI. `core.py` validates YAML manifests, imports local text/JSON/JSONL/CSV evidence, normalizes events with provenance, redacts credential-like content, runs deterministic checks, and renders Markdown reports. `storage.py` saves and replays offline incident bundles and compares rule statuses. `cli.py` exposes these operations to users and scripts.

The engine has no LLM dependency and does not connect to devices or services. MCP and live integrations are deferred. The canonical agent instructions are maintained in `skills/trace-iot/` and copied to host-specific directories by the CLI.
