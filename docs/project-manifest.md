# Manifest proyek

Manifest adalah berkas YAML dengan `schema_version: "1.0"`, `project.name`, zona waktu proyek opsional, `components`, `links`, dan pengaturan `telemetry` opsional. Setiap komponen memerlukan `id` dan `type` yang unik. `expected_range` sensor memakai nilai numerik `min` dan `max`. Telemetri dapat mengatur `expected_interval_seconds`, `tolerance_seconds`, `required_fields`, dan `max_rate_of_change` (nilai numerik per detik, berlaku untuk pembacaan bertimestamp dengan satuan yang dapat dibandingkan).

Lihat [`examples/projects/trace-iot.yaml`](../examples/projects/trace-iot.yaml) dan [`schemas/project-manifest.schema.json`](../schemas/project-manifest.schema.json). Jalankan `trace-iot validate PATH` untuk memperoleh pesan validasi yang dapat ditindaklanjuti. Field opsional yang tidak dikenal tetap dipertahankan; nilai yang hilang tidak dibuat-buat.
