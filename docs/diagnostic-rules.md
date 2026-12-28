# Diagnostic rules

Rules are deterministic and versioned in reports. Thresholds are configuration, not universal truths.

| Rule | Check | Limitation |
|---|---|---|
| `mqtt.publish_failure_seen` | Recognizes MQTT publish failure/error/timeout records | No failure in supplied logs does not prove delivery |
| `network.reconnect_pattern` | Counts disconnect/reconnect wording; default threshold 3, configurable with `--reconnect-threshold` | Depends on wording and capture duration |
| `time.timestamp_order_conflict` | Detects backward source timestamps | Does not validate clock synchronization |
| `telemetry.value_out_of_range` | Checks sensor readings against manifest `expected_range` | Range must be user supplied; abnormal value does not prove sensor failure |
| `telemetry.constant_value` | Detects at least 5 identical readings; configurable with `--constant-min-samples` | Stable values can be legitimate |
| `telemetry.missing_interval` | Detects gaps above manifest `expected_interval_seconds` plus `tolerance_seconds` | Capture boundaries are unknown |
| `telemetry.invalid_value` | Detects absent or non-numeric measurement values | Numeric strings are normalized when possible |
| `telemetry.rate_of_change` | Compares adjacent time-stamped readings with manifest `max_rate_of_change` | Requires compatible units and timestamps |
| `mqtt.malformed_payload` | Checks a string `payload` field for JSON syntax | Does not validate arbitrary payload schemas |
| `mqtt.required_field_missing` | Checks configured `telemetry.required_fields` in JSON payloads | Checks field presence only |

Configuration mismatch detection and richer acceptance criteria remain planned. Reports preserve inconclusive outcomes when a check lacks applicable evidence.
