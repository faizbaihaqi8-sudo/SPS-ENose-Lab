> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_05`, path input adalah `..\SPS_Tahap_02\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# SPS Tahap 05 — Convolution

Input: direktori `output` Tahap 2 yang berisi manifest.csv dan recordings/. Tidak menggunakan kombinasi Tahap 4 sebagai input otomatis; sinyal kanal asli lebih sesuai untuk mengevaluasi smoothing.

## Reproduksi (Windows PowerShell)
Ekstrak paket Tahap 5. Masuk ke direktori yang berisi convolution.py. Buat venv, pasang dependensi, kemudian jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe convolution.py "PATH_KE_OUTPUT_TAHAP_02"
.\.venv\Scripts\python.exe -m pytest -q
```
Ganti PATH_KE_OUTPUT_TAHAP_02 dengan path sebenarnya. Contoh jika kedua tahap memiliki struktur folder ZIP yang sama dan berada di root proyek: `..\..\SPS_Tahap_02_Standardisasi\SPS_Tahap_02\output`. Program tidak membutuhkan Datasets.zip secara langsung. Output dibuat di `output/` relatif terhadap lokasi script. Jangan hapus data asli.

## Kebijakan
Satu kanal tetap per rekaman: Beef MQ135, Pork MQ2, NH3/H2 Feature 8, Mixed MOX4, Polymer IDA1 S1, Staircase MOS1, Calibration G01, Fruit NIR1 atau kanal gas tunggal. M berturut-turut 21,5,21,9,9,5,11,5. Gaussian sigma=M/6, SG polinomial derajat 2; ketiganya simetris. M dipilih untuk demonstrasi, bukan optimum. Output centered valid, NaN di tepi/segmen pendek; tidak ada padding/imputasi. Calibration: pecah pada nilai G01 < -1000 dan setiap langkah waktu bukan 1 s. Fruit: pecah pada dt<=0 atau dt>3 median interval positif per rekaman; ini heuristik, bukan identifikasi sesi pasti. Smoothing Fruit hanya berdasarkan indeks lokal, tanpa cutoff atau delay dalam detik. Staircase menggunakan sumbu tegangan. Pork/NH3 tidak memiliki fs terverifikasi.

Roughness = std beda-sampel (ddof=0) pada interior yang sama; tidak melintasi batas segmen. Rasio = roughness hasil/raw; tidak didefinisikan jika denominator nol secara numerik atau beda-sampel kurang dari dua. RMS perubahan = sqrt(mean((filtered-raw)^2)). Delay kausal ekuivalen d=(M-1)/2; centered offline tidak memiliki shift relatif ke pusat, tetapi perlu d sampel masa depan. Delay detik hanya jika fs terverifikasi pada metadata. Tidak ada klaim SNR atau akurasi sensor.

## Output
- `output/recordings`: 1682 NPZ, raw, axis, filtered (MA/Gaussian/SG), segments [start,end), metadata JSON; NaN mask.
- `output/convolution_metrics.csv`: per rekaman x filter.
- `output/summary.csv`: agregasi median per kelompok.
- `output/ma_tradeoff.csv`: sweep M=5,11,21,51,101 pada Beef dan NH3/H2.
- `output/reference_tradeoff.csv`: rekaman yang sama dengan slide 81 dan 137.
- `output/examples`, `output/figures`: data grafik dan 11 grafik aktual.
- `run_log.txt`, `test_log.txt`: log eksekusi lingkungan asisten, bukan screenshot laptop mahasiswa.
- `convolution.rs`: inti Rust dan tests; belum dikompilasi (compiler tidak tersedia). Validasi lintas bahasa pada tahap 9.

Acuan: SPS 160 Slide Akademik, slide 45–82, 136–141, 150; Modul SPS Lanjut E-Nose Bab 2. Tahap 5 membatasi cakupan pada smoothing dan inti konvolusi; matched filter, turunan SG, dan kompensasi sensor dapat dipakai dalam analisis fitur lanjutan.
