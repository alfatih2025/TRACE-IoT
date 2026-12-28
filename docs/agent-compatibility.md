# Kompatibilitas agent

Agent Skill portabel kanonis berada di `skills/trace-iot/`. Perintah `trace-iot install-skill HOST` menyalinnya ke `.agents/skills/trace-iot/` (Codex), `.github/skills/trace-iot/` (Copilot), atau `.claude/skills/trace-iot/` (Claude Code) di dalam direktori proyek yang dipilih. Installer tidak memasang atau mengonfigurasi host agent.

Penemuan skill bergantung pada host dan versinya. Untuk menjalankan CLI, host harus memiliki akses shell dan lingkungan Python, serta izin membaca bukti proyek. Repositori ini belum memiliki matriks host-versi yang sudah diuji. Integrasi MCP belum diterapkan di MVP ini.
