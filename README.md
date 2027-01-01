# TRACE-IoT

TRACE-IoT adalah perangkat bantu Python lokal untuk menyelidiki masalah IoT dari manifest proyek, log, dan berkas telemetri. TRACE-IoT menormalkan bukti yang diberikan, menjalankan pemeriksaan deterministik, lalu membuat laporan yang menghubungkan setiap temuan ke catatan sumber. Alur kerja utama tidak memerlukan LLM, koneksi ke perangkat, atau akses jaringan.

> **Status saat ini:** MVP CLI awal. TRACE-IoT membantu menyelidiki bukti yang diberikan. Perangkat ini tidak menjamin menemukan semua gangguan, membuktikan akar masalah fisik, atau memperbaiki perangkat.

## Fitur yang tersedia

- Paket Python 3.11+ dan antarmuka baris perintah `trace-iot`.
- Pembuatan dan validasi manifest YAML, termasuk versi skema, nama proyek dan zona waktu, ID komponen, hubungan antarkomponen, rentang sensor, serta pengaturan telemetri.
- Impor lokal log teks/serial, objek dan array JSON, JSON Lines, serta CSV. Direktori dipindai secara rekursif untuk mencari ekstensi berkas yang didukung.
- Normalisasi bukti dengan jalur sumber dan nomor baris/catatan, kualitas timestamp, ID peristiwa, hash input, peringatan parsing, dan penyamaran nilai yang menyerupai kredensial.
- Aturan deterministik untuk kegagalan publish MQTT, peristiwa koneksi berulang, timestamp yang mundur, rentang telemetri, pembacaan konstan, nilai tidak valid, jeda sampling, laju perubahan yang dikonfigurasi, payload JSON yang tidak valid, dan field payload wajib yang dikonfigurasi.
- Model anomali lokal opsional yang mempelajari baseline robust per sensor dari data sehat dan mengaitkan hasilnya ke bukti sumber.
- Korelasi hubungan antarkomponen memakai ID yang sama atau jendela timestamp perkiraan yang diberi label secara jelas.
- Laporan JSON dan Markdown yang memuat status, referensi bukti, parameter, batasan, dan pemeriksaan lanjutan yang disarankan.
- Penyimpanan insiden secara offline, pembuatan ulang laporan, pemutaran ulang, serta perbandingan status aturan sebelum dan sesudah perubahan.
- Agent Skill portabel kanonis dan target pemasangan untuk Codex, GitHub Copilot, serta Claude Code.
- Contoh proyek dan bukti, JSON Schema, tes, dan dokumentasi.

Lihat [aturan diagnostik](docs/diagnostic-rules.md) untuk perilaku dan batasan setiap aturan.

## Instalasi

TRACE-IoT memerlukan Python 3.11 atau lebih baru. Pasang dari checkout:

```bash
python -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\activate
python -m pip install -e .
trace-iot --help
```

Dependensi inti adalah PyYAML dan tzdata. TRACE-IoT tidak memerlukan GPU atau kunci API LLM.

## Mulai cepat

```bash
# Buat manifest awal. Perintah ini tidak menimpa berkas yang sudah ada.
trace-iot init

# Validasi manifest.
trace-iot validate trace-iot.yaml

# Analisis direktori bukti dan tampilkan laporan yang mudah dibaca.
trace-iot analyze --project trace-iot.yaml --input ./logs --format markdown

# Buat laporan untuk mesin dan simpan bundel insiden.
trace-iot analyze --project trace-iot.yaml --input ./logs --format json --save
```

Repositori menyediakan contoh manifest di [`examples/projects/trace-iot.yaml`](examples/projects/trace-iot.yaml) dan bukti di [`examples/logs/`](examples/logs/):

```bash
trace-iot validate examples/projects/trace-iot.yaml
trace-iot analyze --project examples/projects/trace-iot.yaml --input examples/logs --format markdown
```

## Referensi CLI

```text
trace-iot init [--path PATH]
trace-iot validate MANIFEST
trace-iot train-model --input PATH [PATH ...] [--project MANIFEST]
                       [--output PATH] [--min-samples N] [--threshold N]
trace-iot evaluate-model --model PATH --input PATH [PATH ...]
                          [--project MANIFEST] [--label-column NAME] [--output PATH]
trace-iot analyze --input PATH [PATH ...] [--project MANIFEST]
                    [--format markdown|json] [--output PATH] [--save]
                    [--model PATH]
                    [--constant-min-samples N] [--reconnect-threshold N]
trace-iot report --incident INCIDENT_ID [--format markdown|json] [--output PATH]
trace-iot replay INCIDENT_ID [--format markdown|json]
trace-iot verify --before INCIDENT_ID --after INCIDENT_ID [--output PATH]
trace-iot install-skill codex|copilot|claude [--project PATH]
```

## Model anomali opsional

Model awal TRACE-IoT adalah baseline robust lokal per sensor. Latih model menggunakan rekaman yang diketahui berasal dari kondisi normal; data pelatihan harus mencakup variasi operasi sehat yang relevan. Setiap sensor memerlukan setidaknya 8 pembacaan numerik secara default.

```bash
# Latih dari data normal; contoh model tidak ditimpa jika sudah ada.
trace-iot train-model --project trace-iot.yaml --input ./data/normal --output ./models/normal.json

# Terapkan baseline ke bukti baru.
trace-iot analyze --project trace-iot.yaml --input ./data/incident --model ./models/normal.json --format markdown

# Evaluasi model dengan data terpisah yang memiliki kolom label normal/anomaly.
trace-iot evaluate-model --model ./models/normal.json --input ./data/labeled-test.csv --label-column label --output ./evaluation.json
```

Model memakai median dan skala MAD (dengan IQR sebagai fallback) untuk menghitung skor robust. Ambang bawaan adalah 3.5. Temuan `ai.telemetry_anomaly` menyertakan sensor, versi model, jumlah sampel, skor maksimum, dan ID peristiwa terkait. Artefak model menyimpan waktu pelatihan dan hash input, tanpa merekam data mentah. Model hanya bisa menilai sensor yang ada di baseline; skala dan ambang perlu dievaluasi dengan data proyek. Skor anomali menunjukkan pembacaan yang perlu ditinjau, bukan bukti kerusakan. Fitur ini berjalan di host Python dan belum melakukan inferensi di microcontroller.

`evaluate-model` membutuhkan label `normal` atau `anomaly` pada tiap record yang diuji. Hasil JSON memuat precision, recall, F1, false-positive rate, accuracy, confusion counts agregat dan per sensor. Sensor yang tidak dikenal model atau record tanpa nilai numerik dihitung sebagai `unscored`, bukan dianggap prediksi normal. Gunakan data evaluasi yang tidak dipakai untuk melatih baseline. Lihat [panduan evaluasi model](docs/model-evaluation.md).

Perintah `analyze` memerlukan setidaknya satu `--input`. Manifest proyek bersifat opsional. Tanpa manifest, rentang dan interval khusus proyek tidak diketahui sehingga aturan yang memerlukan nilai tersebut bisa berstatus `inconclusive`. Opsi `--output` menulis laporan ke berkas. Opsi `--save` menyimpan bundel insiden di `.trace-iot/incidents/`. Perintah `replay` membuat insiden baru dan mempertahankan insiden sebelumnya. Perintah `verify` menulis JSON ke standard output kecuali opsi `--output` digunakan.

## Manifest proyek

Manifest menggunakan YAML dengan versi skema `1.0`, nama proyek, zona waktu opsional, daftar komponen, hubungan antarkomponen, dan pengaturan telemetri. ID komponen harus unik, dan ujung hubungan harus mengacu pada komponen yang dideklarasikan. Contoh:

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

`max_rate_of_change` adalah perubahan maksimum per detik yang diberikan oleh pengguna proyek. Nilai ini mengasumsikan satuan sensor dapat dibandingkan. Lihat [rincian manifest](docs/project-manifest.md) dan [skema JSON](schemas/project-manifest.schema.json).

## Bukti yang didukung

| Input | Bentuk yang didukung | Asal data yang dipertahankan |
|---|---|---|
| Teks (`.txt`, `.log`) | Satu peristiwa per baris yang tidak kosong; mengenali timestamp mirip ISO dan istilah error/reconnect umum | Berkas dan baris |
| JSONL (`.jsonl`) | Satu objek/nilai JSON per baris; baris yang rusak diberi peringatan dan dilewati secara terpisah | Berkas dan baris |
| JSON (`.json`) | Objek, objek dengan array `events`, atau array objek peristiwa | Berkas dan indeks catatan |
| CSV (`.csv`) | Catatan dengan header; field timestamp, komponen/perangkat, dan pengukuran umum dinormalisasi | Berkas dan nomor baris data |

Kunci timestamp dapat bernama `timestamp`, `time`, atau `ts`. Timestamp tanpa zona waktu memakai zona waktu manifest; jika tidak tersedia, UTC dianggap sebagai asumsi. Kunci pengukuran dapat bernama `value`, `reading`, atau `measurement`. Lihat [rincian format input](docs/supported-inputs.md).

## Laporan dan cara membaca hasil

Setiap aturan melaporkan `passed`, `failed`, atau `inconclusive`. Status `passed` berarti kondisi yang dikonfigurasi tidak ditemukan pada bukti yang diberikan. Status `failed` berarti kondisi tersebut ditemukan, bukan berarti akar masalah fisik telah terbukti. Status `inconclusive` berarti bukti yang diperlukan atau sesuai tidak tersedia. Temuan menyertakan ID bukti. Laporan Markdown juga menyertakan indeks bukti dengan jalur sumber dan nomor baris/catatan.

Laporan memuat ringkasan impor, peringatan parsing, versi engine dan ruleset, temuan, parameter, batasan, korelasi, hipotesis jika didukung bukti, serta pemeriksaan lanjutan. Field dan nilai yang menyerupai kredensial disamarkan. Laporan dan bundel insiden masih dapat memuat ID perangkat, topik, jalur berkas, dan rincian teknis sensitif lainnya. Tinjau berkas tersebut sebelum membagikannya.

## Insiden dan perbandingan perbaikan

```bash
# Simpan analisis sebagai insiden.
trace-iot analyze --project trace-iot.yaml --input ./before --format json --save

# Tampilkan atau putar ulang insiden yang tersimpan.
trace-iot report --incident INC-... --format markdown
trace-iot replay INC-...

# Bandingkan insiden dasar dengan insiden setelah perubahan.
trace-iot verify --before INC-... --after INC-...
```

Bundel menyimpan bukti yang dinormalisasi, hash input, manifest/konfigurasi yang sudah disamarkan, temuan, serta versi engine dan ruleset. Verifikasi membandingkan hasil aturan dan memberi label `resolved`, `persistent`, `new`, atau `inconclusive`. Verifikasi tidak membuktikan bahwa perbaikan fisik berhasil di luar bukti yang diberikan.

## Agent Skill

Skill portabel kanonis tersedia di [`skills/trace-iot/SKILL.md`](skills/trace-iot/SKILL.md). Pasang ke proyek dengan salah satu perintah berikut:

```bash
trace-iot install-skill codex --project .
trace-iot install-skill copilot --project .
trace-iot install-skill claude --project .
```

Installer menyalin skill ke direktori proyek yang sesuai dengan host. Cara host menemukan skill dan izin shell bergantung pada agent dan versinya. Matriks kompatibilitas yang sudah diuji masih direncanakan. Lihat [kompatibilitas agent](docs/agent-compatibility.md).

## Pekerjaan yang belum selesai

- Aturan yang lebih luas untuk ketidakcocokan konfigurasi dan peristiwa pipeline yang diharapkan, serta korelasi lintas lapisan berbasis pesan yang lebih lengkap. Kecocokan jendela timestamp tetap berupa perkiraan dan tidak membuktikan pesan terkirim.
- Validasi JSON Schema yang terintegrasi dengan validasi runtime, diagnostik sumber YAML dengan baris yang lebih tepat, serta cakupan kasus tepi importer dan aturan yang lebih luas.
- Kondisi penerimaan yang ditentukan pengguna dan pemeriksaan jendela pengambilan data untuk verifikasi.
- Pengujian kompatibilitas versi tetap untuk host agent dan publikasi matriks kompatibilitas.
- Server MCP hanya-baca beserta tes tool dan kontraknya.
- Impor serial dan MQTT langsung yang bersifat opsional, lalu pertimbangan untuk REST API dan dashboard lokal.
- Adaptor penjelasan LLM opsional, dengan hasil aturan deterministik tetap menjadi acuan.
- Dataset evaluasi berlabel, pengukuran false positive per aturan, benchmark performa, dan CI untuk platform yang didukung.

Rencana bertahap dan catatan ruang lingkup tersedia di [roadmap](docs/roadmap.md). MCP, integrasi langsung, API/dashboard, dan penjelasan LLM belum termasuk dalam MVP CLI saat ini.

## Pengembangan

```bash
python -m unittest discover -s tests -v
python -m compileall -q src
git diff --check
```

Lihat [arsitektur](docs/architecture.md), [instalasi](docs/installation.md), [keamanan dan privasi](docs/security-and-privacy.md), [pemutaran ulang insiden](docs/incident-replay.md).
