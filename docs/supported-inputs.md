# Supported evidence inputs

| Format | Behavior | Provenance |
|---|---|---|
| `.txt`, `.log`, other text | One nonblank line per event; recognizes ISO-like timestamps and common error/reconnect wording | File and line |
| `.jsonl` | One JSON value per nonblank line; malformed lines become warnings while valid lines remain | File and line |
| `.json` | Root object, object with `events` array, or root array | File and record index |
| `.csv` | Header row required; common timestamp, component/device, severity, and measurement fields are normalized | File and data-row number |

Timestamp fields may be named `timestamp`, `time`, or `ts`. Naive timestamps use the manifest project timezone when configured; otherwise UTC is used and marked inferred. Accepted CSV/JSON time-series measurement names are `value`, `reading`, and `measurement`. For cross-source correlation, include stable component and message identifiers. Current MVP rules do not claim that approximate timestamp proximity proves message delivery.

Malformed input is reported in parse warnings and excluded from normalized events. Reports redact common credential-like keys and values. Keep originals securely because normalized incident evidence is an analysis artifact, not a complete archival system.
