> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_09`, path input adalah `..\SPS_Tahap_02\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# E-Nose Signal Processing Lab | Stage 09

Integrates the standardized Stage 2 NPZ catalog (1,682 recordings, eight datasets), convolution/filter/spectral algorithms from Stages 5–7, and archived Stage 8 evaluation metrics. No new trained model or live classifier is included. Dataset files are deliberately external to avoid duplication and redistribution before license review.

## Windows quick start (browser GUI)

Extract this archive inside the project directory. In VS Code open `SPS_Tahap_09` (the folder containing `server.py`) in the integrated terminal. Use Python 3.11 or later:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set the absolute path to **the Stage 2 output folder containing manifest.csv and recordings/**. For the nested directory layout discussed earlier, from the inner Stage 9 folder, this may be `..\..\SPS_Tahap_02_Standardisasi\SPS_Tahap_02\output`. Use `Test-Path` and adjust if necessary. Example:

```powershell
$data = (Resolve-Path '..\..\SPS_Tahap_02_Standardisasi\SPS_Tahap_02\output').Path
Test-Path "$data\manifest.csv"
.\.venv\Scripts\python.exe server.py "$data"
```

Open `http://127.0.0.1:8765` in Edge or Chrome. Choose dataset, recording, channel, filter and parameters, then **Process signal**. Stop the server with Ctrl+C. Use loopback only; do not deploy this development server publicly. Alternative: set `$data` to your exact absolute path, regardless of extraction structure.

## Native Qt Quick frontend (optional, not runtime tested here)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-qt.txt
.\.venv\Scripts\python.exe qt_app.py "$data"
```

Qt uses a QObject context property and `qml/Main.qml` on the same Python pipeline. This is not the module's independent cxx-qt backend. PySide6 was unavailable in the test environment; the Python syntax was checked, QML runtime remains unverified.

## Rust CLI bridge (optional, not compiled here)

Install Rust/Cargo separately and ensure `cargo --version` works. Then:

```powershell
cargo test --manifest-path rust/Cargo.toml
cargo build --release --manifest-path rust/Cargo.toml
$env:ENOSE_DATA = $data
.\.venv\Scripts\python.exe -m pytest -q
```

Restart the GUI and select Rust. The CLI bridge exchanges float64 text via stdin/stdout; Rust computes valid convolution and radix-2 FFT magnitudes for Raw, MA, Gaussian, SG, and FIR. Kernel design, segmentation, plotting and feature metrics are Python; IIR and non-linear modes explicitly require Python. This is a reduced alternative to PyO3, not a complete Rust port. The executable is not bundled; if it is absent, the UI disables Rust. Tests for the bridge are skipped until a binary exists. No performance or equivalence claim is made before local tests pass.

## Reproduce audit / tests

```powershell
$env:ENOSE_DATA = $data
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe audit_integration.py "$data"
```

Reference: 24 passed, 1 skipped (Rust), 8/8 browser selections, 1,682 catalog records, 1,670 with MA5 output, 1,500 with paired spectrum, using first channel. Browser screenshots in `evidence/` were produced in a headless Chromium test harness rendering actual HTML and relaying requests to the actual loopback server because direct Chromium localhost navigation was blocked by environment policy. They are not screenshots from the student's laptop. To reproduce the optional harness: install playwright and browser, then `python browser_check.py "$data"`; direct manual browser testing is preferred on Windows. Initial unsuccessful harness and navigation logs are retained.

## Scientific conventions

- No interpolation or invented fs; centered filter windows do not cross invalid or broken runs. Calibration sentinel rule applies to gas channels beginning with G. Fruit uses stored index spectra, not global temporal FFT.
- Raw plot shows valid samples (and optional initial mean subtraction); original NPZ values are untouched. Baseline is not verified clean air.
- Paired spectra use longest common valid segment of at least 8 samples, mean removed, selectable periodic spectral window and coherent gain amplitude normalization. Padding to power of two increases grid density only.
- Filter response normalized in cycles/sample; non-linear filters have no LTI response. Causal IIR initialization assumes constant initial input. Zero-phase high/low-pass uses forward-backward filtering; response magnitude squared. No real-time claim.
- Archived model metrics are read from `results/model_metrics.csv`; they are not retrained from the selected filter settings. See validation scope (augmented samples, unknown groups and batch shift).
- Window, cutoff, order and sigma are user-controlled experimental settings. Not optimized. Filter and spectral routines reuse previous source modules; GUI supports single-channel processing, not every historical experiment or operation.

## Documentation

Take one authentic screenshot after launching the GUI on Windows (dataset Beef, record 1.Inside-Outside, MQ135, MA21, Hann). If Rust builds successfully, capture cargo test and pytest output separately. Do not label generated environment screenshots as student execution. Keep the project private until licensing is checked.
