> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_03`, path input adalah `..\SPS_Tahap_02\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# SPS Tahap 03 – Exploratory Data Analysis

Input: folder `output` dari Tahap 2, berisi manifest.csv dan recordings/*.npz. Tahap 3 tidak menulis ke input. Tidak ada filtering, interpolasi, normalisasi amplitudo, penghapusan rekaman atau klasifikasi.

## Reproduksi di Windows (PowerShell / VS Code)
Ekstrak ZIP Tahap 3 di folder SPS-ENose-Lab. Buka `eda.py`, klik kanan folder **SPS_Tahap_03** yang langsung berisi eda.py, lalu Open in Integrated Terminal.

Untuk struktur pengguna yang telah terlihat di screenshot Tahap 2, cari folder output Tahap 2 secara otomatis dari akar proyek (maksimal 2 tingkat parent, mengikuti folder ekstraksi). Jalankan perintah berikut, satu per satu:

```powershell
$root = (Get-Item .).Parent.FullName
if ((Split-Path $root -Leaf) -ne 'SPS-ENose-Lab') { $root = (Get-Item $root).Parent.FullName }
$input2 = Join-Path $root 'SPS_Tahap_02_Standardisasi\SPS_Tahap_02\output'
Test-Path (Join-Path $input2 'manifest.csv')
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe eda.py "$input2"
.\.venv\Scripts\python.exe -m pytest -q
```
Jika Test-Path False, cari `output/manifest.csv` Tahap 2 di Explorer dan set `$input2` ke path absolut folder output. Jangan jalankan EDA sebelum Test-Path True. Alternatif: `python eda.py "D:\path\to\SPS_Tahap_02\output"`.

Target: `PASS: 8 datasets; EDA outputs verified`, lalu `8 passed`. Durasi berbeda antar mesin. Dependencies minimum pada requirements.txt; runtime referensi tercatat pada output/run_info.json. Hanya Python pada tahap ini.

## Output
- `channel_statistics.csv`: satu baris per kanal per rekaman (30.543). Mean, SD sampel, RMS, kuartil, IQR, min/max pada tampilan analisis; raw min/max/mean dan jumlah flag juga dipertahankan. Kandidat lonjakan = |delta - median(delta)| > 6 × 1,4826 MAD(delta); jika MAD nol/undefined, nilai indikator kosong. Ini bukan bukti noise; pasangan yang memuat flag tidak dijembatani.
- `recording_quality.csv`: audit sumbu, delta positif min/median/max, langkah nonpositif, flag gas dan label kosong per rekaman. `positive_steps_not_median` memakai toleransi numerik `np.isclose`.
- `label_distribution.csv`: hitungan per rekaman untuk label global; per baris untuk beef/fruit. NH3/H2 label kondisi, bukan kelas prediksi independen. Polymer belum punya label siklus. Fruit mempertahankan ejaan label sumber, termasuk kapitalisasi yang berbeda.
- `correlation_*.csv` dan `correlation_support_*.csv`: Pearson pairwise complete, minimal 3 pasangan valid, dihitung per rekaman dan dirata-rata secara aritmetis dengan bobot sama hanya untuk koefisien terdefinisi. Support = jumlah rekaman, bukan jumlah sampel. Fruit dikelompokkan menurut sensor; tidak ada korelasi gas-NIR tanpa alignment. Korelasi deskriptif bukan ukuran selektivitas, akurasi atau korelasi noise.
- `figures/`: 26 PNG; raw = contoh deterministik rekaman pertama per dataset (kanal terpilih); statistik menghitung semua kanal. Fruit ditampilkan titik-titik agar jeda tidak seolah-olah terukur. Sumbu NH3/H2 dan pork indeks, staircase volt. Semua raw plot tanpa masker nilai sentinel. Grafik anomaly_calibration memilih rekaman dengan jumlah flag terbanyak; bukan representasi semua rekaman.
- `summary.csv`, `run_info.json`, `run_log.txt`, `test_log.txt`: ringkasan, hash input manifest, versi paket dan pemeriksaan hasil.

## Kebijakan data
Calibration: hanya kanal gas dengan nilai < -1000 ditandai untuk statistik/korelasi; ENV tidak ikut dimask. Nilai mentah dipertahankan; threshold adalah kandidat nilai tidak valid, bukan klasifikasi dropout/saturasi. NaN/Inf dimask di tampilan analisis. Tidak ada imputasi. Fruit: label kosong tetap kosong; tidak ada penyeragaman kapitalisasi. Semua rekaman dipertahankan. Sampling rate pork/NH3H2 tidak diasumsikan; calibration timestamp asli; polymer 1 rekaman, siklus belum disegmentasi. Data mixed explosives augmented belum diketahui asal kelompoknya.

## Dokumentasi screenshot asli
T03_01_Code.png: VS Code Explorer + eda.py terbuka.
T03_02_Run.png: terminal setelah PASS (ringkasan 8 dataset).
T03_03_Test.png: terminal 8 passed.
T03_04_Figure.png: buka output/figures/raw_beef.png atau anomaly_calibration.png di VS Code; terlihat Explorer dan grafik. Screenshot membuktikan reproduksi lokal, bukan klaim bahwa kode ditulis sendiri.

Folder `evidence_stage2` berisi salinan screenshot lokal yang telah dikirim pengguna pada tahap sebelumnya; dipertahankan dalam format asli untuk laporan akhir.

Referensi metodologis: Ahmad Radhy, SPS 160 Slide Akademik (2026), slide 12–14, 23–34, 149–154; Modul SPS Lanjut Pengolahan Sinyal Electronic Nose (November 2026), Bab 1 §1.2–1.5 dan Bab 7 §7.2–7.3. Data berasal dari Datasets.zip melalui hasil Tahap 2.
