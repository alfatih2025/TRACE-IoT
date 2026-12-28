# Arsitektur

MVP ini berupa paket Python dengan CLI. `core.py` memvalidasi manifest YAML, mengimpor bukti lokal berformat teks/JSON/JSONL/CSV, menormalkan peristiwa beserta asal-usulnya, menyamarkan konten yang menyerupai kredensial, menjalankan pemeriksaan deterministik, dan membuat laporan Markdown. `storage.py` menyimpan serta memutar ulang bundel insiden secara offline dan membandingkan status aturan. `cli.py` menyediakan operasi tersebut untuk pengguna dan skrip.

Engine tidak bergantung pada LLM dan tidak terhubung ke perangkat atau layanan. MCP dan integrasi langsung belum tersedia. Instruksi agent kanonis disimpan di `skills/trace-iot/` dan disalin oleh CLI ke direktori khusus host.
