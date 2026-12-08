> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_02`, path input adalah `..\Datasets.zip`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# SPS – Tahap 02: Dataset Loader & Standardization

Python 3.11+ (tested 3.13.5). Extract this package next to the original `Datasets.zip` (not inside it). The eight groups are not split for training yet. The original archive is never edited. `output/recordings` contains all 1,682 standardized NPZ records. `output/examples` contains one actual CSV export per group. `manifest.csv` maps each NPZ to its source. The format stores x (N×C float64), axis (float64), metadata_json (including channel names, label, unit, fs in Hz or null), and per-sample target_* arrays. `loaders.load(path)` returns a dict; `loaders.export_csv(record, path)` exports any record. NPZ avoids precision loss in CSV; it is not a filtering/normalization step.

## Reproduce on Windows PowerShell (VS Code terminal)

From the extracted `SPS_Tahap_02` directory, with the original archive one directory above:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe loaders.py ..\Datasets.zip
.\.venv\Scripts\python.exe -m pytest -q
```

If the archive is elsewhere, pass its full path to loaders.py and set `$env:SPS_ARCHIVE = 'C:\path\Datasets.zip'` before pytest. Use a fresh output folder for changed archives; default output is used by tests. The original archive hash is in `output/run_info.json` and matches Stage 1.

## Documentation screenshots (actual local execution)
1. `T02_01_Folder.png`: VS Code Explorer with loaders.py, test_loaders.py, output/recordings (expand folders) and output/summary.csv.
2. `T02_02_Loader.png`: terminal after loader finishes; eight dataset rows and PASS: 1682 recordings. Capture the command and actual output; do not use the included reference logs as local execution evidence.
3. `T02_03_Test.png`: terminal showing pytest command and 12 passed (runtime may differ).
4. Optional `T02_04_Record.png`: open output/examples/staircase.csv or beef.csv; show axis and column headings.

Suggested captions: (1) Struktur proyek dan rekaman standar. (2) Eksekusi ulang loader delapan dataset pada komputer mahasiswa. (3) Hasil uji ulang terhadap data sumber dan kontrak format. (4) Contoh hasil ekspor rekaman standar. Keep genuine screenshots for final report; disclose AI assistance according to course rules.

## Limitations
Pork and NH3/H2 use sample indices; pork 60-row nominal 0.5 Hz from module only as metadata, conflicting duration source and 120-row files. Fruit timestamps remain irregular; 620 blank quality labels preserved. Calibration: 419 parsed files (module 418), 118 exactly 1-s sequences, 301 nonuniform; 335 nonpositive steps and 107418 gas entries below -1000 kept, not asserted valid. Filename chemical/concentration codes are unverified labels, one unmatched filename. Polymer cycle labels not assigned. Explosives augmentation grouping unknown. No interpolation, filter, imputation, normalization, segmentation, model training or Rust/GUI implementation yet. Round-trip validates serialization, not physical calibration; 12 tests include eight source spot checks.
