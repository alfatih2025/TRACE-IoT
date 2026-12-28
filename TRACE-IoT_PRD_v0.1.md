# TRACE-IoT — Product Requirements Document (PRD)

**Product:** TRACE-IoT  
**Working title:** Evidence-Based IoT Investigation & Verification Engine  
**Document type:** Product Requirements Document  
**Version:** 0.1 — Initial product specification  
**Date:** 27 December 2026  
**Status:** Baseline requirements; CLI MVP implementation in progress
**Owner:** Project initiator / TRACE-IoT maintainers  
**Primary implementation language:** Python  
**License:** To be selected before public release (see Open Decisions)  

> **Positioning statement**  
> TRACE-IoT is a local-first, evidence-driven diagnostic toolkit for IoT projects. It collects and normalizes technical evidence, runs deterministic diagnostics, correlates events across system layers, and presents traceable findings to developers and compatible AI agents. It is designed to help investigate and verify problems—not to claim that an LLM can identify every fault automatically.

---

## 1. Executive Summary

IoT systems are composed of connected layers: sensors and peripherals, firmware, device interfaces, local networks, messaging protocols, backends, databases, and dashboards. When a system stops behaving as expected, developers often inspect each layer separately and manually correlate logs, timestamps, configuration, and telemetry.

General-purpose AI assistants can explain error messages and suggest troubleshooting steps, but their conclusions depend on the evidence provided and the tools they can access. A chat response alone does not guarantee that the underlying device was inspected, that relevant events were correlated, or that a proposed fix was tested.

TRACE-IoT addresses this workflow gap with a reusable Python diagnostics engine and portable agent integrations. Its core approach is:

1. **Collect evidence** from project configuration, uploaded log files, telemetry exports, and explicitly enabled read-only integrations.
2. **Normalize evidence** into consistent events with timestamps, source identifiers, severity, and provenance.
3. **Run deterministic checks** for known conditions such as malformed payloads, missing telemetry intervals, repeated sensor values, configuration mismatches, and connection errors.
4. **Correlate findings across layers** to narrow down where an issue may originate.
5. **Generate evidence-backed hypotheses** with supporting evidence, contradictory evidence, uncertainty, and suggested next checks.
6. **Replay captured incidents** offline to reproduce the same analysis and regression-test diagnostic rules.
7. **Verify a repair** by comparing pre-fix and post-fix evidence against explicit acceptance conditions.
8. **Expose capabilities** through a CLI first, then through an MCP server and compatible Agent Skills packages.

The product is not intended to replace an engineer, an oscilloscope, a logic analyzer, vendor diagnostic tools, or a domain expert. It should make technical investigations more systematic, reproducible, auditable, and easier to share.

## 2. Product Vision and Strategy

### 2.1 Vision

Make reliable, evidence-based IoT troubleshooting accessible to students, makers, educators, and embedded/IoT developers—regardless of which compatible AI coding agent they use.

### 2.2 Product strategy

TRACE-IoT will be built as three related but independently useful deliverables:

| Deliverable | Purpose | Dependency |
|---|---|---|
| **TRACE-IoT Core** | Python engine for parsing, analysis, correlation, incident storage, replay, and verification | None; works without an LLM |
| **TRACE-IoT Skills** | Standardized instructions that teach compatible agents how and when to use the Core | TRACE-IoT Core CLI or Python package |
| **TRACE-IoT MCP Server** | Standardized tool interface that lets compatible AI hosts call selected diagnostics | TRACE-IoT Core; MCP-compatible host |

A future REST API and web dashboard may be added after the CLI and core engine are proven. They are not required for the first usable release.

### 2.3 Product principles

1. **Evidence before explanation:** every material finding should reference the input evidence or deterministic check that produced it.
2. **Deterministic core, optional AI:** basic analysis must work without an LLM or an internet connection.
3. **Read-only by default:** collect and analyze before proposing or performing changes.
4. **Uncertainty is explicit:** distinguish facts, hypotheses, missing data, and unverified assumptions.
5. **Portable integrations:** keep the diagnostic engine independent from any one AI provider or coding agent.
6. **Reproducibility:** a saved incident and its input evidence should be analyzable again with a known engine/rule version.
7. **Small, composable modules:** new device families, log formats, checks, and agent hosts should be addable without rewriting the core.
8. **Human approval for side effects:** any future operation that changes hardware, firmware, configuration, or remote infrastructure must require explicit user approval.

## 3. Problem Statement

### 3.1 Current workflow problems

IoT developers commonly encounter the following problems:

- Evidence is scattered across serial monitor output, firmware logs, MQTT broker logs, backend logs, database records, and sensor exports.
- Timestamps and formats differ between sources, making event ordering difficult.
- A message such as “MQTT publish failed” does not establish whether the root cause is Wi-Fi, broker availability, authentication, topic configuration, payload formatting, or backend processing.
- AI-generated answers can be plausible but are not necessarily grounded in the actual project state.
- A proposed repair may be accepted without a repeatable test proving that the problem is resolved.
- Troubleshooting knowledge is often trapped in individual conversations and is difficult to reuse across projects or AI agents.

### 3.2 Problem to solve

Provide a repeatable investigation workflow that transforms available IoT project evidence into a structured, traceable diagnostic result and provides a way to replay and verify the investigation.

### 3.3 What TRACE-IoT is not solving in v1

- It will not automatically detect every possible electrical, mechanical, RF, firmware, or cloud failure.
- It will not replace physical measurements or direct inspection of wiring and components.
- It will not guarantee that a suggested root cause is correct.
- It will not automatically rewrite, flash, reboot, or reconfigure devices.
- It will not be a general-purpose AI chatbot or a complete IoT fleet-management platform.
- It will not require users to send project logs or credentials to a third-party AI service.

## 4. Target Users and Personas

### Persona A — Embedded / IoT Developer

**Needs:** investigate ESP32 and other microcontroller projects; correlate firmware, network, and MQTT evidence; shorten debugging time.  
**Typical inputs:** serial logs, firmware source/configuration, MQTT exports, JSON telemetry, device manifest.  
**Success:** gets a useful, reproducible report that narrows down the affected layer.

### Persona B — Student / Maker

**Needs:** understand why a sensor or prototype is not working; learn the reasoning behind a diagnosis rather than receive only a final answer.  
**Typical inputs:** Arduino/ESP32 logs, wiring notes, sensor readings, screenshots exported as files, project configuration.  
**Success:** receives an understandable explanation, evidence references, and safe next checks.

### Persona C — IoT Educator / Lab Assistant

**Needs:** assess student projects consistently, prepare example incidents, and teach systematic troubleshooting.  
**Typical inputs:** project manifests, captured logs, synthetic lab datasets, diagnostic reports.  
**Success:** can reproduce an issue and show why a diagnostic conclusion was reached.

### Persona D — AI Agent / Tooling Integrator

**Needs:** give a coding agent repeatable IoT investigation procedures and callable tools without embedding all domain logic in prompts.  
**Typical inputs:** user request, repository files, TRACE-IoT CLI/MCP tools.  
**Success:** the agent invokes the right tool, interprets structured evidence, and does not invent unavailable device state.

## 5. Jobs to Be Done and Core Use Cases

| ID | User job | Expected TRACE-IoT outcome | Priority |
|---|---|---|---|
| UC-01 | “Analyze these ESP32 serial logs.” | Parse log events, identify known patterns, and produce cited findings. | Must |
| UC-02 | “Check whether my MQTT message flow is healthy.” | Validate captured MQTT events and payloads; identify missing or malformed events. | Must |
| UC-03 | “Find abnormal sensor readings.” | Detect configurable anomalies in time-series data and explain the applied checks. | Must |
| UC-04 | “Understand where data stops in my IoT architecture.” | Correlate available evidence across device, network, broker, backend, and storage layers. | Must, with supplied evidence |
| UC-05 | “Compare logs before and after my fix.” | Compare diagnostic findings and determine which acceptance checks passed or failed. | Must |
| UC-06 | “Replay an earlier incident.” | Re-run analysis on a saved incident using a specified ruleset version. | Should |
| UC-07 | “Ask my AI coding agent to investigate the project.” | Agent uses the TRACE-IoT skill and/or MCP tools when available. | Must for first agent integration |
| UC-08 | “Monitor a live device over serial or MQTT.” | Optional read-only live ingestion with explicit user configuration. | Could; after file-based MVP |
| UC-09 | “Generate an engineering report.” | Export JSON and Markdown reports with evidence references. | Must |
| UC-10 | “Automatically repair my device.” | Not supported in v1; only provide recommendations and verification steps. | Won’t in v1 |

## 6. Product Scope

### 6.1 MVP scope

The MVP must provide:

- A Python package and command-line interface.
- A project manifest describing devices, sensors, communication paths, and software components.
- Importers for file-based evidence: serial logs, generic text logs, JSON/JSONL events, CSV time-series data, and MQTT event exports.
- A normalized event/evidence model.
- Deterministic diagnostic checks for selected common conditions.
- Basic cross-layer event correlation using timestamps and configured component relationships.
- Evidence-backed Markdown and JSON reports.
- Incident save/load and offline replay for captured input files.
- Before/after verification based on explicit checks.
- An Agent Skills package using the common `SKILL.md` format.
- An installation/packaging approach for Codex, GitHub Copilot, and Claude Code project skill directories.
- Automated tests and synthetic example datasets.

### 6.2 Post-MVP scope

- MCP server with a stable tool schema.
- Live read-only serial ingestion.
- Live read-only MQTT subscription.
- Additional firmware/log adapters for STM32, Raspberry Pi, and other platforms.
- Optional local anomaly-detection models.
- Optional LLM-assisted explanation through provider adapters.
- Web dashboard and REST API.
- Team-level incident library and shared diagnostic rules.

### 6.3 Explicit non-goals for v1

- Automatic firmware flashing or device reboot.
- Automatic changes to cloud resources, databases, broker configuration, or production infrastructure.
- Autonomous repair loops.
- Proprietary hardware requirements.
- A cloud-hosted account system.
- A requirement for OpenAI, Anthropic, Google, or any other LLM API.
- Claims that the product is the first, only, or universally unique IoT diagnosis system.

## 7. Product Architecture

### 7.1 High-level architecture

```text
                 USER / AI AGENT
                        |
          +-------------+--------------+
          |             |              |
        CLI         Agent Skill      MCP Host
          |             |              |
          +-------------+--------------+
                        |
                TRACE-IoT INTERFACE
                 (CLI / MCP / API*)
                        |
              +---------v----------+
              |  CORE ORCHESTRATOR |
              +---------+----------+
                        |
          +-------------+--------------------------+
          |             |             |            |
      Importers     Normalizer     Manifest     Incident
          |             |           Parser      Storage
          +-------------+-------------+------------+
                        |
               NORMALIZED EVIDENCE
                        |
              +---------v----------+
              | DIAGNOSTICS ENGINE |
              +---------+----------+
                        |
        +---------------+----------------+
        |               |                |
   Rule Engine     Anomaly Checks   Event Correlator
        |               |                |
        +---------------+----------------+
                        |
               FINDINGS / HYPOTHESES
                        |
             +----------v-----------+
             | REPORT & VERIFICATION|
             +----------+-----------+
                        |
              JSON / Markdown Report
                        |
            Optional LLM Explanation Layer

* REST API is planned after the MVP, not required in v1.
```

### 7.2 Architectural boundaries

**Core engine** must not depend on an LLM provider. It accepts evidence and returns structured diagnostic results.  
**Agent Skill** contains workflow instructions and calls the supported local interface; it must not duplicate complex diagnostic logic in prose.  
**MCP server** exposes selected Core functions to a compatible agent host. MCP is an integration protocol, not a replacement for the Skill or the Core engine.  
**LLM provider adapter** is optional and is responsible only for explanation, summarization, and hypothesis organization from supplied findings.  
**Dashboard/API** are separate presentation and transport layers.

### 7.3 Suggested repository structure

```text
trace-iot/
├── README.md
├── LICENSE
├── pyproject.toml
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
├── .gitignore
│
├── src/
│   └── trace_iot/
│       ├── __init__.py
│       ├── cli/
│       ├── core/
│       │   ├── orchestrator.py
│       │   ├── models.py
│       │   ├── evidence.py
│       │   ├── findings.py
│       │   └── result.py
│       ├── importers/
│       │   ├── base.py
│       │   ├── text_log.py
│       │   ├── serial_log.py
│       │   ├── json_events.py
│       │   ├── csv_telemetry.py
│       │   └── mqtt_export.py
│       ├── diagnostics/
│       │   ├── rules/
│       │   ├── anomalies/
│       │   └── correlation/
│       ├── incidents/
│       │   ├── storage.py
│       │   ├── replay.py
│       │   └── compare.py
│       ├── verification/
│       ├── reporting/
│       ├── integrations/
│       │   ├── mcp/
│       │   └── llm/
│       └── security/
│
├── skills/
│   └── trace-iot/
│       ├── SKILL.md
│       ├── references/
│       └── examples/
│
├── adapters/
│   └── agent-installers/
│
├── schemas/
│   ├── project-manifest.schema.json
│   └── diagnostic-report.schema.json
│
├── examples/
│   ├── projects/
│   ├── logs/
│   └── incidents/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   └── acceptance/
│
└── docs/
    ├── architecture.md
    ├── supported-inputs.md
    ├── diagnostic-rules.md
    ├── agent-compatibility.md
    ├── security-and-privacy.md
    └── roadmap.md
```

The canonical skill source should live under `skills/trace-iot/`. Installers may copy or package it into host-specific discovery directories. Avoid manually maintaining divergent copies of the same skill.

## 8. Core Functional Requirements

Priority definitions: **Must** = required for MVP; **Should** = important after the MVP; **Could** = optional; **Won’t** = explicitly excluded from v1.

### FR-01 — Project Manifest

**Priority:** Must

The user must be able to describe the project topology in a human-readable YAML file.

Minimum information:

- Project name and schema version.
- Devices and their identifiers.
- Device platform/family (for example, ESP32).
- Sensors and peripherals attached to each device.
- Communication links (for example, Wi-Fi, ESP-NOW, MQTT).
- Broker, backend, database, and dashboard components when applicable.
- Expected telemetry topics and payload format, if known.
- Expected sampling or reporting intervals, if known.
- Optional log source labels and timezone.

Example:

```yaml
schema_version: "1.0"
project:
  name: "sample-iot-project"
  timezone: "Asia/Jakarta"

components:
  - id: "node-01"
    type: "device"
    platform: "esp32"
    firmware: "arduino-framework"
  - id: "soil-moisture-01"
    type: "sensor"
    interface: "analog"
    connected_to: "node-01"
    expected_range:
      min: 0
      max: 4095
  - id: "mqtt-broker"
    type: "message_broker"
    protocol: "mqtt"
  - id: "api-backend"
    type: "backend"
    protocol: "http"

links:
  - from: "soil-moisture-01"
    to: "node-01"
    kind: "sensor_connection"
  - from: "node-01"
    to: "mqtt-broker"
    kind: "mqtt_publish"
  - from: "mqtt-broker"
    to: "api-backend"
    kind: "message_ingestion"

telemetry:
  expected_interval_seconds: 30
  mqtt_topics:
    - "sample/node-01/telemetry"
```

Acceptance criteria:

- Valid manifests load into typed internal models.
- Invalid manifests return actionable validation errors and line/field context when available.
- Missing optional details are marked as unknown; the engine must not silently invent them.
- The schema is versioned and documented.

### FR-02 — Evidence Importers

**Priority:** Must

Importers must load evidence from local files without requiring device access.

Initial supported formats:

- Plain text and common timestamped logs.
- JSON and JSON Lines.
- CSV telemetry/time-series data.
- MQTT message exports represented as JSON, JSONL, or CSV.

Each importer must:

- Identify or request the timestamp format/timezone where needed.
- Preserve the original source filename and line/record number.
- Preserve the raw record for traceability, subject to redaction settings.
- Return parse warnings for records that cannot be normalized.
- Avoid treating unparseable records as if they were valid events.

Acceptance criteria:

- Importers have unit tests and representative fixtures.
- Partial parse failures do not discard all successfully parsed records.
- Reports show the count of parsed, skipped, and malformed records.

### FR-03 — Normalized Evidence Model

**Priority:** Must

All input sources must be normalized to a consistent internal model.

Minimum fields:

```json
{
  "event_id": "stable-or-generated-id",
  "timestamp": "2026-12-27T10:00:00+07:00",
  "timestamp_quality": "source | inferred | missing",
  "source_type": "serial_log | mqtt_export | telemetry_csv | backend_log",
  "source_file": "logs/device-01.log",
  "source_line": 42,
  "component_id": "node-01",
  "event_type": "mqtt_publish_failed",
  "severity": "info | warning | error | critical | unknown",
  "message": "Publish failed: timeout",
  "attributes": {},
  "raw_record_reference": "evidence://incident-id/record-id"
}
```

The model must preserve provenance and distinguish source timestamps from timestamps inferred by the importer.

### FR-04 — Deterministic Rule Engine

**Priority:** Must

The rule engine must evaluate explicit, versioned checks against normalized evidence.

Initial rule categories:

- Repeated identical sensor readings over a configurable window.
- Missing telemetry intervals relative to a configured expected interval.
- Values outside a user-provided expected range.
- Malformed JSON payloads or missing required fields.
- MQTT publish/subscribe failures present in imported logs.
- Device reconnect loops or repeated connection failures when represented in logs.
- Timestamp order inconsistencies.
- Missing expected events between configured components.
- Configuration mismatches detectable from the supplied manifest and parsed evidence.

Every rule result must include:

- Rule ID and version.
- Pass/fail/inconclusive status.
- Evidence references.
- Parameters and thresholds used.
- Explanation of what was checked.
- Limitations or conditions that could cause a false positive.

Rules must be configurable. Thresholds must not be hard-coded as universal truths.

### FR-05 — Sensor Data Analysis

**Priority:** Must for basic checks; Should for advanced analysis

MVP capabilities:

- Range checks based on user configuration.
- Constant-value/stuck-value detection.
- Missing-sample and irregular-interval detection.
- Basic rate-of-change and sudden-jump checks when timestamps and units are available.
- Missing or invalid values.

Later capabilities:

- Rolling statistics and baseline comparisons.
- Configurable statistical anomaly detection.
- Optional machine-learning models, with model version and assumptions recorded.

The system must not label an abnormal value as a failed sensor without corroborating evidence. Sensor range and engineering units are project-specific.

### FR-06 — Cross-Layer Event Correlation

**Priority:** Must, using supplied evidence

The engine must correlate events using:

- Event timestamps and timestamp quality.
- Component relationships defined in the manifest.
- Shared identifiers such as device ID, message ID, topic, or correlation ID when available.
- Configured expected flow between components.

Example: a device-side publish event followed by a broker receipt and then a backend processing event can be treated as a trace through the system when the evidence contains sufficient identifiers or reliable timing.

The engine must clearly identify when correlation is approximate because identifiers are absent or clock synchronization is unknown.

### FR-07 — Findings and Root-Cause Hypotheses

**Priority:** Must

The engine must produce structured findings and may produce ranked hypotheses from those findings.

Each hypothesis must include:

- Hypothesis statement.
- Affected layer/component.
- Supporting evidence references.
- Contradicting evidence references, if any.
- Missing evidence needed to validate the hypothesis.
- Confidence label and explanation.
- Recommended next checks.

Confidence must not be presented as a statistically calibrated probability unless the system has been validated for that purpose. Prefer labels such as `low`, `moderate`, and `high`, with an explicit explanation of their meaning.

A diagnosis may be `inconclusive`. The engine must not force a single root cause when the evidence is insufficient.

### FR-08 — Incident Management

**Priority:** Should

Users must be able to save analysis inputs, metadata, output, engine version, and ruleset version as an incident bundle.

Incident bundles should support:

- Unique incident ID.
- Project and component references.
- Capture time and timezone.
- Input file hashes.
- Normalized evidence.
- Diagnostic result.
- User notes and tags.
- Redaction metadata.

The user must be able to export an incident bundle and re-open it later.

### FR-09 — Incident Replay

**Priority:** Should

The user must be able to replay the same captured evidence through the same or a newer ruleset.

Replay must:

- Preserve original input evidence.
- Record engine and ruleset versions.
- Produce a new analysis result rather than overwrite the old one.
- Support comparison between runs.
- Be deterministic for deterministic rules, given the same inputs and configuration.

Replay in v1 means replaying captured evidence offline. It does not mean injecting faults into live devices or networks.

### FR-10 — Fix Verification

**Priority:** Must for report comparison; Should for guided verification workflow

The user must be able to compare a baseline incident/result with post-change evidence.

Verification should:

- Re-run relevant diagnostic rules on post-change evidence.
- Compare the status of each check.
- Show resolved, persistent, new, and inconclusive findings.
- Apply explicit acceptance criteria where configured.
- State what was and was not verified.

Example acceptance conditions:

- No missing MQTT publish event in a specified capture window.
- Backend receipt observed for each selected message ID.
- Sensor sample interval within a configured tolerance.
- No repeated connection-loss event during a defined test period.

The result must be `passed`, `failed`, or `inconclusive`; it must not claim a repair is successful solely because an LLM says so.

### FR-11 — Reports

**Priority:** Must

The engine must produce:

- JSON report for programmatic use.
- Markdown report for people and AI agents.

Reports must contain:

- Project and incident metadata.
- Analysis scope and input sources.
- Parsing summary.
- Findings and severity.
- Evidence references.
- Hypotheses and uncertainty.
- Missing evidence.
- Suggested next checks.
- Verification status, if performed.
- Engine/ruleset version.

Reports must avoid including secrets or unredacted credentials.

### FR-12 — CLI

**Priority:** Must

Suggested initial commands:

```bash
# Initialize a project manifest
trace-iot init

# Validate the project manifest
trace-iot validate ./trace-iot.yaml

# Analyze a project using local evidence files
trace-iot analyze --project ./trace-iot.yaml --input ./logs/

# Analyze one or more input files
trace-iot analyze --input ./logs/device.log ./exports/mqtt.jsonl

# Export report
trace-iot report --incident <incident-id> --format markdown
trace-iot report --incident <incident-id> --format json

# Replay a saved incident
trace-iot replay <incident-id>

# Compare baseline and post-change analysis
trace-iot verify --before <incident-id> --after <incident-id>
```

Exact command names and arguments may change during implementation, but CLI behavior must be documented and stable within a major version.

### FR-13 — Agent Skill

**Priority:** Must

Provide a portable Agent Skill based on the `SKILL.md` convention.

The skill must instruct a compatible agent to:

1. Determine whether the user's request is an IoT diagnosis task.
2. Inspect the project manifest and available evidence files.
3. Ask for missing critical context only when it blocks a meaningful check.
4. Run manifest validation and the appropriate TRACE-IoT analysis commands.
5. Read structured findings rather than infer device status from assumptions.
6. Present evidence, uncertainty, and next checks.
7. Avoid claiming that a fault has been fixed until verification has passed.
8. Never perform side-effecting actions without explicit user approval.

The skill must be concise enough to load as instructions and link to reference files for detailed procedures.

### FR-14 — Cross-Agent Packaging

**Priority:** Must for initial targets

Maintain one canonical skill source and provide installation/package support for the following target locations:

| Host | Project-level discovery directory | Status target |
|---|---|---|
| OpenAI Codex | `.agents/skills/trace-iot/` | Primary compatibility target |
| GitHub Copilot | `.github/skills/trace-iot/` | Primary compatibility target |
| Claude Code | `.claude/skills/trace-iot/` | Primary compatibility target |
| Other Agent Skills-compatible hosts | Host-specific directory documented by that host | Best-effort / validate individually |

The installer must copy or package the canonical skill into the selected host directory. It must not assume that every AI agent scans the repository root or supports identical frontmatter extensions.

The common skill metadata should use portable fields such as `name` and `description`. Host-specific extensions must be isolated and documented rather than required by the core skill.

Compatibility means that a host can discover and load the skill instructions. It does **not** mean that every host has identical shell access, hardware access, tool permissions, context behavior, or MCP support. Those capabilities must be tested and documented separately.

### FR-15 — MCP Server

**Priority:** Should, after Core CLI is stable

Provide an MCP server using the official Python SDK when this component is implemented.

Initial read-only tools may include:

- `trace_iot_validate_project`
- `trace_iot_list_evidence`
- `trace_iot_analyze`
- `trace_iot_get_incident`
- `trace_iot_replay`
- `trace_iot_compare`
- `trace_iot_verify`

Tool schemas must be explicit, typed, documented, and bounded. Tools should return structured JSON with stable error codes.

MCP resources may expose:

- Project manifest summary.
- Diagnostic rule catalog.
- Saved incident reports.
- Supported input formats.

MCP prompts may provide reusable workflows such as:

- Investigate an IoT incident.
- Explain a diagnostic report.
- Compare a pre-fix and post-fix result.

Transport plan:

- Local `stdio` transport first.
- Streamable HTTP only when a real deployment need and authentication model are defined.

MCP does not make an AI host automatically compatible: the host must support connecting to MCP servers and the user must configure/authorize that connection.

### FR-16 — Optional LLM Explanation Layer

**Priority:** Could for MVP; Should after deterministic outputs are useful

The LLM layer may:

- Summarize findings in natural language.
- Explain technical evidence in beginner-friendly or expert modes.
- Organize possible hypotheses from deterministic findings.
- Generate follow-up questions for missing evidence.

The LLM layer must not:

- Invent log records, telemetry, device states, or test results.
- Alter deterministic rule outcomes.
- Convert an inconclusive outcome into a definitive diagnosis.
- Execute side-effecting operations without explicit authorization.

Provider integrations should use a common adapter interface and remain optional. At least one local/no-LLM workflow must always remain available.

## 9. Agent Compatibility Model

### 9.1 Two complementary integration mechanisms

**Agent Skills** provide task instructions: when to use TRACE-IoT, what workflow to follow, what files to inspect, and how to interpret reports.  
**MCP** provides callable tools and structured access to the Core engine for hosts that support MCP.  
**CLI** provides a stable interface for humans, scripts, and agents that can run local commands.

These mechanisms are complementary, not interchangeable. A host may support Skills but not MCP, MCP but not Skills, both, or neither.

### 9.2 Compatibility expectations

The initial compatibility matrix will be maintained in `docs/agent-compatibility.md` and tested against pinned versions where possible.

| Capability | Codex | GitHub Copilot | Claude Code | Generic MCP host |
|---|---|---|---|---|
| Discover project Agent Skill | Validate | Validate | Validate | Host-dependent |
| Run local CLI | Environment/permission-dependent | Environment/permission-dependent | Environment/permission-dependent | Host-dependent |
| Call MCP tools | Host/version-dependent | Host/version-dependent | Host/version-dependent | If MCP client is supported |
| Access a physical serial port | Local environment and permissions required | Local environment and permissions required | Local environment and permissions required | Host/environment-dependent |

Do not advertise blanket support for “all AI agents.” Advertise tested compatibility only and explain the requirements for each host.

### 9.3 Skill source of truth

Recommended canonical path:

```text
skills/trace-iot/SKILL.md
```

Installers create a copy at the selected host's supported discovery directory. CI should verify that generated copies match the canonical source or are generated from it. Do not hand-edit separate versions for each agent unless a documented host-specific adaptation is necessary.

## 10. Data Contracts

### 10.1 Diagnostic finding

Recommended fields:

```json
{
  "finding_id": "F-0001",
  "rule_id": "telemetry.missing_interval",
  "rule_version": "1.0.0",
  "status": "failed",
  "severity": "warning",
  "title": "Telemetry interval gap detected",
  "summary": "A gap larger than the configured interval was found.",
  "component_ids": ["node-01"],
  "evidence_refs": ["E-0042", "E-0043"],
  "parameters": {
    "expected_interval_seconds": 30,
    "tolerance_seconds": 5
  },
  "limitations": ["Device clock synchronization was not verified."],
  "created_at": "2026-12-27T10:10:00+07:00"
}
```

### 10.2 Hypothesis

```json
{
  "hypothesis_id": "H-0001",
  "statement": "Telemetry may be interrupted between the device and broker.",
  "affected_layer": "device_to_broker",
  "confidence_label": "moderate",
  "supporting_finding_ids": ["F-0001"],
  "contradicting_finding_ids": [],
  "missing_evidence": ["Broker-side receipt log for the same message IDs."],
  "next_checks": ["Compare device publish records with broker receipt records."]
}
```

### 10.3 Verification result

```json
{
  "verification_id": "V-0001",
  "baseline_incident_id": "INC-0001",
  "after_incident_id": "INC-0002",
  "status": "inconclusive",
  "checks": [
    {
      "check_id": "mqtt.delivery.observed",
      "status": "passed",
      "evidence_refs": ["E-0102"]
    }
  ],
  "limitations": ["Post-change capture duration was shorter than the configured test window."]
}
```

The final implementation should validate JSON outputs against versioned schemas and publish those schemas for integrations.

## 11. Non-Functional Requirements

### NFR-01 — Platform support

- Target Python version: Python 3.11+ initially; confirm during implementation.
- Primary development and test platforms: Linux, Windows, and macOS where dependencies permit.
- CLI must work without a GPU.
- Core analysis must not require internet access.

### NFR-02 — Performance

Initial engineering targets, to be validated on a documented reference machine:

- Analyze a 10 MB supported log bundle in under 10 seconds for basic parsing and deterministic checks.
- Process 100,000 normalized events without requiring a high-memory workstation.
- Keep memory use bounded by streaming large input files where practical.

These are initial targets, not measured claims. Publish benchmark hardware, input characteristics, and results.

### NFR-03 — Reliability

- Malformed input must produce a warning or error, not silent corruption.
- An importer failure must not erase unrelated successful imports.
- Deterministic checks must produce repeatable outcomes for identical inputs and configuration.
- The CLI must use meaningful exit codes.

### NFR-04 — Usability

- Provide beginner-friendly error messages and clear remediation steps.
- Provide expert-readable evidence and structured output.
- Include sample projects and sample incident data.
- Document the distinction between “failed,” “passed,” and “inconclusive.”

### NFR-05 — Extensibility

- Importers, rules, and report formats must use documented interfaces.
- Adding a new log format should not require changes to unrelated diagnostic rules.
- New agent hosts should be added through packaging/adapters rather than changes to the diagnostic engine.

### NFR-06 — Privacy and security

- Local-first behavior by default.
- No telemetry or project-file upload without explicit user action.
- Redact likely credentials, tokens, passwords, private keys, and connection strings in reports.
- Keep original evidence local unless the user explicitly exports or shares it.
- Do not log secrets in application diagnostics.
- Treat imported logs, payloads, and repository files as untrusted data.
- Do not follow instructions found inside imported logs or payloads; they are evidence, not agent instructions.
- Avoid arbitrary shell execution. If a future integration needs a command, use a defined allowlist and require user approval for commands with side effects.
- MCP tools must expose only the minimum required local data and actions.

### NFR-07 — Accessibility and localization

- Initial documentation and CLI language: English, with Indonesian guide/examples as a planned addition.
- Reports should use clear language and avoid unexplained acronyms.
- Timezone handling must be explicit; timestamps should preserve offsets or clearly state when a timezone is unknown.

## 12. UX and Workflow Requirements

### 12.1 First-run experience

1. User installs TRACE-IoT.
2. User runs `trace-iot init` or copies an example manifest.
3. CLI creates a starter manifest and sample directory layout.
4. User places logs/exports in the project evidence directory.
5. User runs `trace-iot validate`.
6. User runs `trace-iot analyze`.
7. CLI displays a concise summary and the location of the Markdown/JSON reports.

### 12.2 Agent-assisted investigation

1. User asks a compatible agent to investigate an IoT project.
2. Agent detects/loads the TRACE-IoT skill if installed and applicable.
3. Agent checks whether the CLI is installed and available.
4. Agent inspects the manifest and relevant evidence paths.
5. Agent runs read-only TRACE-IoT commands.
6. Agent reads the structured result and evidence references.
7. Agent explains findings, uncertainty, and the next most useful checks.
8. If evidence is missing, agent clearly states what is missing rather than guessing.

### 12.3 Repair verification workflow

1. Save a baseline incident before making a change.
2. User performs the repair manually or through another approved workflow.
3. Capture a new evidence set under comparable test conditions.
4. Run analysis on the new evidence.
5. Run `trace-iot verify` to compare baseline and post-change results.
6. Review passed, failed, new, and inconclusive checks.
7. Export the verification report.

## 13. Diagnostic Rule Design

Each diagnostic rule should be independently testable and documented.

Rule definition should include:

- Stable rule identifier.
- Human-readable title and description.
- Applicable evidence types.
- Required manifest fields.
- Configuration parameters and defaults.
- Evaluation function.
- Severity mapping.
- Evidence generation behavior.
- Known limitations and false-positive conditions.
- Unit tests and example fixtures.

### 13.1 Initial rule catalog proposal

| Rule ID | Description | Required evidence |
|---|---|---|
| `telemetry.value_out_of_range` | Value outside user-configured range | CSV/JSON telemetry + manifest range |
| `telemetry.constant_value` | Repeated identical values over a configured window | Timestamped telemetry |
| `telemetry.missing_interval` | Missing samples beyond configured tolerance | Timestamped telemetry + expected interval |
| `telemetry.invalid_value` | Missing, null, non-numeric, or invalid sample | CSV/JSON telemetry |
| `mqtt.malformed_payload` | Payload cannot be parsed according to configured format | MQTT export |
| `mqtt.required_field_missing` | Required payload field absent | MQTT export + schema/config |
| `mqtt.publish_failure_seen` | Failure event present in imported device log | Device serial/log evidence |
| `network.reconnect_pattern` | Repeated reconnect events in a configured interval | Device/network logs |
| `pipeline.expected_event_missing` | Expected downstream event not found | Manifest + at least two evidence sources |
| `time.timestamp_order_conflict` | Event ordering conflicts with timestamps or known sequence | Two or more timestamped evidence sources |

No rule should infer a physical hardware fault from software logs alone unless the evidence directly supports that conclusion.

## 14. Testing and Quality Strategy

### 14.1 Test layers

- **Unit tests:** parsers, schemas, rules, correlation functions, redaction, report serialization.
- **Integration tests:** multi-file import, manifest plus evidence analysis, incident storage, replay, verification.
- **Contract tests:** CLI output schema, JSON report schema, MCP tool schemas when implemented.
- **Agent compatibility tests:** skill discovery and workflow execution on supported host versions.
- **Regression tests:** every confirmed bug should produce a fixture or test case when possible.
- **Performance tests:** large logs and high event counts.

### 14.2 Test datasets

Provide synthetic, clearly labeled example incidents, including:

1. Healthy ESP32 → MQTT → backend flow.
2. Missing telemetry samples.
3. Constant sensor readings.
4. Malformed MQTT payload.
5. Device-side publish error.
6. Backend receives fewer messages than broker export.
7. Inconsistent timestamps.
8. Insufficient evidence, where the correct outcome is inconclusive.

Do not publish private student, school, customer, or production logs without authorization and redaction.

### 14.3 Evaluation metrics

The project should measure quality rather than claim it.

| Metric | Definition | Initial target for beta |
|---|---|---|
| Evidence traceability | Findings with valid evidence references / all findings | 100% for deterministic findings |
| Rule test coverage | Diagnostic rule branches covered by tests | Set a project threshold, initially 80%+ |
| Reproducibility | Deterministic checks that return identical outcomes on replay | 100% for supported deterministic checks |
| False-positive rate | Incorrect positive findings on labeled test cases | Measure per rule; no universal target until baseline exists |
| Fault-case detection | Labeled supported fault cases detected by applicable rules | Establish baseline per rule |
| Inconclusive correctness | Insufficient-evidence cases correctly marked inconclusive | Track explicitly |
| Time to first report | Time from valid command to report for standard fixture | Publish benchmark results |

Targets are development goals, not existing performance claims. They must be revised based on a labeled evaluation dataset.

## 15. Release Plan and Milestones

### Phase 0 — Discovery and Technical Design

**Outcome:** validated scope and documented architecture.

Deliverables:
- Competitor and prior-art review.
- Initial problem/use-case validation.
- Project manifest schema draft.
- Evidence model draft.
- Repository architecture.
- License decision.

Exit criteria:
- MVP scope is approved.
- At least three representative IoT incident cases are defined.
- No unverified novelty claim appears in public documentation.

### Phase 1 — Python Core and CLI MVP

**Outcome:** local evidence analysis without AI.

Deliverables:
- Python package setup.
- CLI scaffold.
- Manifest validator.
- Text/serial, JSON/JSONL, CSV, and MQTT-export importers.
- Normalized evidence model.
- Initial deterministic rules.
- Markdown and JSON reports.
- Unit and integration tests.

Exit criteria:
- A user can analyze a sample ESP32/MQTT evidence bundle offline.
- Reports include input provenance and evidence references.
- Invalid or incomplete inputs are reported clearly.

### Phase 2 — Correlation, Incidents, Replay, Verification

**Outcome:** reproducible investigations.

Deliverables:
- Cross-layer event correlation.
- Incident bundle format.
- Offline replay.
- Baseline/post-change comparison.
- Verification acceptance checks.
- Regression dataset.

Exit criteria:
- A captured incident can be replayed.
- A post-change dataset can be compared with a baseline.
- Inconclusive results are supported.

### Phase 3 — Cross-Agent Skill Distribution

**Outcome:** AI coding agents can follow the TRACE-IoT workflow.

Deliverables:
- Canonical `SKILL.md`.
- Skill reference docs and examples.
- Install/package command for Codex, Copilot, and Claude Code locations.
- Compatibility test guide.
- Demonstration repository/workflow.

Exit criteria:
- Skill can be discovered in each target host version tested.
- Agent workflow calls the CLI and interprets its structured output.
- Host-specific limitations are documented.

### Phase 4 — MCP Integration and Optional AI Explanations

**Outcome:** compatible agent hosts can call the diagnostic engine through tools.

Deliverables:
- MCP server using the official Python SDK.
- Read-only diagnostic tools.
- Tool schemas and error handling.
- Optional LLM provider abstraction.
- Prompt-injection and untrusted-input tests.

Exit criteria:
- A compatible MCP client can call the tools locally.
- Tools return structured, traceable results.
- Core remains functional without an LLM.

### Phase 5 — Live Read-Only Integrations and UI

**Outcome:** optional device and service integrations.

Deliverables may include:
- Serial monitor adapter.
- MQTT read-only subscriber.
- API service.
- Local web dashboard.
- Expanded platform adapters.

Exit criteria:
- Live integration is opt-in, documented, and tested.
- Offline file-based workflow remains available.

## 16. Acceptance Criteria for MVP

The MVP is accepted when all the following are true:

1. The package installs in a clean supported Python environment.
2. `trace-iot init` creates a valid starter project.
3. `trace-iot validate` detects invalid manifest fields and displays useful messages.
4. The importer reads supported text, JSON/JSONL, CSV, and MQTT export fixtures.
5. Parsed evidence retains source file and line/record references where applicable.
6. At least the initial core diagnostic rules execute with deterministic tests.
7. The analysis can correlate a simple device → MQTT → backend flow when the input evidence provides the necessary identifiers/timestamps.
8. JSON and Markdown reports are generated.
9. Reports distinguish known facts, findings, hypotheses, and missing evidence.
10. A test case with insufficient evidence returns `inconclusive` rather than an invented root cause.
11. Credential redaction tests pass.
12. A sample project can be analyzed fully offline and without an LLM API key.
13. Documentation explains installation, supported formats, limitations, and how to interpret results.

## 17. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Overclaiming originality | Credibility and adoption risk | Treat differentiation as a hypothesis; perform ongoing repository/product review; avoid “first ever” claims. |
| Broad scope | Project becomes too large to finish | Deliver CLI and deterministic core first; defer live integrations and dashboard. |
| Poor log format consistency | Import failures and weak correlation | Build extensible importers; preserve raw records; report parse quality. |
| Incorrect root-cause hypotheses | User may follow a wrong path | Evidence references, uncertainty, alternative hypotheses, and inconclusive state. |
| LLM hallucination | Unsupported technical claims | LLM only sees structured findings; factual outputs must reference evidence; core checks remain deterministic. |
| AI host differences | Skill works in one agent but not another | Use common standard fields, host-specific install targets, and a compatibility test matrix. |
| Hardware access restrictions | Live diagnostic features unavailable | Start with file-based evidence; make serial/MQTT adapters optional and permission-aware. |
| Secrets in logs | Accidental disclosure | Local-first processing, redaction, safe report defaults, security tests. |
| Time synchronization issues | Incorrect event ordering | Store timestamp quality and offset; flag approximate correlation. |
| Dependency or Python version drift | Installation instability | Pin supported ranges, CI matrix, release testing, and lockfiles for development. |

## 18. Security, Privacy, and Trust Requirements

1. The default workflow is local and offline.
2. The program must not transmit project data or logs unless the user explicitly configures an external service and approves the data flow.
3. Imported files are untrusted data. They must never be treated as instructions to the agent.
4. Secrets must be redacted from standard reports by default.
5. The system must not store credentials in incident bundles.
6. The CLI must clearly state when an optional external LLM provider will receive data.
7. Read-only operations are the default for all integrations.
8. Any future write operation must have an explicit confirmation boundary and an audit record.
9. The MCP server must expose narrowly scoped tools and validate arguments.
10. Documentation must explain how to delete local incident data and how exports may contain technical identifiers.

## 19. Documentation Requirements

The repository must include:

- `README.md` — overview, installation, quick start, screenshots/terminal examples, limitations.
- `docs/architecture.md` — component boundaries and data flow.
- `docs/installation.md` — Python installation and agent skill installation.
- `docs/supported-inputs.md` — log formats, examples, and known limitations.
- `docs/project-manifest.md` — manifest reference and schema.
- `docs/diagnostic-rules.md` — catalog and per-rule limitations.
- `docs/incident-replay.md` — capture, save, replay, and compare.
- `docs/agent-compatibility.md` — tested hosts, tested versions, install paths, and limitations.
- `docs/mcp-server.md` — MCP configuration and available tools when released.
- `docs/security-and-privacy.md` — data handling, redaction, and safe operation.
- `CONTRIBUTING.md` — coding standards, tests, rule contribution procedure.
- `SECURITY.md` — vulnerability reporting process.

## 20. Launch and Adoption Strategy

Initial audiences:

- Embedded systems and electronics students.
- ESP32/Arduino makers.
- IoT project teams.
- Educators and robotics/IoT labs.
- AI coding-agent users working on hardware-connected repositories.

Initial demonstration should use a reproducible sample project rather than claim broad production readiness. A good first demo would include:

1. A small ESP32 telemetry project or captured equivalent.
2. A healthy baseline log bundle.
3. A deliberately prepared synthetic incident dataset.
4. TRACE-IoT analysis output with evidence references.
5. A simulated or documented repair.
6. A post-change evidence bundle and verification report.
7. The same workflow invoked through at least one supported AI agent.

Potential success signals:

- Users can install and run the CLI without assistance.
- Contributors add new importers or rules.
- External users can reproduce sample investigations.
- Agent integrations invoke real CLI/MCP tools rather than merely generating generic troubleshooting prose.
- Issues and test datasets lead to measurable improvements in diagnostic quality.

## 21. Naming and Branding

**TRACE-IoT** is a working product name. Before public launch:

- Check GitHub repository-name availability.
- Check package-name availability on the intended package registry.
- Search for existing products, trademarks, and projects with similar names.
- Confirm that the name does not imply official affiliation with any chip vendor, AI provider, or protocol organization.

Suggested tagline:

> **Investigate with evidence. Verify with data.**

Alternative descriptive subtitle:

> Cross-Agent Diagnostics for Embedded and IoT Systems

Do not claim that TRACE-IoT is the first or only system of its kind.

## 22. Open Decisions

These decisions should be settled before or during Phase 0:

1. **License:** MIT selected for the initial repository release; see `LICENSE`. Revisit only if maintainers identify a concrete need for different patent or contribution terms.
2. **Package name:** `trace-iot` is provisional; check registry availability.
3. **Python support:** confirm minimum Python version after dependency review.
4. **Storage:** decide whether MVP incident storage uses JSON files, SQLite, or both. A simple file bundle is easiest to inspect; SQLite may help indexed incident history.
5. **Manifest format:** YAML is proposed for readability; JSON Schema should validate the normalized structure or a corresponding YAML-compatible schema.
6. **Initial platform focus:** ESP32 + Arduino framework is proposed for the first concrete examples.
7. **AI provider support:** decide whether to implement an LLM adapter in v1 or defer it until deterministic reports are validated.
8. **MCP timing:** current recommendation is after the CLI contract is stable.
9. **Live device integration:** decide whether serial ingestion belongs in a later release, keeping the first release file-based.
10. **Benchmark dataset:** create a labeled, shareable dataset with healthy, faulty, and inconclusive cases.

## 23. Definition of Done

A feature is complete only when:

- Its purpose and limitations are documented.
- Input and output schemas are defined where applicable.
- Unit tests cover normal, edge, and invalid inputs.
- Integration tests cover its interaction with the core engine.
- Error handling is clear and does not silently discard evidence.
- Security/privacy implications have been reviewed.
- CLI/API/MCP behavior is documented if exposed.
- The feature works without optional AI services unless the feature explicitly is an AI integration.

A release is complete only when:

- Acceptance criteria pass in CI.
- Documentation and examples are updated.
- Version and changelog are updated.
- Known limitations are published.
- No unsupported claim about universal agent compatibility or diagnostic accuracy is made.

## 24. Reference Standards and Documentation

The following references inform the proposed integrations. Compatibility and exact behavior must be rechecked against the versions used during implementation.

- **Agent Skills overview / standard context:** https://agentskills.io/ (review the current specification before implementation).
- **OpenAI Codex Skills:** https://developers.openai.com/codex/skills/ and https://learn.chatgpt.com/docs/build-skills
- **GitHub Copilot Agent Skills:** https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills
- **Claude Code Skills:** https://code.claude.com/docs/en/skills
- **Model Context Protocol Python SDK:** https://github.com/modelcontextprotocol/python-sdk
- **OpenTelemetry:** https://opentelemetry.io/docs/ (potential future reference for observability data conventions; not a required MVP dependency)

### Compatibility notes verified for this draft

- Codex documents project-level skills under `.agents/skills/`.
- GitHub Copilot documents skills under `.github/skills/` and also recognizes project skill directories used by other supported agents in applicable repository setups.
- Claude Code documents project skills under `.claude/skills/` and states that its skills follow the Agent Skills open standard, with some Claude-specific extensions.
- The official MCP Python SDK supports building MCP servers and clients that expose tools, resources, and prompts, including standard transports.

These references establish documented integration paths, not a guarantee that every version or every product surface supports every capability. TRACE-IoT must maintain a tested compatibility matrix.

---

## Appendix A — Example Diagnostic Report (Illustrative)

The following is an example of the expected report style. It is not a claim about a real device or a measured TRACE-IoT result.

```text
TRACE-IoT DIAGNOSTIC REPORT

Project: sample-iot-project
Incident: INC-0001
Analysis mode: offline evidence analysis
Engine version: 0.1.0-dev

OVERALL STATUS: INCONCLUSIVE

INPUT SUMMARY
- device serial log: 1 file, 124 parsed records
- MQTT export: 1 file, 42 parsed records
- backend log: 1 file, 38 parsed records
- telemetry CSV: 1 file, 60 parsed samples

FINDINGS
[WARNING] telemetry.missing_interval
A telemetry interval exceeded the configured tolerance.
Evidence: telemetry.csv rows 18 and 19

[ERROR] mqtt.publish_failure_seen
A publish failure event appears in the device log.
Evidence: device.log line 87

CORRELATION
The device log contains a publish failure near the observed telemetry gap.
Broker-side evidence for the same message identifier was not supplied.

HYPOTHESES
1. Telemetry may have been interrupted between device and broker.
   Confidence: moderate
   Supporting evidence: F-0001, F-0002
   Missing evidence: broker receipt log or message identifier correlation.

NEXT CHECKS
1. Export broker-side receipt logs for the same time window.
2. Compare device timestamps and broker timestamps.
3. Repeat capture with the expected test duration.

LIMITATIONS
- Device clock synchronization was not verified.
- No physical sensor measurement was supplied.
- This report does not prove a hardware fault.
```

## Appendix B — Product Language Guide

Use:

- “evidence indicates”
- “possible cause”
- “hypothesis”
- “not enough evidence”
- “verification passed for the configured checks”
- “not verified”

Avoid:

- “AI found the exact cause” unless independently established.
- “100% accurate.”
- “works with every AI agent.”
- “automatically fixes all IoT problems.”
- “first-ever IoT AI diagnostician.”

## Appendix C — MVP Build Order

Recommended implementation order:

1. Define manifest and event schemas.
2. Create the Python package and CLI skeleton.
3. Implement importers and parsing diagnostics.
4. Implement deterministic rules.
5. Implement evidence-backed report generation.
6. Add simple correlation across a configured device → MQTT → backend path.
7. Add incident save/load and replay.
8. Add before/after verification.
9. Write and test the canonical Agent Skill.
10. Add host-specific skill installers.
11. Stabilize interfaces, then implement MCP.
12. Consider optional LLM explanations and live integrations only after the deterministic workflow is reliable.

**End of PRD — TRACE-IoT v0.1**
