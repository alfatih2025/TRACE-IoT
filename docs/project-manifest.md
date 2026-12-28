# Project manifest

Manifests are YAML files with `schema_version: "1.0"`, a `project.name`, optional project timezone, `components`, `links`, and optional `telemetry` settings. Components require a unique `id` and `type`. Sensor `expected_range` uses numeric `min` and `max`. Telemetry can set `expected_interval_seconds`, `tolerance_seconds`, `required_fields`, and `max_rate_of_change` (numeric units per second, applicable to timestamped readings with comparable units).

See [`examples/projects/trace-iot.yaml`](../examples/projects/trace-iot.yaml) and [`schemas/project-manifest.schema.json`](../schemas/project-manifest.schema.json). Run `trace-iot validate PATH` for actionable validation errors. Unknown optional fields are preserved; missing values are not invented.
