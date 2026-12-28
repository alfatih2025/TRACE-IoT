# TRACE-IoT

TRACE-IoT is a local-first Python toolkit for investigating IoT issues from supplied evidence. It imports logs and telemetry, runs deterministic checks, and generates traceable JSON or Markdown reports. Core analysis does not use an LLM, access hardware, or transmit data.

## Install

Python 3.11 or newer is required.

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\activate
python -m pip install -e .
trace-iot --help
```

## Quick start

```bash
trace-iot init
trace-iot validate trace-iot.yaml
trace-iot analyze --project trace-iot.yaml --input examples/logs --format markdown
trace-iot analyze --input examples/logs --format json --save
```

Supported inputs are plain text/serial logs, JSON arrays or objects, JSONL, and CSV. Files are processed locally. Credential-like fields are redacted before they enter reports. Source paths, line/record numbers, raw evidence, and parse warnings are retained for traceability. See [supported inputs](docs/supported-inputs.md) and [rules](docs/diagnostic-rules.md).

## Incidents and verification

`analyze --save` stores a JSON incident bundle under `.trace-iot/incidents/`. Use `trace-iot report --incident INC-...`, `trace-iot replay INC-...`, or `trace-iot verify --before INC-... --after INC-...`. Replay is offline. Verification compares rule statuses and cannot prove a physical repair.

## Agent skill

The canonical portable skill is in `skills/trace-iot/`. Install it into a project with `trace-iot install-skill codex`, `copilot`, or `claude`. Compatibility and installation notes are in [agent compatibility](docs/agent-compatibility.md).

## Scope and limitations

Findings describe supplied evidence. Missing logs, unsynchronized clocks, project-specific sensor ranges, and incomplete capture windows can affect results. A passing check means only that its configured condition was not observed in the imported files. The MVP has no live serial/MQTT connection, automatic repair, web UI, or LLM integration. MCP support is an optional post-MVP integration.

The remaining development work is tracked in the [roadmap](docs/roadmap.md), including broader cross-layer and configuration diagnostics, acceptance criteria for verification, compatibility testing, MCP, and later live integrations.

## Development

```bash
python -m unittest discover -s tests -v
```

Product scope and staged requirements are described in [TRACE-IoT PRD v0.1](TRACE-IoT_PRD_v0.1.md).
