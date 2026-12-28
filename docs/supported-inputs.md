# Format bukti yang didukung

| Format | Perilaku | Asal data |
|---|---|---|
| `.txt`, `.log`, teks lain | Satu peristiwa per baris yang tidak kosong; mengenali timestamp mirip ISO dan istilah error/reconnect umum | Berkas dan baris |
| `.jsonl` | Satu nilai JSON per baris yang tidak kosong; baris rusak menjadi peringatan, sedangkan baris valid tetap diproses | Berkas dan baris |
| `.json` | Objek utama, objek dengan array `events`, atau array utama | Berkas dan indeks catatan |
| `.csv` | Memerlukan baris header; field timestamp, komponen/perangkat, tingkat keparahan, dan pengukuran umum dinormalisasi | Berkas dan nomor baris data |

Field timestamp dapat bernama `timestamp`, `time`, atau `ts`. Timestamp tanpa zona waktu menggunakan zona waktu proyek dari manifest jika tersedia; jika tidak, UTC digunakan dan ditandai sebagai hasil inferensi. Nama pengukuran deret waktu CSV/JSON yang diterima adalah `value`, `reading`, dan `measurement`. Untuk mengorelasikan sumber yang berbeda, sertakan pengenal komponen dan pesan yang stabil. Aturan MVP saat ini tidak menganggap kedekatan timestamp perkiraan sebagai bukti bahwa pesan terkirim.

Input yang rusak dicatat dalam peringatan parsing dan tidak dimasukkan ke peristiwa yang dinormalisasi. Laporan menyamarkan kunci dan nilai umum yang menyerupai kredensial. Simpan berkas asli dengan aman karena bukti insiden yang dinormalisasi adalah artefak analisis, bukan sistem arsip lengkap.
