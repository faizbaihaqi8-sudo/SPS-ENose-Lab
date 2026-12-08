# E-Nose Signal Processing Lab

Proyek mata kuliah Sistem Pengolahan Sinyal (SPS), Teknik Instrumentasi ITS — pengolahan delapan kelompok dataset e-nose, dari audit hingga GUI. Implementasi dan laporan disusun dengan bantuan AI; verifikasi Python, browser, dan Qt dilakukan juga di Windows oleh pengguna. Bukan penyelesaian penuh seluruh target P1–P8 modul.

## Status

| Tahap | Implementasi |
|---|---|
| 01–02 | Audit, loader, standardisasi 1.682 rekaman |
| 03–04 | EDA, kombinasi sinyal, normalisasi |
| 05–07 | Konvolusi, FFT/DFT, filter digital |
| 08 | Ekstraksi fitur dan validasi eksploratif 7 kelompok; Polymer deskriptif |
| 09 | Python browser GUI dan desktop Qt/QML terverifikasi di laptop Windows; Rust tertunda karena MSVC linker |
| 10 | LaTeX: versi repository direduksi untuk privasi; laporan pengumpulan terpisah |

Ringkasan hasil historis ada di `results/`, dan metrik arsip untuk GUI di `SPS_Tahap_09/results/`. Bukan data mentah atau prediksi real-time. Lihat [VALIDATION.md](VALIDATION.md) dan README tiap tahap untuk batas inferensi.

## Instalasi (Windows PowerShell, dari root repository)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Python 3.11+; versi paket referensi lihat `requirements-reference.txt` (hasil lingkungan Python 3.13.5; tidak menjamin tersedia di semua versi Python). Data **tidak** di-host dalam Git. Salin `Datasets.zip` yang sudah diizinkan dosen ke root. Jangan commit file itu. Jika sudah memiliki `SPS_Tahap_02/output` dari paket lokal sebelumnya, salin folder output tersebut ke `SPS_Tahap_02/` di sini; tidak perlu regenerasi hanya untuk GUI. Pastikan di dalamnya ada `manifest.csv` dan `recordings/`.

## Reproduksi penuh

```powershell
.\.venv\Scripts\python.exe scripts/run_pipeline.py
.\.venv\Scripts\python.exe scripts/run_tests.py --full
```

Untuk mengulang tahap tertentu: `scripts/run_pipeline.py --from-stage 5 --to-stage 6`. Tahap 6 memakai output 5; tahap 3–5 dan 7–9 memakai output 2. Tahap 8 memperbarui metrik GUI. Output lokal dapat tertimpa; buat cadangan. `--archive PATH` dapat menunjuk arsip lain yang berwenang, tetapi tes penuh default membutuhkan `Datasets.zip` di root. Perhitungan historis menggunakan konfigurasi tetap; perbedaan versi pustaka dapat memengaruhi detail numerik. Pengujian tanpa dataset:

```powershell
.\.venv\Scripts\python.exe scripts/run_tests.py
```

Mode ini hanya mencakup tes yang tidak membutuhkan data. Tidak menjalankan pengujian corpus, Qt, atau semua integrasi. Pada Linux/macOS gunakan `.venv/bin/python`.

## GUI

Setelah data standar tersedia, klik `START_GUI.bat` atau jalankan:

```powershell
.\.venv\Scripts\python.exe launch_gui.py
```

Buka http://127.0.0.1:8765 (loopback lokal, bukan deployment internet). Pilih Beef / 1.Inside-Outside / MQ135 / Python / Moving average / window 21 / baseline None / Hann. Referensi: 2.200 sampel valid, roughness 0,092116, RMS perubahan 0,22993. Untuk Qt:

```powershell
.\.venv\Scripts\python.exe -m pip install -r SPS_Tahap_09/requirements-qt.txt
.\.venv\Scripts\python.exe SPS_Tahap_09/qt_app.py SPS_Tahap_02/output
```

Rust CLI bridge (opsional): instal Rust stable dan MSVC Build Tools + Windows SDK terlebih dahulu, lalu:

```powershell
cargo test --manifest-path SPS_Tahap_09/rust/Cargo.toml
cargo build --release --manifest-path SPS_Tahap_09/rust/Cargo.toml
.\.venv\Scripts\python.exe scripts/run_tests.py --full
```

Rust sebelumnya gagal `link.exe not found`; jangan menyebut implementasinya tervalidasi sampai kompilasi dan tes aktual berhasil. Engine Rust hanya mendukung subset operasi, kernel dirancang di Python. GUI menampilkan metrik model arsip, bukan prediksi live.

## Laporan

`docs/report/main.tex` adalah **versi repository** dengan gambar sensitif/per rekaman diganti placeholder dan identitas disembunyikan; kompilasi pdfLaTeX dari folder tersebut. Untuk pengumpulan dosen gunakan ZIP LaTeX Tahap 10 lengkap yang sudah disediakan secara terpisah. Jangan unggah screenshot atau NRP ke repo publik.

## Data, atribusi, dan akses

Referensi: Ahmad Radhy, *Sistem Pengolahan Sinyal* dan *Modul SPS Lanjut Pengolahan Sinyal E-Nose*, 2026. Materi asli tidak didistribusikan. Delapan dataset berasal dari arsip kuliah yang diberikan pengajar; lisensi redistribusi belum dikonfirmasi. Repository harus **Private** sampai izin dan hak distribusi kode, ringkasan, serta data diperiksa. Tidak ada lisensi open-source yang dipilih tanpa persetujuan pemegang hak. Jangan anggap Private menggantikan izin berbagi.

Lihat [UPLOAD_GITHUB.md](UPLOAD_GITHUB.md) untuk publikasi. Simpan data dan laporan lengkap lokal atau kirim ke dosen melalui saluran pengumpulan yang diizinkan.

## Utilitas tambahan (opsional)

`SPS_Tahap_08/make_report.py` adalah generator Word historis: membutuhkan `python-docx` dan output Tahap 08. `SPS_Tahap_09/browser_check.py` adalah harness pengujian browser opsional: membutuhkan `playwright` dan Chromium (`python -m playwright install chromium`). Tidak diperlukan untuk GUI normal. Dokumentasi hasil pengujian terbaru ada di `verification/`.
