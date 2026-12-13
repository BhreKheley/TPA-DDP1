# Cara berkontribusi ke MakSi

> **Sekilas:** buka issue, buat cabang, kerjakan, pastikan tes lolos, kirim pull request, tunggu review. Sembilan langkah di bawah menjelaskan masing-masing secara urut.

Panduan ini untuk siapa saja yang ingin memperbaiki atau menambah sesuatu di MakSi, baik anggota tim maupun orang luar. Ikuti langkahnya dari atas ke bawah.

```mermaid
flowchart LR
    A[Issue] --> B[Clone atau fork] --> C[Cabang baru] --> D[Kerjakan] --> E{Tes lolos?}
    E -- belum --> D
    E -- ya --> F[Commit] --> G[Pull request] --> H{Review}
    H -- minta ubah --> D
    H -- setuju --> I[Merge ke main]
```

**Isi:** [1. Siapkan repo](#1-siapkan-repo-di-laptopmu) · [2. Nama dan email](#2-atur-nama-dan-email-untuk-commit-sekali-saja) · [3. Jalankan](#3-jalankan-aplikasinya) · [4. Cabang](#4-buat-cabang-baru) · [5. Kerjakan](#5-kerjakan-perubahannya) · [6. Cek](#6-cek-sebelum-commit) · [7. Commit](#7-commit) · [8. Pull request](#8-kirim-pull-request) · [9. Review](#9-review-dan-penggabungan) · [Program relawan](#program-relawan) · [Keamanan](#melaporkan-celah-keamanan)

Sebelum mulai mengerjakan hal besar, buka issue dulu di [GitHub Issues](https://github.com/BhreKheley/TPA-DDP1/issues). Ceritakan apa yang mau diubah dan kenapa, supaya tidak ada dua orang yang mengerjakan hal yang sama. Perbaikan kecil seperti salah ketik boleh langsung dikirim sebagai pull request.

## 1. Siapkan repo di laptopmu

Kamu butuh Python 3.10 atau lebih baru dan Git.

**Anggota tim** langsung clone repo utama:

```bash
git clone https://github.com/BhreKheley/TPA-DDP1.git
cd TPA-DDP1
```

**Orang luar** tidak bisa push ke repo utama. Tekan **Fork** di GitHub dulu, lalu clone fork milikmu:

```bash
git clone https://github.com/<akun-github-kamu>/TPA-DDP1.git
cd TPA-DDP1
git remote add upstream https://github.com/BhreKheley/TPA-DDP1.git
```

Lalu pasang dependensinya:

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1      # Windows PowerShell
source .venv/bin/activate       # Linux / macOS
pip install -r requirements-dev.txt
```

## 2. Atur nama dan email untuk commit (sekali saja)

```bash
git config user.name "Nama Lengkapmu"
git config user.email "email-yang-terdaftar-di-akun-github-mu@example.com"
git config commit.template .gitmessage
```

GitHub hanya menghitung commit sebagai milikmu kalau `user.email` sama dengan salah satu email di akun GitHub-mu (Settings > Emails).

## 3. Jalankan aplikasinya

```bash
python run.py
```

Buka `http://127.0.0.1:5000`. Tanpa pengaturan tambahan, situs membaca data dari `data/merchants.json`.

Untuk mencoba dashboard admin di laptop, isi tiga variabel ini sebelum `python run.py`:

```bash
# PowerShell
$env:DATABASE_URL = "sqlite:///instance/maksi.db"
$env:SECRET_KEY = "isi-acak-apa-saja-untuk-laptop"
$env:ADMIN_USERS = '{"nama-kamu": "<hash password>"}'
```

Cara membuat hash password ada di [README.md](README.md#dashboard-admin-data-admin). Jangan pernah memakai password atau `DATABASE_URL` produksi di laptop, dan jangan menaruhnya di file yang ikut ter-commit.

## 4. Buat cabang baru

Ambil `main` yang terbaru dulu, lalu buat cabang dengan nama yang menjelaskan isinya:

```bash
git switch main
git pull                 # orang luar: git pull upstream main
git switch -c fix/harga-nol-ditolak
```

Awali nama cabang dengan `feat/` untuk fitur baru, `fix/` untuk perbaikan bug, atau `docs/` untuk dokumentasi.

## 5. Kerjakan perubahannya

- Satu cabang untuk satu perubahan. Jangan mencampur perbaikan bug dengan fitur baru.
- Kalau mengubah logika, tambahkan atau sesuaikan tes di `tests/`. Bug yang diperbaiki sebaiknya punya tes yang gagal sebelum diperbaiki.
- Teks yang dilihat pengguna ikuti [docs/BRAND.md](docs/BRAND.md): bahasa sehari-hari, tanpa tanda seru, tanpa istilah teknis, tanpa emoji. Ini juga berlaku untuk kalimat Pandu.
- Data kantin diubah lewat dashboard admin, bukan dengan mengedit database langsung. Kalau mengubah `data/merchants.json`, pastikan langkah 6 tetap lolos.
- Gambar Pandu tidak diedit dengan tangan. Ubah `scripts/build_pandu.py`, lalu jalankan `python scripts/build_pandu.py`.

## 6. Cek sebelum commit

```bash
pytest
flake8 . --select=E9,F63,F7,F82
python scripts/build_pandu.py --check
```

> [!IMPORTANT]
> Ketiganya harus lolos. CI di GitHub menjalankan pemeriksaan yang sama di Python 3.10, 3.11, dan 3.12. Pull request yang CI-nya merah tidak akan digabung.

## 7. Commit

Pesan commit ditulis dalam bahasa Inggris dengan format [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <ringkasan pendek, kata kerja perintah, tanpa titik>
```

Contoh: `fix(core): reject a zero price in the admin form`

| type | Untuk |
| --- | --- |
| `feat` | Fitur baru yang terlihat pengguna |
| `fix` | Perbaikan bug |
| `refactor` | Kode diubah tanpa mengubah perilaku |
| `test` | Hanya tes |
| `docs` | README dan folder `docs/` |
| `style` | CSS dan tampilan |
| `chore` / `ci` | Dependensi, konfigurasi, deploy, GitHub Actions |

Scope yang dipakai: `core`, `app`, `admin`, `ui`, `data`, `brand`, `deps`, `deploy`, `docs`.

Kalau menjalankan `git commit` tanpa `-m`, template di `.gitmessage` menampilkan formatnya. Buat commit kecil, satu langkah per commit.

## 8. Kirim pull request

```bash
git push -u origin fix/harga-nol-ditolak
```

Buka GitHub, lalu tekan **Compare & pull request** dengan tujuan `main` di `BhreKheley/TPA-DDP1`. Di deskripsinya tulis:

- Apa yang berubah dan kenapa
- Cara mengeceknya, misalnya halaman mana yang dibuka atau tes mana yang ditambah
- Tangkapan layar sebelum dan sesudah, kalau ada perubahan tampilan

Vercel otomatis membuat alamat pratinjau untuk setiap pull request. Pakai alamat itu untuk mencoba hasilnya.

## 9. Review dan penggabungan

- Setidaknya satu anggota tim lain mereview setiap pull request. Balas komentar dengan commit baru di cabang yang sama.
- Pull request digabung dengan **merge commit**, bukan squash, supaya commit setiap penulis tetap tercatat.
- Hanya anggota tim yang menggabungkan ke `main`. Setiap push ke `main` langsung memperbarui [maksi-tau.vercel.app](https://maksi-tau.vercel.app/).

## Program relawan

> **Sekilas:** mahasiswa UI dari fakultas mana pun bisa membantu melengkapi data kantin tanpa menyentuh kode. Daftar lewat formulir, terima akun kontributor, lalu kirim harga menu sebagai usulan. Usulan baru tampil di situs setelah diperiksa tim.

> [!NOTE]
> Pendaftaran belum dibuka. Tautan Google Form akan ditambahkan di bagian ini saat pendaftaran dimulai.

### Alurnya

```mermaid
flowchart LR
    A[Isi Google Form] --> B[Pemilik membuat akun kontributor]
    B --> C[Password sementara dikirim ke email UI]
    C --> D[Masuk dan ganti password]
    D --> E[Catat harga di kantin]
    E --> F[Kirim usulan di /admin]
    F --> G{Diperiksa pemilik atau editor}
    G -- disetujui --> H[Tampil di situs dan masuk papan relawan]
    G -- ditolak --> I[Alasan muncul di Usulanku]
```

1. **Daftar.** Isi Google Form dengan nama, NPM, fakultas, email UI, kantin yang paling sering kamu datangi, dan nama untuk papan relawan (opsional). Centang persetujuan aturan di bawah.
2. **Terima akun.** Pemilik membuat akun berperan **kontributor** dan mengirim nama akun serta password sementara ke email UI-mu.
3. **Ganti password.** Password sementara wajib diganti saat pertama masuk dan hangus 3 hari setelah dibuat. Kalau sudah hangus, minta pemilik membuatkan yang baru.
4. **Kirim usulan.** Buka halaman Kantin, Stan, atau Menu di `/admin`, ubah datanya, lalu simpan. Simpananmu tidak langsung mengubah situs, tetapi menjadi usulan.
5. **Pantau hasilnya** di menu **Usulanku**: menunggu, disetujui, atau ditolak beserta catatan peninjau.

### Yang bisa dan tidak bisa dilakukan akun kontributor

| Bisa | Tidak bisa |
| --- | --- |
| Mengusulkan kantin, stan, atau menu baru | Mengubah situs tanpa persetujuan |
| Mengusulkan perubahan harga, ketersediaan, dan deskripsi | Membuka Riwayat, Akun admin, atau unduhan data |
| Mengusulkan menonaktifkan atau menghapus data yang salah | Menyetujui usulan, termasuk usulan sendiri |
| Melihat status semua usulannya di Usulanku | Punya lebih dari 30 usulan yang menunggu sekaligus |

### Aturan data

Aturan ini ketat karena data MakSi dipakai teman-teman untuk mengatur uang makan. Usulan yang melanggar akan ditolak.

1. **Catat langsung di kantin.** Harga harus dari daftar menu atau kasir stan, dicatat paling lama 7 hari sebelum dikirim. Jangan menyalin dari aplikasi pesan-antar, karena harganya berbeda.
2. **Simpan buktinya.** Foto daftar menu atau struk untuk setiap usulan. Peninjau boleh memintanya sebelum menyetujui.
3. **Satu usulan, satu hal.** Satu menu, satu stan, atau satu kantin per simpanan. Usulan campuran lebih sulit diperiksa.
4. **Tulis apa adanya.** Nama menu ditulis seperti di daftar menu stan. Jangan menambah kata promosi, emoji, atau tanda seru.
5. **Jangan mengarang.** Kalau ragu soal harga atau porsi, jangan kirim. Lebih baik datanya kosong daripada salah.
6. **Akun untuk dirimu sendiri.** Jangan meminjamkan akun atau membagikan password.

### Sanksi

| Pelanggaran | Akibat |
| --- | --- |
| Data karangan, akun dipinjamkan, atau sengaja merusak data | Akun langsung dinonaktifkan dan nama dihapus dari papan relawan |
| Usulan asal-asalan berulang kali | Peringatan lewat email, lalu akun dinonaktifkan kalau berlanjut |
| Tidak aktif lebih dari 3 bulan | Akun dinonaktifkan; bisa diaktifkan lagi kalau kamu meminta |

### Papan relawan

Relawan yang mengisi nama untuk papan tampil di [maksi-tau.vercel.app/relawan](https://maksi-tau.vercel.app/relawan), diurutkan dari jumlah usulan yang disetujui. Tanpa nama itu, akunmu tetap bisa mengirim usulan tetapi tidak tampil di papan. Rencananya, tiga relawan teratas akan mendapat hadiah. Detailnya diumumkan kemudian.

### Data pribadimu

NPM, email, dan jawaban formulir hanya dipakai pemilik untuk membuat akun dan menghubungimu. Semua itu tidak pernah tampil di situs. Yang tampil hanya nama yang kamu pilih untuk papan relawan.

## Melaporkan celah keamanan

Jangan menulisnya di issue publik. Hubungi Bhre lewat [GitHub](https://github.com/BhreKheley) dan ceritakan cara mengulanginya.
