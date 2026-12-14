<p><img src="app/static/brand/png/maksi-logo-horizontal-light.png" alt="MakSi" width="240"></p>

# MakSi: makan siang sesuai uang saku

[![CI](https://github.com/BhreKheley/TPA-DDP1/actions/workflows/ci.yml/badge.svg)](https://github.com/BhreKheley/TPA-DDP1/actions/workflows/ci.yml)
[![Situs](https://img.shields.io/badge/situs-maksi--tau.vercel.app-F5C400)](https://maksi-tau.vercel.app/)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-141414)

> **Sekilas:** ketik uang makanmu, MakSi carikan paket makan di kantin UI Depok yang cukup, lengkap dengan sisa uangnya. Tanpa akun, tanpa izin lokasi.

Tugas Pemrograman Akhir (TPA) Dasar-Dasar Pemrograman 1 (DDP1), Gasal 2026/2027
Tim Seribu Perak (Kelompok 5), Fakultas Ilmu Komputer, Universitas Indonesia

| Mau apa? | Buka |
|---|---|
| Coba aplikasinya | [maksi-tau.vercel.app](https://maksi-tau.vercel.app/) |
| Tonton demonya | [Video presentasi](#video-presentasi) |
| Jalankan di laptop | [Menjalankan di laptop](#menjalankan-di-laptop) |
| Ikut memperbaiki kode | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Jadi relawan pengumpul data kantin | [Program relawan](CONTRIBUTING.md#program-relawan) dan [papan relawan](https://maksi-tau.vercel.app/relawan) |
| Pahami cara kerjanya | [Cara kerjanya](#cara-kerjanya) dan [docs/ARCHITECTURE_AND_WORKFLOW.md](docs/ARCHITECTURE_AND_WORKFLOW.md) |

## Apa itu MakSi

MakSi (dari *makan siang*, dulu bernama Smart Meal Finder) menjawab satu pertanyaan mahasiswa UI Depok: dengan uang segini, aku bisa makan apa di kantin, dan sisanya berapa.

Pengguna mengetik uang makannya, memilih kantin dan pantangan makanan kalau perlu, lalu MakSi menampilkan paket terbaik dalam bentuk nota: daftar menu, total, dan sisa uang. Kalau uangnya kurang, MakSi menyebut kurangnya berapa dan menawarkan menu yang masih terbeli. Pandu, maskot panda MakSi, ikut berubah ekspresi sesuai hasilnya.

Ada tiga cara makan:

| Mode | Isi paket |
|---|---|
| Makan dan minum | 1 makanan + 1 minuman, boleh ditambah 1 camilan |
| Bawa tumbler | Makanan saja, karena minumnya bawa sendiri |
| Jajan bebas | Gabungan camilan dan minuman yang paling mengenyangkan |

## Tim

| Anggota | NPM | GitHub | Bagian |
|---|---|---|---|
| Bhre Nabil Faeyza (ketua) | 2606887563 | [@BhreKheley](https://github.com/BhreKheley) | Logika hitung (`core/budget.py`), pengujian, dashboard admin |
| Naisya Alikha Putri | 2606888276 | [@naisyaalika](https://github.com/naisyaalika) | Data kantin (`data/merchants.json`, `core/loader.py`), teks, desain di Figma |
| Johannes Praba Aji | 2606748465 | [@Ojokz](https://github.com/Ojokz) | Aplikasi web (`app/`), tampilan HP dan desktop, CI, tes ujung ke ujung |

Catatan review pull request awal ada di [docs/PR_REVIEWS.md](docs/PR_REVIEWS.md).

## Dokumen lain

- [docs/ARCHITECTURE_AND_WORKFLOW.md](docs/ARCHITECTURE_AND_WORKFLOW.md): alur pengguna, peta layar, dan diagram arsitektur
- [docs/BRAND.md](docs/BRAND.md): logo, warna, huruf, ikon, nota, Pandu, dan gaya bahasa
- [Prototipe Figma](https://www.figma.com/design/a3I0azJfnOlE04Z8s3TvHB)

## Cara kerjanya

Kode dibagi tiga lapis. Setiap lapis hanya memakai lapis di bawahnya.

1. **Data (`core/loader.py`, `core/db.py`, `core/store.py`)**
   - Data kantin dibaca dari Postgres kalau `DATABASE_URL` diisi. Kalau tidak, dibaca dari `data/merchants.json`.
   - Data diperiksa sebelum dipakai: harga harus bilangan bulat, kategori hanya `food`, `beverage`, atau `snack`, rating 0 sampai 5, dan ID tidak boleh dobel. Data yang rusak menimbulkan galat yang jelas, tidak diam-diam diabaikan.
   - `MenuItem` tidak bisa diubah setelah dibuat (`@dataclass(frozen=True)`), jadi perhitungan tidak bisa mengubah data asli.
2. **Hitungan (`core/budget.py`)**, hanya memakai pustaka standar Python
   - Paket makan dan minum dicari dengan mencoba semua pasangan menu di setiap kantin, karena satu paket harus dari satu kantin.
   - Mode jajan memakai knapsack 0/1 dengan pemrograman dinamis (`knapsack_01_dp`), untuk memilih gabungan camilan dan minuman dengan skor kepuasan tertinggi yang muat di uangnya. Harga dibagi FPB-nya dulu supaya tabelnya kecil: harga kelipatan Rp 500 membuat tabel 500 kali lebih kecil.
   - Paket diurutkan dari skor kepuasan tertinggi, lalu dari sisa uang terbanyak. Kalau uang kurang dari paket termurah, hasilnya memuat kekurangannya.
3. **Web (`app/`)**, Flask dengan `create_app`
   - Halaman: `/` (beranda), `/recommend` (hasil), `/merchants` (daftar stan dan peta kantin), `/about` (tentang proyek dan tim).
   - API JSON: `/api/recommend?budget=15000` dan `/api/merchants`. Keduanya menerima `canteen`, yang dicocokkan sama seperti di halaman Stan: ID kantin, nama lama, nama, atau fakultas.
   - `/admin`: dashboard untuk tim, dijelaskan di bawah.

## Data kantin

Data awal di `data/merchants.json` berisi 7 kantin, 12 stan, dan 54 menu seharga Rp 2.000 sampai Rp 25.000. Tim mengumpulkan harganya langsung di kantin. Setelah database tersambung, data diubah dari dashboard admin.

1. Dallas (Di Bawah Lindungan Allah SWT), FMIPA, di bawah musala FMIPA
2. Takor (Taman Korea), FISIP, dulu dikenal sebagai Balsem (Balik Semak)
3. Kansas (Kantin Sastra), FIB, bangunan beratap kerucut
4. Kantek (Kantin Teknik), FT, dekat Jembatan Teksas
5. Kancil (Kantin Pacil), Fasilkom. Tautan lama yang memakai nama `balgebun` tetap terbuka
6. Kancil (Kantin Fasilkom Baru), Fasilkom
7. Pusgiwa (Pusat Kegiatan Mahasiswa)

## Isi repo

```text
app/
  __init__.py          create_app, filter Jinja (rupiah, tanggal, waktu WIB), cache data
  routes.py            halaman publik dan API JSON
  admin.py             login, akun, ringkasan, riwayat, unduhan
  admin_data.py        halaman kantin, stan, dan menu di admin
  pandu.py             daftar suasana hati Pandu dan pilihan kalimatnya
  templates/           halaman publik, admin/, dan macros/ (ikon, Pandu)
  static/              css/, js/, brand/ (logo, ikon, gambar Pandu)
core/
  loader.py            membaca dan memeriksa data kantin
  budget.py            knapsack 0/1 dan pemilihan paket
  db.py                tabel database, cek versi, riwayat, batas login
  store.py             pembaca file JSON kalau tidak ada database
data/merchants.json    data kantin awal
scripts/build_pandu.py pembuat gambar Pandu (SVG)
tests/                 tes unit, rute web, admin, dan e2e/
docs/                  arsitektur, brand, catatan review
index.py, vercel.json  titik masuk dan pengaturan Vercel
run.py, start.bat      menjalankan server di laptop
```

## Menjalankan di laptop

Butuh Python 3.10 atau lebih baru dan Git.

```bash
git clone https://github.com/BhreKheley/TPA-DDP1.git
cd TPA-DDP1
python -m venv .venv
.venv\Scripts\Activate.ps1      # Windows PowerShell
source .venv/bin/activate       # Linux / macOS
pip install -r requirements-dev.txt
python run.py
```

Buka `http://127.0.0.1:5000`. Di Windows bisa juga klik dua kali `start.bat`.

### Tes dan lint

```bash
pytest                                   # semua tes
python tests/e2e/run_e2e.py              # hanya tes ujung ke ujung
flake8 . --select=E9,F63,F7,F82          # galat sintaks dan nama yang tidak dikenal
python scripts/build_pandu.py --check    # gambar Pandu di repo sama dengan skrip
```

CI di GitHub menjalankan pemeriksaan yang sama di Python 3.10, 3.11, dan 3.12 untuk setiap push dan pull request ke `main`.

### Gambar Pandu

Gambar di `app/static/brand/pandu/` sudah ada di repo. Buat ulang hanya setelah mengubah `scripts/build_pandu.py`:

```bash
python scripts/build_pandu.py
```

## Deploy ke Vercel

MakSi berjalan sebagai Vercel Function (Python 3.12, dikunci di `.python-version`).

- `index.py` menyediakan objek Flask `app` untuk Vercel.
- `vercel.json` menyalin `app/static` ke `public/static` saat build. Alamatnya tetap `/static/...`.
- Setiap push ke `main` memperbarui [maksi-tau.vercel.app](https://maksi-tau.vercel.app/). Cabang lain dan pull request mendapat alamat pratinjau sendiri.

Untuk memasang di akun Vercel sendiri: buka vercel.com, pilih **Add New** lalu **Project**, impor repo ini, lalu tekan **Deploy**. Tanpa variabel tambahan, situs membaca `data/merchants.json` dan `/admin` mati.

## Dashboard admin data (`/admin`)

Tim mengurus kantin, stan, menu, harga, status habis, dan akun admin di `/admin`, tanpa mengedit JSON. Pengunjung biasa tidak perlu login.

- **Penyimpanan.** Tabel `canteens`, `merchants`, `items`, `admins`, `audit_log`, dan `login_attempts`, lewat SQLAlchemy Core: Supabase Postgres di Vercel, SQLite di laptop. Kantin, stan, dan menu saling terhubung dengan foreign key.
- **Nonaktif, bukan hapus.** Data yang dinonaktifkan hilang dari situs tetapi tetap tersimpan. Kantin nonaktif ikut menyembunyikan semua stannya. Hapus permanen hanya tersedia untuk data nonaktif, dan kantin baru bisa dihapus setelah stannya kosong. "Tidak dijual" juga menyembunyikan menu dari situs dan dari paket. Pakai status itu untuk menu yang berhenti dijual, bukan yang habis hari ini saja. Rating stan masih tersimpan di data, tetapi tidak ditampilkan sampai ada sumber penilaian yang jelas.
- **Riwayat.** Setiap perubahan dicatat (siapa, kapan, isi sebelum dan sesudah) dan bisa dibatalkan satu per satu dari halaman Riwayat, selama datanya belum diubah lagi sesudahnya.
- **Tidak saling timpa.** Setiap baris punya nomor versi. Form yang dibuka sebelum admin lain menyimpan akan ditolak dengan pesan, tidak menimpa.
- **Akun dan peran.** Pemilik (owner) bisa menambah, menonaktifkan, dan mengatur ulang password akun. Editor mengurus data kantin. Kontributor (relawan) hanya mengirim usulan yang baru tampil setelah disetujui pemilik atau editor; password awalnya sementara, wajib diganti saat masuk pertama dan hangus setelah 3 hari. Semua admin bisa mengganti password sendiri, minimal 12 karakter.
- **Sesi.** Akun yang dinonaktifkan langsung keluar. Setelah password diganti, semua sesi yang masuk dengan password lama ikut keluar, kecuali browser yang menggantinya.
- **Batas login.** Setelah 5 kali gagal dari satu alamat IP dalam 15 menit, percobaan berikutnya dari IP itu ditolak. Batas ini dihitung per IP, jadi orang lain tidak bisa mengunci akunmu dengan sengaja salah password.
- `/admin` hanya aktif kalau `SECRET_KEY` dan `DATABASE_URL` diisi. Di laptop, pakai `DATABASE_URL=sqlite:///instance/maksi.db` (folder `instance/` tidak ikut di-commit).

### Menyiapkan di Vercel

1. Buat proyek di [supabase.com](https://supabase.com). Buka **Connect**, pilih **Transaction pooler** (port 6543), salin connection string-nya, lalu isi password database.
2. Di Vercel, buka proyek MakSi, masuk ke **Settings > Environment Variables**, lalu tambahkan:

   | Nama | Isi |
   | --- | --- |
   | `DATABASE_URL` | Connection string dari langkah 1 |
   | `SECRET_KEY` | Hasil `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `ADMIN_USERS` | JSON berisi nama dan hash password pemilik pertama, contoh `{"bhre": "scrypt:..."}`. Hanya dipakai sekali, selama tabel akun masih kosong. Setelah itu akun diatur dari halaman **Akun admin** |

   Hash password dibuat sendiri oleh setiap anggota di laptopnya, supaya password aslinya tidak pernah dikirim ke siapa pun:

   ```bash
   python -c "from werkzeug.security import generate_password_hash as g; import getpass; print(g(getpass.getpass('Password: ')))"
   ```

3. Redeploy. Kunjungan pertama membuat tabel dan mengisinya dari baris terbaru tabel lama `data_versions` kalau ada (jadi perubahan admin sebelumnya ikut pindah), atau dari `data/merchants.json`.

> [!IMPORTANT]
> Connection string dan `SECRET_KEY` hanya disimpan di Environment Variables Vercel, tidak pernah di repo.

> [!NOTE]
> Data di database tidak otomatis kembali ke repo. Untuk menyimpannya di GitHub, tekan **Unduh JSON** di dashboard, timpa `data/merchants.json`, lalu commit.

## Video presentasi

Tonton demo MakSi di YouTube: [youtu.be/WXnUf3ifV6o](https://youtu.be/WXnUf3ifV6o)
