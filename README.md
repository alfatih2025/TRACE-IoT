# TRACE-IoT

TRACE-IoT is a local-first Python toolkit for investigating IoT issues from project manifests, logs, and telemetry files. It normalizes supplied evidence, runs deterministic checks, and produces reports that link findings back to source records. The core workflow runs without an LLM, hardware connection, or network access.

> **Current status:** initial CLI MVP. It helps investigate supplied evidence; it does not automatically find every fault, prove a physical root cause, or repair a device.

## What is available now

- Python 3.11+ package and `trace-iot` command-line interface.
- YAML manifest creation and validation, including schema version, project name/timezone, component IDs, links, sensor ranges, and telemetry settings.
- Local import of plain text/serial logs, JSON objects and arrays, JSON Lines, and CSV. Directory inputs are scanned recursively for supported file extensions.
- Normalized evidence with source path and line/record number, timestamp quality, event ID, input hashes, parse warnings, and credential-like value redaction.
- Deterministic rules for MQTT publish failures, repeated connection events, backward timestamps, telemetry range, constant readings, invalid values, sampling gaps, configured rate of change, malformed JSON payloads, and configured required payload fields.
- Component-link correlation using shared identifiers or an explicitly labeled approximate timestamp window.
- JSON and Markdown reports with status, evidence references, parameters, limitations, and suggested next checks.
- Offline incident saving, report rendering, replay, and comparison of baseline/post-change rule statuses.
- Canonical portable Agent Skill and installer targets for Codex, GitHub Copilot, and Claude Code.
- Example project/evidence, JSON Schemas, tests, and documentation.

See [diagnostic rules](docs/diagnostic-rules.md) for current rule behavior and limits.

## Installation

Python 3.11 or newer is required. Install from a checkout:

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\activate
python -m pip install -e .
trace-iot --help
```

The core dependencies are PyYAML and tzdata. TRACE-IoT does not require a GPU or an LLM API key.

## Quick start

```bash
# Create a starter manifest (will not overwrite an existing file)
trace-iot init

# Validate it
trace-iot validate trace-iot.yaml

# Analyze an evidence directory and print a readable report
trace-iot analyze --project trace-iot.yaml --input ./logs --format markdown

# Produce machine-readable output and save an incident bundle
trace-iot analyze --project trace-iot.yaml --input ./logs --format json --save
```

The repository also includes a sample manifest at [`examples/projects/trace-iot.yaml`](examples/projects/trace-iot.yaml) and sample evidence under [`examples/logs/`](examples/logs/):

```bash
trace-iot validate examples/projects/trace-iot.yaml
trace-iot analyze --project examples/projects/trace-iot.yaml --input examples/logs --format markdown
```

## CLI reference

```text
trace-iot init [--path PATH]
trace-iot validate MANIFEST
trace-iot analyze --input PATH [PATH ...] [--project MANIFEST]
                    [--format markdown|json] [--output PATH] [--save]
                    [--constant-min-samples N] [--reconnect-threshold N]
trace-iot report --incident INCIDENT_ID [--format markdown|json] [--output PATH]
trace-iot replay INCIDENT_ID [--format markdown|json]
trace-iot verify --before INCIDENT_ID --after INCIDENT_ID [--output PATH]
trace-iot install-skill codex|copilot|claude [--project PATH]
```

`analyze` needs at least one `--input`. A project manifest is optional; without it, project-specific ranges and intervals are unknown and rules that need those values can be inconclusive. `--output` writes a report file. `--save` writes an incident bundle beneath `.trace-iot/incidents/`. `replay` creates a new incident and preserves the earlier one. `verify` writes JSON to standard output unless `--output` is given.

## Project manifest

The manifest is YAML with schema version `1.0`, a project name, optional timezone, component list, links, and telemetry settings. Component IDs must be unique; link endpoints must refer to declared components. Example:

```yaml
schema_version: "1.0"
project:
  name: greenhouse-demo
  timezone: Asia/Jakarta
components:
  - id: node-01
    type: device
    platform: esp32
  - id: soil-01
    type: sensor
    connected_to: node-01
    expected_range:
      min: 0
      max: 4095
  - id: mqtt-broker
    type: message_broker
    protocol: mqtt
links:
  - from: node-01
    to: mqtt-broker
    kind: mqtt_publish
telemetry:
  expected_interval_seconds: 30
  tolerance_seconds: 5
  required_fields: [device_id, value]
  max_rate_of_change: 100
```

`max_rate_of_change` is a project-provided maximum change per second and assumes comparable sensor units. See [manifest details](docs/project-manifest.md) and [`schemas/project-manifest.schema.json`](schemas/project-manifest.schema.json).

## Supported evidence

| Input | Supported shape | Provenance retained |
|---|---|---|
| Text (`.txt`, `.log`) | One event per nonblank line; common ISO-like timestamps and error/reconnect wording are recognized | File and line |
| JSONL (`.jsonl`) | One JSON object/value per line; malformed lines are warned and skipped independently | File and line |
| JSON (`.json`) | Object, object with an `events` array, or array of event objects | File and record index |
| CSV (`.csv`) | Header-based records; common timestamp, component/device, and measurement fields are normalized | File and data row |

Timestamp keys may be `timestamp`, `time`, or `ts`. Measurement keys may be `value`, `reading`, or `measurement`. Naive timestamps use the manifest timezone; if none is given, UTC is inferred. See [supported input details](docs/supported-inputs.md).

## Reports and interpreting results

Each rule reports `passed`, `failed`, or `inconclusive`. `passed` means that the configured condition was not observed in the supplied evidence. `failed` means the condition was observed, not that the physical root cause is proven. `inconclusive` means required or applicable evidence was unavailable. Findings include evidence IDs; Markdown reports also include an evidence index with source paths and record numbers.

Reports include import counts, parse warnings, engine/ruleset versions, findings, parameters, limitations, correlations, hypotheses when supported, and next checks. Credential-like fields and inline values are redacted. Reports and incident bundles can still contain device IDs, topics, paths, and other sensitive technical details; review them before sharing.

## Incidents and fix comparison

```bash
# Save an analysis as an incident
trace-iot analyze --project trace-iot.yaml --input ./before --format json --save

# Render or replay a saved incident
trace-iot report --incident INC-... --format markdown
trace-iot replay INC-...

# Compare a baseline incident with a post-change incident
trace-iot verify --before INC-... --after INC-...
```

Bundles store normalized evidence, input hashes, redacted manifest/configuration, findings, and engine/ruleset versions. Verification compares current rule outcomes and labels checks as resolved, persistent, new, or inconclusive. It cannot establish that a physical repair worked outside the supplied evidence.

## Agent Skill

The canonical portable skill is [`skills/trace-iot/SKILL.md`](skills/trace-iot/SKILL.md). Install it into a project with one of these commands:

```bash
trace-iot install-skill codex --project .
trace-iot install-skill copilot --project .
trace-iot install-skill claude --project .
```

The installer copies the skill into the host-specific project directory. Discovery and shell permissions depend on the installed agent and its version; a tested compatibility matrix is still planned. See [agent compatibility](docs/agent-compatibility.md).

## What remains to be built

- Broader configuration-mismatch and expected-pipeline-event rules, and more complete message-level cross-layer correlation. Timestamp-window matches remain approximate and do not prove delivery.
- JSON Schema validation integrated into runtime validation, more precise YAML source-line diagnostics, and expanded importer/rule edge-case coverage.
- User-defined acceptance conditions and capture-window checks for verification.
- Pinned-version compatibility testing for agent hosts and a published compatibility matrix.
- Read-only MCP server and its tool/contract tests.
- Optional live serial and MQTT ingestion, followed by consideration of a REST API and local dashboard.
- Optional LLM explanation adapter, while keeping deterministic rule results authoritative.
- Labeled evaluation datasets, false-positive measurements per rule, performance benchmarks, and supported-platform CI.

The staged plan and scope notes are maintained in the [roadmap](docs/roadmap.md). MCP, live integrations, API/dashboard, and LLM explanations are not included in the current CLI MVP.

## Development

```bash
python -m unittest discover -s tests -v
python -m compileall -q src
git diff --check
```

See [architecture](docs/architecture.md), [installation](docs/installation.md), [security and privacy](docs/security-and-privacy.md), [incident replay](docs/incident-replay.md), and the [TRACE-IoT PRD v0.1](TRACE-IoT_PRD_v0.1.md).
