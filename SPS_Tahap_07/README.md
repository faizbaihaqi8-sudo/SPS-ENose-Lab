> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_07`, path input adalah `..\SPS_Tahap_02\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# Tahap 7 — Digital Filtering

Input: folder `output` hasil Tahap 2 (manifest.csv + recordings/). Tidak menggunakan dataset hasil smoothing sebagai input; perbandingan dimulai dari raw agar efek tiap filter dapat dipisahkan. Satu kanal representatif per rekaman, sama dengan Tahap 5. Data asli tidak diubah.

```powershell
python -m pip install -r requirements.txt
python digital_filtering.py "..\..\SPS_Tahap_02_Standardisasi\SPS_Tahap_02\output"
python -m pytest -q
```
Path contoh mengikuti struktur ekstraksi dua tingkat. Sesuaikan bila berbeda. `--out` opsional. Output NPZ menyimpan raw, axis, 5 filtered columns, mask bersama, flag Hampel, segmen, metadata. CSV filter_metrics.csv dan summary.csv untuk analisis. Grafik di output/figures. Semua 1.682 rekaman dicatat; data tak valid dan ujung tanpa jendela berupa NaN. Causal IIR diinisialisasi dengan kondisi awal steady-state pada tiap segmen; output filtfilt memakai odd padding eksplisit dan tidak tersedia jika N <= padlen. Statistik komparatif hanya pada irisan finite kelima metode; tidak berarti transient tepi IIR hilang. Cutoff bersifat demonstratif, bukan hasil optimasi. Fruit dan Pork/NH3/H2 memakai indeks; Staircase memakai cycles/V; Calibration hanya interval tepat 1 s. Hasil Hampel dengan MAD nol dapat menandai perubahan sah; flag bukan ground truth. Filtfilt/median/Hampel centered hanya luring. Output Rust adalah draft inti, tidak dieksekusi (compiler tidak tersedia). Log adalah hasil eksekusi lingkungan komputasi asisten, bukan laptop pengguna. Jangan unggah data turunan sebelum periksa lisensi.
