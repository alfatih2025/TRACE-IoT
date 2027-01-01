# Evaluasi model anomali

`trace-iot evaluate-model` membandingkan prediksi baseline model dengan label referensi pada input terpisah. Gunakan data yang tidak dipakai untuk melatih baseline agar hasil evaluasi tidak terlalu optimistis.

```bash
trace-iot evaluate-model \
  --model ./models/normal.json \
  --input ./data/labeled-test.csv \
  --label-column label \
  --output ./evaluation.json
```

CSV atau JSON/JSONL harus memiliki field sensor dan nilai yang didukung TRACE-IoT (`sensor_id` dan salah satu dari `value`, `reading`, atau `measurement`). Setiap record yang dievaluasi wajib memiliki label `normal` atau `anomaly`; penulisan huruf besar/kecil diabaikan. Nilai label lain atau label kosong menghasilkan error agar record tidak diam-diam hilang dari evaluasi.

Laporan menyertakan true positive, false positive, true negative, false negative, precision, recall, F1, false-positive rate, dan accuracy secara agregat serta per sensor. Metrik yang penyebutnya nol bernilai `null`. Record tanpa angka yang dapat dinilai atau sensor yang tidak ada pada model dihitung sebagai `unscored`, dengan jumlah berdasarkan alasan dan sensor. Record unscored tidak dimasukkan ke confusion matrix atau denominator metrik.

Model menyimpan waktu pelatihan serta SHA-256 dan jumlah record input yang berhasil diparse, tanpa menyimpan path atau record mentah. Metadata tersebut disertakan dalam hasil evaluasi untuk membantu melacak baseline yang dipakai.

Metrik pada satu dataset bukan jaminan performa lapangan. Evaluasi perlu mencakup variasi operasi normal, beberapa jenis gangguan, dan sensor yang relevan. Periksa metrik per sensor, khususnya false-positive rate, sebelum memilih ambang untuk penggunaan operasional.
