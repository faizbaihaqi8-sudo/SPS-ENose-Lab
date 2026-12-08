> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_01`, path input adalah `..\Datasets.zip`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# SPS — Tahap 01: Audit dataset

## Cara reproduksi
1. Letakkan `Datasets.zip` asli di luar atau di dalam folder ini (tidak disalin ke paket agar ukuran kecil).
2. Buat environment Python 3.10+ dan jalankan `python -m pip install -r requirements.txt`.
3. Jalankan `python audit_datasets.py /path/to/Datasets.zip` (Windows: `python audit_datasets.py "C:\path\Datasets.zip"`).
4. Output akan ditulis ke `results/`.

## Isi
- `audit_datasets.py`: skrip audit yang telah dijalankan pada arsip asli.
- `results/archive_inventory.csv`: inventaris entri, termasuk direktori, metadata, dan dokumen. Kolom `primary_candidate` hanya menunjukkan berkas nonmetadata, bukan jaminan merupakan data primer.
- `results/recording_audit.csv`: dimensi, label bila tersedia, nilai nonfinite, catatan per rekaman. `notes` berupa JSON.
- `results/audit_summary.json`: ringkasan, hash SHA-256 dan versi library.
- `Laporan_Tahap_01.docx`: bagian laporan audit.

Tidak ada data mentah diubah, diimputasi, difilter atau distandardisasi. Nilai finite tidak otomatis valid secara fisik. Rekaman calibration dapat diparsing, bukan berarti semuanya memenuhi kriteria kelayakan. Tata letak kanal calibration dan staircase harus diverifikasi terhadap dokumentasi sebelum analisis. Label `level` mangga dibaca sebagai label kandidat; makna kelas perlu diverifikasi. File ini tidak mencakup loader final, model, atau GUI.
