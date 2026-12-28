# Workflow reference

## Menafsirkan status

- `passed`: pemeriksaan berjalan dan tidak menemukan kondisi kegagalan yang dikonfigurasi dalam bukti yang diberikan.
- `failed`: pemeriksaan menemukan kondisi yang dikonfigurasi. Ini merupakan bukti gejala, bukan bukti akar masalah.
- `inconclusive`: data yang dibutuhkan tidak tersedia atau terlalu terbatas untuk mengevaluasi kondisi.

Selalu laporkan parameter aturan dan batasannya. Hipotesis adalah kemungkinan yang didukung oleh temuan, bukan probabilitas yang telah dikalibrasi. Tidak adanya bukti bukan bukti bahwa suatu peristiwa tidak terjadi.

## Perintah yang aman

Semua perintah saat ini berjalan lokal dan hanya-baca terhadap bukti maupun perangkat. `init`, `analyze --save`, `replay`, dan `install-skill` menulis berkas; jelaskan jalur tujuan jika relevan. Jangan melakukan tindakan pada perangkat hanya berdasarkan laporan.
