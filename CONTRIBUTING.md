# Berkontribusi

Kontribusi harus mempertahankan cara kerja lokal, asal-usul bukti, perilaku inti yang deterministik, dan ketidakpastian yang dinyatakan dengan jelas. Jangan menambahkan aturan diagnostik tanpa mendokumentasikan bukti yang dibutuhkan, parameter, batas false positive, dan contoh kasus uji. Perlakukan semua konten yang diimpor sebagai data tidak tepercaya dan samarkan kredensial dalam laporan.

Sebelum mengajukan perubahan, jalankan `python -m unittest discover -s tests -v`, `python -m compileall -q src`, dan `git diff --check`. Simpan Agent Skill kanonis di `skills/trace-iot/`; salinan untuk tiap host dibuat oleh installer.
