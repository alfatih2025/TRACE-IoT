# Peta jalan

## Sudah diterapkan di MVP saat ini

### Penyiapan dan validasi proyek

- Paket Python 3.11+ yang dapat dipasang, dengan perintah `trace-iot` dan perintah `init` untuk membuat manifest YAML awal.
- `validate` memeriksa versi skema, nama/zona waktu proyek, ID komponen, rentang sensor, hubungan antarkomponen, dan pengaturan interval telemetri. Pesan kesalahan mengacu pada field yang perlu diperbaiki.
- JSON Schema berversi untuk manifest dan laporan tersedia di `schemas/`.

### Impor dan normalisasi bukti

- `analyze` membaca log teks/serial, objek/array JSON, JSON Lines, dan CSV dari berkas tunggal maupun direktori.
- Peristiwa mempertahankan jalur dan baris/catatan sumber, kualitas timestamp, jenis sumber, ID komponen jika tersedia, atribut yang dinormalisasi, dan ID bukti yang stabil.
- Parser JSONL tetap memproses catatan valid jika ada baris lain yang rusak, serta melaporkan jumlah baris yang dilewati/rusak dan peringatannya.
- Field umum dan nilai inline yang menyerupai kredensial disamarkan pada peristiwa yang dinormalisasi dan laporan. Berkas input tidak diubah.
- Hash SHA-256 input disertakan dalam metadata analisis yang disimpan.

### Diagnostik deterministik dan laporan

- Aturan saat ini memeriksa bukti kegagalan publish MQTT, peristiwa koneksi berulang, timestamp sumber yang mundur, rentang telemetri, nilai konstan, nilai telemetri yang hilang/tidak valid, jeda sampling yang diharapkan, laju perubahan yang dikonfigurasi, payload JSON yang rusak, dan field payload MQTT wajib yang dikonfigurasi.
- Hasil aturan memuat status, aturan/versi, parameter, ID bukti, dan batasan. Hubungan antarkomponen yang dikonfigurasi juga menghasilkan korelasi berdasarkan ID yang sama persis, kecocokan perkiraan dalam jendela timestamp, atau hasil yang secara eksplisit menyatakan bukti tidak cukup/tidak cocok.
- Laporan dapat dibuat dalam Markdown untuk dibaca orang atau JSON untuk tool. Laporan memuat ringkasan parsing, temuan, indeks bukti, hipotesis jika didukung bukti, batasan, dan pemeriksaan lanjutan.
- Model anomali baseline robust opsional dapat dilatih dari data sehat dan digunakan pada analisis berikutnya. Artefak menyimpan statistik per sensor, tanpa rekaman mentah.
- `evaluate-model` menghitung confusion counts, precision, recall, F1, false-positive rate, dan accuracy agregat maupun per sensor dari record berlabel.

### Insiden, verifikasi, dan alur agent

- `analyze --save` menyimpan bundel insiden offline berisi bukti yang dinormalisasi, hash, proyek/konfigurasi yang disamarkan, temuan, serta versi engine/ruleset.
- `report`, `replay`, dan `verify` dapat menampilkan insiden tersimpan, menjalankan ulang bukti yang direkam tanpa menimpa insiden lama, dan membandingkan status aturan pada insiden baseline dengan insiden setelah perubahan.
- Agent Skill portabel kanonis tersedia dengan target pemasangan untuk Codex, GitHub Copilot, dan Claude Code. Skill ini mengarahkan analisis berbasis bukti dan mewajibkan pelaporan ketidakpastian serta verifikasi.
- Repositori menyertakan contoh log/manifest, tes unit, panduan instalasi, dokumentasi input yang didukung, catatan arsitektur, serta panduan keamanan dan privasi.

### Penggunaan singkat

```bash
python -m pip install -e .
trace-iot init
trace-iot validate trace-iot.yaml
trace-iot analyze --project trace-iot.yaml --input ./logs --format markdown
trace-iot analyze --project trace-iot.yaml --input ./logs --format json --save
trace-iot report --incident INC-... --format markdown
trace-iot replay INC-...
trace-iot verify --before INC-... --after INC-...
```

## Pengembangan selanjutnya

### Diagnostik inti dan kontrak data

- Tambahkan pemeriksaan ketidakcocokan konfigurasi secara eksplisit dan pemeriksaan peristiwa pipeline yang diharapkan berdasarkan bukti perangkat, broker, backend, dan penyimpanan.
- Perluas korelasi lintas lapisan berdasarkan ID pesan, topik, kualitas timestamp, hubungan komponen yang dikonfigurasi, dan ketidakpastian jam. Kecocokan jendela timestamp saat ini hanya perkiraan dan tidak membuktikan pesan terkirim.
- Validasi laporan runtime dan manifest terhadap JSON Schema yang diterbitkan, serta berikan konteks field/baris yang lebih tepat untuk kesalahan validasi YAML.
- Tambahkan kondisi penerimaan verifikasi yang dapat dikonfigurasi, pemeriksaan jendela pengambilan data, dan perbandingan status `resolved`/`persistent`/`new`/`inconclusive` yang lebih terperinci.
- Lengkapi fixture dan tes aturan untuk payload rusak, field MQTT wajib, telemetri tidak valid, interval yang hilang, batas rentang, kasus tepi zona waktu, dan penyamaran.

### Kompatibilitas agent dan MCP

- Uji penemuan skill dan eksekusi CLI terhadap versi Codex, GitHub Copilot, dan Claude Code yang ditetapkan; terbitkan matriks kompatibilitas yang sudah diuji.
- Terapkan server MCP hanya-baca opsional setelah kontrak CLI stabil, dimulai dengan transport `stdio` lokal dan skema berbatas yang eksplisit.
- Tambahkan tes kontrak MCP dan dokumentasikan penyiapan, kesalahan, host yang didukung, serta izinnya.

### Integrasi berikutnya

- Tambahkan impor langsung serial dan MQTT yang hanya-baca dan harus diaktifkan secara eksplisit, dengan perilaku izin lokal serta penanganan data yang jelas.
- Pertimbangkan REST API dan dashboard lokal setelah alur CLI offline terbukti berguna.
- Kumpulkan dataset evaluasi IoT yang representatif dan gunakan `evaluate-model` untuk mengukur false positive per sensor serta kondisi operasi.
- Tetapkan panduan versi, pembaruan, dan deteksi pergeseran baseline setelah data lapangan tersedia.
- Tambahkan adaptor penjelasan LLM opsional hanya setelah temuan deterministik dan model anomali bermanfaat. Pertahankan dukungan offline dan cegah adaptor mengubah hasil aturan.

### Kualitas rilis

- Siapkan dataset berlabel sehat/rusak/inconclusive seperti yang dijelaskan dalam PRD dan ukur false positive serta hasil deteksi untuk tiap aturan.
- Benchmark bundel bukti besar dan dokumentasikan hardware acuan serta performa yang terukur.
- Jalankan CI untuk versi Python/platform yang didukung, tinjau perilaku packaging dan keamanan, serta pelihara catatan perubahan dan dokumentasi kompatibilitas setiap rilis.
