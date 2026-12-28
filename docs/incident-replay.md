# Incidents and replay

`trace-iot analyze --save` stores an incident under `.trace-iot/incidents/INC-.../incident.json`. The bundle records normalized evidence, input hashes, parse warnings, redacted manifest/configuration, report findings, and engine/ruleset versions. Keep the original inputs if exact archival fidelity is needed; normalized source records are retained but are not a byte-for-byte archive of source files.

`trace-iot replay INC-ID` reruns the saved normalized evidence offline with its captured manifest and analysis configuration and writes a new incident. It does not overwrite the original. `trace-iot verify --before INC-ID --after INC-ID` compares rule outcomes. Current verification has no user-defined acceptance DSL and cannot establish a physical repair.
