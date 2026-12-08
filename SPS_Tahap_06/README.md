> Panduan root GitHub: [README utama](../README.md). Data, grafik dan log per rekaman harus diregenerasi lokal; referensi file/path pada catatan historis berikut tidak berarti file tersebut ikut di repository. Status verifikasi terbaru ada di [VALIDATION.md](../VALIDATION.md).

> **Paket gabungan Tahap 01–09:** buka folder `SPS-ENose-Lab` sebagai root. Jika terminal berada di `SPS_Tahap_06`, path input adalah `..\SPS_Tahap_05\output`. Contoh path bertingkat dalam panduan asli di bawah berlaku untuk ZIP terpisah, bukan paket ini. Lihat `../README.md` untuk perintah yang sudah disesuaikan.

# Tahap 06 — DFT & FFT
Input: folder output Tahap 5 (`recordings/`, `convolution_metrics.csv`). Jalankan dari folder Tahap 06:

```powershell
python -m pip install -r requirements.txt
python spectral.py "PATH_KE_OUTPUT_TAHAP_05"
python -m pytest -q
```

Ganti PATH dengan lokasi nyata pada laptop. Opsi `--out` mengubah folder keluaran. Jangan menggabungkan rekaman. Program memilih segmen pasangan raw/MA terpanjang yang finite dari segmen Tahap 5; minimal 8 sampel, satu kanal representatif. Segmentasi tidak mengubah data asli. Fruit memakai indeks lokal saja, bukan Hz. Calibration memakai Hz hanya pada segmen tepat 1 s. Pork dan NH3/H2 memakai cycles/sample. Staircase memakai cycles/V. Spektrum native length (NumPy rFFT, periodic Hann, mean removed, coherent gain); FFT radix-2 buatan sendiri divalidasi terhadap NumPy pada padding pangkat dua. Welch memakai segmen maksimal 128 dan overlap 50%, detrend konstan. Rasio daya pita atas adalah jumlah PSD MA/raw pada bin >= rate/4, bukan SNR. STFT khusus polymer, Hann 128 overlap 87.5%. Grafik synthetic_windows adalah data sintetis, yang lain bersumber dari Tahap 5.

Output: `spectral_metrics.csv` (1682 baris, termasuk skip), `summary.csv`, `spectra/` (NPZ per rekaman eligible), `figures/`, `examples/`, `polymer_stft.npz`, `run_info.json`. `run_log.txt` dan `test_log.txt` berasal dari eksekusi aktual lingkungan asisten, bukan laptop mahasiswa. Kode Rust hanya inti DFT/FFT/IFFT, belum dikompilasi; jika tersedia rustc, jalankan `rustc --test spectral.rs -o spectral_test` dan `./spectral_test` (Windows: `./spectral_test.exe`). Kesetaraan lintas bahasa belum dibuktikan.

Tidak semua rekaman Fruit memiliki minimal 8 sampel berurutan setelah trimming MA. Rekaman pendek dilaporkan tanpa spektrum. Batas 8 merupakan keputusan demonstratif, bukan jaminan resolusi atau reliabilitas spektrum. Spektrum indeks tidak mewakili frekuensi fisik. Pemilihan segmen terpanjang membatasi representativitas. Tidak ada inferensi kelas atau klaim akurasi sensor pada tahap ini.
