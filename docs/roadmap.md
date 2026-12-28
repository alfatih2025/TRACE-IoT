# Roadmap

## Implemented in the current MVP

- Python package and CLI for manifest validation and local file-based analysis.
- Text, JSON, JSONL, and CSV evidence import with provenance, parse warnings, and credential redaction.
- Initial deterministic telemetry, MQTT, reconnect, and timestamp checks.
- JSON/Markdown reports, incident save/replay, rule-status comparison, and project skill installation for Codex, Copilot, and Claude Code.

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
