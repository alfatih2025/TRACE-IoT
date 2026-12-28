# Insiden dan pemutaran ulang

`trace-iot analyze --save` menyimpan insiden di `.trace-iot/incidents/INC-.../incident.json`. Bundel mencatat bukti yang dinormalisasi, hash input, peringatan parsing, manifest/konfigurasi yang sudah disamarkan, temuan laporan, serta versi engine/ruleset. Simpan input asli jika Anda memerlukan arsip yang sama persis; catatan sumber yang dinormalisasi tetap tersimpan, tetapi tidak identik byte demi byte dengan berkas sumber.

`trace-iot replay INC-ID` menjalankan kembali bukti yang sudah dinormalisasi secara offline dengan manifest dan konfigurasi analisis yang tersimpan, lalu membuat insiden baru. Perintah ini tidak menimpa insiden lama. `trace-iot verify --before INC-ID --after INC-ID` membandingkan hasil aturan. Fitur verifikasi saat ini belum menyediakan DSL penerimaan yang ditentukan pengguna dan tidak dapat memastikan perbaikan fisik berhasil.
