# Upload GitHub (Windows)

1. Ekstrak ZIP; buka folder yang berisi README.md di VS Code. Gunakan folder repo baru ini, bukan folder gabungan besar lama.
2. Buka https://github.com/new, isi nama `SPS-ENose-Lab`, pilih **Private**, jangan centang README, .gitignore, atau license (repository kosong), lalu Create repository.
3. Buka terminal PowerShell di root. Pastikan Git terinstal (`git --version`). Jalankan `git init -b main`, `git add .`, `git status --short` dan `git diff --cached --stat`. Periksa tidak ada data, kredensial, screenshot, atau file privat. `git ls-files` menampilkan file yang akan dilacak.
4. Jalankan `git commit -m "Initial SPS E-Nose Lab project"`. Jika Git meminta identitas, atur nama/email milik akun sendiri dengan `git config user.name "NAMA_AKUN"` dan `git config user.email "EMAIL_AKUN"` (email noreply GitHub opsional).
5. Salin URL HTTPS repository dari GitHub. Jalankan `git remote add origin URL_REPOSITORY` (ganti placeholder dengan URL yang disalin), `git remote -v`, dan `git push -u origin main`. Ikuti autentikasi Git Credential Manager/browser jika diminta. Jangan membagikan token atau password.
6. Refresh halaman repository, pastikan README dan folder Tahap 01–09 tampil. Undang dosen sebagai collaborator jika diizinkan dan dibutuhkan. Jangan mengubah visibilitas menjadi Public sebelum review lisensi dan privasi.

Dokumentasi resmi: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github
