> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_04`, path input adalah `..\SPS_Tahap_02\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# SPS Tahap 4 – Signal Combination

Input: folder output Tahap 2 (manifest.csv + recordings/). Data mentah tidak diubah. Di PowerShell, jika struktur ekstraksi sama seperti Tahap 2, buka folder SPS_Tahap_04 (di dalam SPS_Tahap_04_Kombinasi atau folder pembungkus setara) lalu jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe signal_combination.py ..\..\SPS_Tahap_02_Standardisasi\SPS_Tahap_02\output
.\.venv\Scripts\python.exe -m pytest -q
```

Sesuaikan path jika folder berbeda. Bisa menggunakan path absolut berpetik. Kode menulis ulang output/; jangan jadikan folder output Tahap 2 sebagai --out. Hasil referensi: 1682 rekaman tercatat, 1670 valid, 14 test Python lulus. Rust belum dieksekusi (compiler tidak tersedia). Jika sudah memiliki Rust, jalankan `rustc --test signal_combination.rs -o test_signal.exe` kemudian ` .\test_signal.exe`.

## Kebijakan
- Pasangan tetap untuk tiap dataset, dipilih untuk demonstrasi bukan optimasi atau seluruh kombinasi kanal. Beef MQ135/MQ136; Pork MQ2/MQ4; NH3/H2 feature 8/9; Mixed MOX1/MOX2; Polymer IDA1 S1/S2; Staircase MOS1/MOS2; Calibration G01/G02; Fruit NIR1/NIR2 atau pasangan sampel berurutan kanal gas tunggal.
- Semua operasi pada z-score sampel (ddof=1) berdasarkan pasangan valid dalam rekaman. Tidak digunakan sebagai normalisasi untuk prediksi. Rata-rata=(z1+z2)/2, selisih=z1-z2, produk=z1*z2. Penjumlahan langsung dapat diperoleh dari 2*average. Bukan konsentrasi, daya atau SNR.
- Calibration: pasangan dengan nilai < -1000 ditandai; tidak ada imputasi. Fruit gas: hanya pasangan berurutan dengan 0 < dt <= 3*median(dt positif), heuristik bukan identitas sesi terverifikasi. Tidak menggabungkan antar sensor gas/NIR. NIR menggunakan kanal pada baris yang sama. Tidak melakukan FFT terhadap data tak seragam. Pork dan NH3/H2 menggunakan indeks; staircase volt.
- Jika <3 pasangan atau kanal konstan, keluaran kombinasi NaN, status dicatat. Tidak ada rekaman yang hilang dari manifest output.
- output/recordings: NPZ per rekaman dengan axis, values (z1,z2,average,difference,product), columns dan metadata_json. output/combination_metrics.csv: metrik per rekaman; summary.csv: per dataset dan mode. output/examples: contoh CSV; figures: 9 grafik data + 1 grafik sintetis. synthetic_phase.csv dan synthetic_samples.csv: validasi teori. run_info.json: versi library, hash manifest, hasil numerik.
- Bukti: run_log.txt dan test_log.txt berasal dari eksekusi aktual di lingkungan asisten, bukan laptop mahasiswa. Screenshot Tahap 2 adalah dokumentasi asli mahasiswa dan tersimpan pada paket Tahap 3.

Acuan: SPS 160 Slide Akademik, slide 14–44 dan 149; Modul SPS Lanjut bab 1–2. Implementasi Rust masih parsial (fungsi pointwise + test), belum diuji lintas bahasa.
