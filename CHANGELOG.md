# Catatan perubahan

## Unreleased

- Menambahkan baseline anomali robust lokal per sensor dengan perintah `train-model` dan opsi `analyze --model`.
- Menambahkan `evaluate-model` untuk menghitung metrik klasifikasi dari telemetri berlabel per sensor dan agregat.
- Menyimpan waktu pelatihan serta hash dan jumlah record input pada metadata artefak model.
- Menyertakan hasil AI sebagai temuan berbasis bukti dan mempertahankan artefak model saat insiden diputar ulang.
- Memperbaiki perbandingan verifikasi agar temuan dengan rule yang sama tetap dibandingkan per sensor; memperketat validasi model dan manifest.
- Mendokumentasikan kebutuhan baseline sehat, ambang, dan batasan inferensi.

## 0.1.0: MVP CLI awal

- Menambahkan validasi manifest, impor lokal teks/JSON/JSONL/CSV, diagnostik deterministik, laporan JSON/Markdown, penyimpanan dan pemutaran ulang insiden, perbandingan dengan baseline, serta pemasangan skill portabel.
- Menambahkan contoh awal, skema, dokumentasi, dan tes unit.
- MCP, input langsung dari perangkat/layanan, REST API, dashboard, dan penjelasan LLM masih direncanakan.
