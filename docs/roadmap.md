# Roadmap

## Implemented in the current MVP

### Project setup and validation

- Installable Python 3.11+ package with the `trace-iot` command and `init` command for a starter YAML manifest.
- `validate` checks schema version, project name/timezone, component IDs, sensor ranges, component links, and telemetry interval settings, with actionable field-oriented errors.
- Versioned manifest and report JSON Schemas are published under `schemas/`.

### Evidence import and normalization

- `analyze` reads plain text/serial logs, JSON objects/arrays, JSON Lines, and CSV from individual files or directories.
- Events retain source path and line/record, timestamp quality, source type, component ID when available, normalized attributes, and a stable evidence ID.
- JSONL parsing keeps valid records when another line is malformed and reports skipped/malformed counts and warnings.
- Common credential-like fields and inline secret values are redacted in normalized events and reports. Input files are not modified.
- Input SHA-256 hashes are included in saved analysis metadata.

### Deterministic diagnostics and reports

- Current rules cover MQTT publish failure evidence, repeated connection events, backward source timestamps, telemetry range, constant values, missing/invalid telemetry values, expected sampling gaps, configured rate-of-change, malformed JSON payloads, and configured required MQTT payload fields.
- Rule results include status, rule/version, parameters, evidence IDs, and limitations. Configured component links also produce exact shared-ID correlations, approximate timestamp-window matches, or explicit insufficient/unmatched outcomes.
- Reports can be rendered as Markdown for people or JSON for tools and include parsing summaries, findings, evidence index, hypotheses where supported, limitations, and next checks.

### Incidents, verification, and agent workflow

- `analyze --save` stores an offline incident bundle with normalized evidence, hashes, redacted project/configuration, findings, and engine/ruleset versions.
- `report`, `replay`, and `verify` can render a saved incident, re-run its captured evidence without overwriting the old incident, and compare rule statuses between baseline and post-change incidents.
- A canonical portable Agent Skill is provided with install targets for Codex, GitHub Copilot, and Claude Code. The skill teaches evidence-first analysis and requires uncertainty and verification to be reported.
- Example logs/manifests, unit tests, installation guidance, supported-input documentation, architecture notes, and security/privacy guidance are included.

### Quick use

```bash
python -m pip install -e .
trace-iot init
trace-iot validate trace-iot.yaml
trace-iot analyze --project trace-iot.yaml --input ./logs --format markdown
trace-iot analyze --project trace-iot.yaml --input ./logs --format json --save
trace-iot report --incident INC-... --format markdown
trace-iot replay INC-...
trace-iot verify --before INC-... --after INC-...
```

## Remaining development

### Core diagnostics and data contracts

- Add explicit configuration-mismatch checks and expected pipeline-event checks across device, broker, backend, and storage evidence.
- Expand cross-layer correlation around message IDs, topics, timestamp quality, configured component links, and clock uncertainty. Current timestamp-window matches are approximate and do not prove delivery.
- Validate runtime reports and manifests against the published JSON Schemas, and provide more precise field/line context for YAML validation errors.
- Add configurable verification acceptance conditions, capture-window checks, and more detailed resolved/persistent/new/inconclusive comparisons.
- Add complete fixtures and rule tests for malformed payloads, required MQTT fields, invalid telemetry, missing intervals, range boundaries, timezone edge cases, and redaction.

### Agent compatibility and MCP

- Test skill discovery and CLI execution against pinned Codex, GitHub Copilot, and Claude Code versions; publish the tested compatibility matrix.
- Implement the optional read-only MCP server after the CLI contract stabilizes, initially using local `stdio` transport and explicit bounded schemas.
- Add MCP contract tests and document setup, errors, supported hosts, and permissions.

### Later integrations

- Add opt-in read-only serial and MQTT live ingestion with clear local permission and data handling behavior.
- Consider REST API and local dashboard after the offline CLI workflow is proven.
- Add an optional LLM explanation adapter only after deterministic findings are useful; keep it offline-capable and prevent it from changing rule outcomes.

### Release quality

- Establish the labeled healthy/faulty/inconclusive dataset described by the PRD and measure per-rule false positives and detection results.
- Benchmark large evidence bundles and document reference hardware and measured performance.
- Run supported Python/platform CI, review packaging and security behavior, and maintain changelog and compatibility documentation for releases.
