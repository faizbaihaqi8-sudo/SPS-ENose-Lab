# Status verifikasi

Pengujian ulang pada paket repository (Python 3.13.5, lingkungan komputasi asisten):

| Suite | Passed | Skipped | Deselected |
|---|---:|---:|---:|
| Tanpa dataset, Tahap 03–09 | 116 | 1 | 16 |
| Dengan dataset lokal dan output Tahap 02/08, Tahap 02–09 | 144 | 1 | 0 |

Log aktual: [synthetic](verification/python_synthetic.txt), [full](verification/python_full.txt). Tes penuh memakai berkas yang ada pada paket lokal terdahulu, tidak meregenerasi seluruh pipeline. Tes Rust bridge dilewati karena executable tidak tersedia. Rust di Windows sebelumnya gagal karena linker MSVC `link.exe` tidak ditemukan. Rust, browser harness opsional dan Qt tidak dijalankan ulang dalam pemeriksaan repository ini. Browser Python dan Qt/QML sebelumnya telah berhasil dijalankan pengguna di Windows pada contoh Beef MQ135 MA21; bukti tangkapan layar asli disimpan di laporan privat. LaTeX versi repository berhasil dikompilasi dua kali dengan pdfLaTeX (14 halaman); gambar yang tidak disertakan tampil sebagai placeholder.

## Batas analisis

- Dataset Polymer hanya dianalisis secara deskriptif (label siklus belum terverifikasi).
- Mixed augmented: grup asal tidak tersedia; akurasi hanya eksploratif, bukan bukti generalisasi independen.
- Calibration: evaluasi lintas-batch ada, kompensasi drift berbasis gas acuan belum selesai.
- Beef: klasifikasi kualitas ada, deteksi waktu transisi dan regresi TVC belum selesai.
- NH3/H2: regresi 35 kondisi, satuan target belum terdokumentasi, uji ketahanan noise belum selesai.
- Tidak ada klaim peningkatan SNR, akurasi sensor, operasi real-time, atau kesetaraan Rust tanpa bukti tambahan.
- Model GUI adalah metrik arsip, bukan prediksi live.

## Pemeriksaan distribusi

Data asli dan turunan per rekaman, modul dosen, screenshot pribadi, laporan pengumpulan beridentitas, dan file build tidak disertakan. Ringkasan agregat serta grafik sintetis/teoretis dan agregat tetap ada. Hak redistribusi belum dikonfirmasi; tinjau sebelum berbagi, bahkan pada repo private. Tidak ada lisensi open-source yang ditetapkan. Kode dan laporan dibantu AI, dokumentasi Windows berasal dari eksekusi pengguna.
