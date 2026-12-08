> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_08`, path input adalah `..\SPS_Tahap_02\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# Tahap 08 — Feature Extraction & Validation

Input: folder `output` hasil Tahap 02 (memuat manifest.csv dan recordings/). Program membaca 1.682 rekaman tanpa menimpa input. Python 3.13.5 digunakan untuk pengujian referensi.

```powershell
python -m pip install -r requirements.txt
python features.py "path/to/SPS_Tahap_02/output"
python -m pytest -q
```

`output/metrics.csv` memuat akurasi pooled out-of-fold, balanced accuracy, mean/SD akurasi lipatan; regresi dilaporkan R² dan RMSE pooled leave-one-mixture-out. Prediksi dan ringkasan lipatan disimpan. `test_first_run.txt` menyimpan kegagalan ekspektasi awal integral trapesium (10 seharusnya 8), yang sudah dikoreksi; `test_log.txt` adalah hasil akhir.

## Definisi fitur dan batas
- Fitur waktu per kanal berurutan: mean mentah, max/min terhadap rerata 10% awal, integral trapesium terhadap indeks, beda-sampel maksimum. Baseline adalah referensi numerik, bukan udara bersih terverifikasi. SG orde 2 dilakukan per unit; window Beef 15, Pork 11, Mixed 9, Staircase 5, Calibration 11, Polymer 9. Pork hanya 8 MQ, Mixed hanya 6 MOX, Calibration hanya 39 kanal gas; Beef 11, Staircase 30, Polymer 56.
- Pork dan Mixed: deskriptor DFT magnitudo dua sisi yang diambil dari bin nonnegatif (tanpa penggandaan), dibagi N, K=16 dan K=32 per kanal. Pork panjang rekaman berbeda sehingga bin indeks tidak identik secara fisik; tidak diklaim sebagai frekuensi Hz yang sama. Label S tidak diterjemahkan menjadi persen komposisi.
- NH3/H2: log1p puncak absolut 10 kanal, lalu integral sinyal 10 kanal terhadap indeks; SG21. Ridge alpha=1, LOO kondisi. Satuan target tidak terdokumentasi; RMSE dalam satuan file. Tidak ada klaim ppm.
- Beef: blok 30 sampel non-overlap, label mayoritas, leave-one-cut-out; bukan evaluasi deteksi waktu transisi atau TVC.
- Fruit: fusi median/rerata per objek dan tanggal UTC, bukan sensor simultan; urutan fitur NIR1–6, mq135, mq4, tgs2602. Semua empat sensor harus ada; label nonkosong harus konsisten, tidak ada imputasi label per baris. GroupKFold berdasarkan objek. Tidak menguji generalisasi komoditas baru. Filtered di sini agregasi median, bukan filter temporal.
- Calibration: segmen 1 s terpanjang dengan seluruh 39 kanal finite dan >= -1000. 1 rekaman tanpa label terurai dikecualikan. Dalam batch Desember digunakan 5-fold; Desember→April pada 10 kelas bersama tanpa koreksi domain. Januari/Mei hanya fitur. Silhouette dan PCA deskriptif bukan validasi prediksi atau koreksi drift.
- Polymer: 47 blok kandidat 80 sampel, 40 sisa; sumber tidak memetakan label ke blok, alignment tidak diverifikasi. Hanya fitur/PCA, tidak ada akurasi.
- Mixed augmented: split record-level mungkin berisi kerabat augmentasi; semua metrik hanya eksplorasi internal. Pork dan Staircase juga tidak memiliki kelompok sumber terverifikasi. Tidak ada klaim generalisasi independen.
- StandardScaler dan imputer berada dalam pipeline pelatihan tiap fold; PCA grafik fit seluruh data hanya untuk eksplorasi. Hyperparameter tetap, bukan hasil tuning. Kode Rust/GUI belum masuk tahap ini.

Acuan: Ahmad Radhy, Modul SPS Lanjut Pengolahan Sinyal E-Nose (2026), Bab 5 dan Bab 7; SPS 160 Slide Akademik (2026), audit data dan validasi. Dataset asli tidak disertakan dalam paket ini; periksa lisensi sebelum publikasi.
