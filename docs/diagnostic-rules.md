# Aturan diagnostik

Aturan bersifat deterministik dan versinya dicatat dalam laporan. Ambang batas adalah konfigurasi, bukan nilai yang berlaku universal.

| Aturan | Pemeriksaan | Batasan |
|---|---|---|
| Aturan | Pemeriksaan | Batasan |
| `mqtt.publish_failure_seen` | Mengenali catatan kegagalan/error/timeout saat publish MQTT | Tidak adanya kegagalan di log yang diberikan tidak membuktikan pesan berhasil terkirim |
| `network.reconnect_pattern` | Menghitung teks disconnect/reconnect; ambang bawaan 3 dan dapat diubah dengan `--reconnect-threshold` | Hasil bergantung pada pilihan kata dan durasi pengambilan data |
| `time.timestamp_order_conflict` | Mendeteksi timestamp sumber yang bergerak mundur | Tidak memvalidasi sinkronisasi jam |
| `telemetry.value_out_of_range` | Membandingkan pembacaan sensor dengan `expected_range` di manifest | Pengguna harus memberikan rentang; nilai tidak normal tidak membuktikan sensor rusak |
| `telemetry.constant_value` | Mendeteksi setidaknya 5 pembacaan identik; dapat diubah dengan `--constant-min-samples` | Nilai stabil bisa saja wajar |
| `telemetry.missing_interval` | Mendeteksi jeda yang melebihi `expected_interval_seconds` ditambah `tolerance_seconds` di manifest | Batas awal dan akhir pengambilan data tidak diketahui |
| `telemetry.invalid_value` | Mendeteksi nilai pengukuran yang hilang atau bukan numerik | String numerik dinormalisasi jika memungkinkan |
| `telemetry.rate_of_change` | Membandingkan pembacaan bertimestamp yang berurutan dengan `max_rate_of_change` di manifest | Memerlukan satuan dan timestamp yang dapat dibandingkan |
| `mqtt.malformed_payload` | Memeriksa sintaks JSON pada field string `payload` | Tidak memvalidasi skema payload sembarang |
| `mqtt.required_field_missing` | Memeriksa `telemetry.required_fields` yang dikonfigurasi pada payload JSON | Hanya memeriksa keberadaan field |
| `ai.telemetry_anomaly` | Membandingkan nilai numerik dengan baseline sehat robust per sensor yang dilatih secara lokal | Memerlukan artefak model dan sensor yang dikenal; anomali adalah sinyal investigasi, bukan bukti kegagalan perangkat |

Deteksi ketidakcocokan konfigurasi dan kriteria penerimaan yang lebih lengkap masih direncanakan. Laporan mempertahankan status `inconclusive` jika bukti yang sesuai tidak tersedia.
