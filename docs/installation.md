# Instalasi

TRACE-IoT memerlukan Python 3.11 atau lebih baru. Dari checkout, buat dan aktifkan virtual environment, lalu jalankan `python -m pip install -e .`. Perintah ini memasang CLI `trace-iot`. PyYAML adalah satu-satunya dependensi runtime inti. Extra opsional `mcp` disediakan untuk server MCP mendatang dan saat ini belum menyediakan perintah MCP.

Jalankan `trace-iot --help` untuk melihat CLI yang tersedia. Untuk memasang skill ke proyek, jalankan `trace-iot install-skill codex|copilot|claude --project PATH`.
