# Arsitektur

MVP ini berupa paket Python dengan CLI. `core.py` memvalidasi manifest YAML, mengimpor bukti lokal berformat teks/JSON/JSONL/CSV, menormalkan peristiwa beserta asal-usulnya, menyamarkan konten yang menyerupai kredensial, menjalankan pemeriksaan deterministik, dan membuat laporan Markdown. `ai_model.py` melatih dan menjalankan baseline robust per sensor secara lokal; pengguna harus menyediakan data baseline sehat. `storage.py` menyimpan serta memutar ulang bundel insiden secara offline dan membandingkan status aturan. `cli.py` menyediakan operasi tersebut untuk pengguna dan skrip.

Engine tidak bergantung pada LLM dan tidak terhubung ke perangkat atau layanan. Model anomali berjalan pada host Python dan hasilnya menjadi temuan tambahan dengan referensi bukti; inferensi microcontroller belum tersedia. MCP dan integrasi langsung belum tersedia. Instruksi agent kanonis disimpan di `skills/trace-iot/` dan disalin oleh CLI ke direktori khusus host.
