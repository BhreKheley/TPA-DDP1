<p><img src="app/static/brand/png/maksi-logo-horizontal-light.png" alt="MakSi" width="240"></p>

# MakSi: makan siang sesuai uang saku

**Tugas Pemrograman Akhir (TPA) - Dasar-Dasar Pemrograman 1 (DDP1) Gasal 2026/2027**  
**Kelompok 5 - Fakultas Ilmu Komputer, Universitas Indonesia**

---

**Coba langsung:** [maksi-tau.vercel.app](https://maksi-tau.vercel.app/) · **Cara berkontribusi:** [CONTRIBUTING.md](CONTRIBUTING.md)

## Ringkasan Proyek

**MakSi** (singkatan dari *makan siang*, sebelumnya bernama Smart Meal Finder) adalah aplikasi web rekomendasi paket makan mahasiswa Universitas Indonesia berbasis batas uang saku harian. Aplikasi membantu mahasiswa di kampus Depok memilih kombinasi makanan dan minuman yang paling memuaskan di kantin kampus terdekat tanpa melewati anggaran yang tersedia.

Paket makan dan minum dicari dengan mencoba semua pasangan menu di setiap kantin, sedangkan mode jajan memodelkan pemilihan camilan dan minuman sebagai **0/1 Knapsack Problem** dengan *Dynamic Programming*. Aplikasi punya tiga alur makan riil mahasiswa (Kombo Lengkap Makan+Minum, Mode Bawa Tumbler/Makanan Saja, serta Mode Fleksibel/Jajan Hemat), analisis selisih budget (*deficit handling*), dan direktori 6 kantin ikonik Universitas Indonesia.

---

## Tim Pengembang (Kelompok 5)

| Anggota | NPM | GitHub & Email | Peran & Tanggung Jawab | Reviewer Rekan |
|---|---|---|---|---|
| **Bhre Nabil Faeyza** | `2606887563` | [@BhreKheley](https://github.com/BhreKheley) (`bhrenabil@gmail.com`) | Ketua & Core Algorithm Lead (`core/budget.py`, 0/1 Knapsack DP, GCD scaling, Pytest suite) | Review PR #1 (Naisya) |
| **Naisya Alikha Putri** | `2606888276` | [@naisyaalika](https://github.com/naisyaalika) (`naisyaa.alikha@gmail.com`) | Data & UX Design Lead (`data/merchants.json`, `core/loader.py`, copywriting, desain Figma) | Review PR #3 (Johannes) |
| **Johannes Praba Aji** | `2606748465` | [@Ojokz](https://github.com/Ojokz) (`johannespraba25@gmail.com`) | Web App & QA DevOps Lead (`app/routes.py`, Jinja templates, responsive CSS/JS, CI/CD, E2E suite) | Review PR #2 (Bhre) |

---

## Rancangan Sistem & Desain

- **Blueprint Workflow & Arsitektur Tim:** [docs/ARCHITECTURE_AND_WORKFLOW.md](docs/ARCHITECTURE_AND_WORKFLOW.md)
- **Panduan brand (logo, warna, huruf, ikon, nota):** [docs/BRAND.md](docs/BRAND.md)
- **Alur pengguna, peta layar, dan diagram arsitektur (Mermaid):** [docs/ARCHITECTURE_AND_WORKFLOW.md](docs/ARCHITECTURE_AND_WORKFLOW.md#1-alur-pengguna)
- **Prototipe Figma:** [Smart Meal Finder UI - Figma](https://www.figma.com/design/a3I0azJfnOlE04Z8s3TvHB)

---

## Arsitektur Modular

Sistem dibangun menggunakan prinsip pemisahan tanggung jawab (*separation of concerns*):

1. **Lapisan Data & Validator (`core/loader.py`):**
   - Membaca dan memvalidasi dataset survei kantin UI (`data/merchants.json`).
   - Menggunakan `@dataclass(frozen=True)` (`MenuItem`) agar objek item menu bersifat *immutable*, serta hierarki *custom exception* (`DataFileNotFoundError`, `JSONParseError`, `DataValidationError`).
   - Menyediakan utilitas penyaringan item berdasarkan kantin, harga maksimum, dan normalisasi tag diet (`halal`, `vegetarian`, `spicy`/`pedas`, `non-spicy`).
2. **Lapisan Algoritma Anggaran (`core/budget.py`):**
   - Ditulis menggunakan pustaka standar Python tanpa dependensi optimasi eksternal.
   - `knapsack_01_dp`: Memaksimalkan total *satisfaction score* dalam batas anggaran menggunakan tabel Dynamic Programming 2D dengan penskalaan FPB/GCD. Dipakai di mode jajan untuk mencari gabungan camilan dan minuman paling memuaskan di setiap kantin, berapa pun jumlah itemnya.
   - `recommend_meals`: Mengelompokkan kandidat per kantin agar item tetap dalam satu lokasi, mencoba semua pasangan makanan dan minuman (ditambah satu camilan) untuk paket makan, mendukung mode Kombo Lengkap (`1 Makanan + 1 Minuman`), Mode Bawa Tumbler (`food_only=True`), dan Mode Fleksibel (`require_combo=False`), serta menghitung defisit dan opsi alternatif jika budget belum mencukupi paket komplit.
3. **Lapisan Web & REST API (`app/`, `run.py`):**
   - Dibangun dengan Flask menggunakan *application factory pattern* (`create_app`).
   - Menyediakan antarmuka web responsif (`/`, `/recommend`, `/merchants`) serta endpoint JSON (`/api/recommend`, `/api/merchants`).
4. **Pengujian Otomatis & CI/CD (`tests/`, `.github/workflows/ci.yml`):**
   - Pengujian unit, rute web, dan harness 4-tier E2E (250 kasus uji pytest).
   - Pipeline GitHub Actions menjalankan linting `flake8` dan pengujian `pytest` pada Python 3.10, 3.11, dan 3.12.

---

## Cakupan 6 Kantin Kampus UI Depok

Dataset `data/merchants.json` memuat **10 stan makanan dengan 41 menu (40 tersedia, 1 habis)** yang mencakup 6 kawasan kantin ikonik Universitas Indonesia:

1. **Dallas (Di Bawah Lindungan Allah SWT)** - FMIPA UI (di lantai bawah musala FMIPA)
2. **Takor (Taman Korea)** - FISIP UI (area yang dulunya dikenal sebagai Balsem / Balik Semak)
3. **Kansas (Kantin Sastra)** - FIB UI (bangunan beratap kerucut khas Fakultas Ilmu Pengetahuan Budaya)
4. **Kantek (Kantin Teknik)** - FT UI (area Fakultas Teknik dekat Jembatan Teksas)
5. **Kancil (Kantin Pacil) Fasilkom** - Fasilkom UI (ID `fasilkom`; tautan lama dengan nama `balgebun` tetap terbuka)
6. **Pusgiwa (Pusat Kegiatan Mahasiswa)** - Gedung Pusgiwa UI

---

## Struktur Direktori

```text
TK DDP1/
├── .github/workflows/ci.yml              # Pipeline GitHub Actions CI
├── app/
│   ├── __init__.py                       # App factory & filter format_rupiah
│   ├── routes.py                         # Controller halaman web & REST API
│   ├── static/
│   │   ├── css/style.css                 # Stylesheet responsif (360px - 1440px+)
│   │   └── js/main.js                    # Interaksi form, preset mode & live search
│   └── templates/
│       ├── base.html                     # Layout utama, navigasi, footer
│       ├── index.html                    # Halaman awal & pencari budget
│       ├── results.html                  # Halaman tiket rekomendasi & defisit
│       ├── merchants.html                # Direktori kantin + filter live
│       ├── error.html                    # Halaman error HTTP 400/404/405
│       └── macros/icons.html             # Sistem ikon SVG kustom
├── core/
│   ├── __init__.py
│   ├── loader.py                         # Validator & pemuat dataset JSON
│   └── budget.py                         # Algoritma 0/1 Knapsack DP & optimizer
├── data/
│   └── merchants.json                    # Dataset 6 kantin UI (10 stan, 41 menu)
├── docs/
│   ├── ARCHITECTURE_AND_WORKFLOW.md      # Alur pengguna, peta layar, arsitektur (Mermaid)
│   ├── BRAND.md                          # Panduan logo, warna, huruf, dan ikon MakSi
│   └── PR_REVIEWS.md                     # Catatan tinjauan Pull Request tim
├── tests/                                # Pytest unit, web route & 4-tier E2E
├── README.md                             # Dokumentasi utama proyek
├── requirements.txt                      # Dependensi saat aplikasi berjalan (Flask)
├── requirements-dev.txt                  # Tambahan untuk tes dan lint (pytest, flake8)
├── run.py                                # Titik masuk server Flask lokal
└── start.bat                             # Skrip peluncur cepat Windows
```

---

## Cara Menjalankan Aplikasi Secara Lokal

### 1. Prasyarat
- Python 3.10 atau lebih baru
- Git

### 2. Persiapan Lingkungan & Instalasi
```bash
git clone https://github.com/BhreKheley/TPA-DDP1.git
cd TPA-DDP1

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements-dev.txt
```

### 3. Menjalankan Server Web
```bash
python run.py
```
Atau klik dua kali `start.bat` pada Windows. Buka `http://127.0.0.1:5000` di peramban.

### 4. Membuat ulang gambar maskot Pandu
Gambar Pandu (`app/static/brand/pandu/*.svg`) dibuat oleh skrip Python standar dan sudah ada di repo, jadi tidak perlu dijalankan untuk memakai aplikasi. Jalankan hanya setelah mengubah desain Pandu:
```bash
python scripts/build_pandu.py          # tulis ulang SVG
python scripts/build_pandu.py --check  # pastikan SVG di repo sama dengan skrip (keluar 0 kalau sama)
```

### 5. Menjalankan Pengujian & Linting
```bash
pytest -v
python tests/e2e/run_e2e.py
flake8 core app tests --max-line-length=120
```

---

## Deploy ke Vercel

MakSi bisa dijalankan sebagai Vercel Function (Python) tanpa server sendiri.

- `index.py` menyediakan objek Flask `app` yang dicari Vercel.
- `vercel.json` menyalin `app/static` ke `public/static` saat build, karena di Vercel file statis dilayani dari folder `public/`. Alamatnya tetap `/static/...`.
- `.python-version` mengunci Python 3.12.

Versi yang sedang tayang: [maksi-tau.vercel.app](https://maksi-tau.vercel.app/). Setiap push ke `main` memperbarui situs ini.

Langkahnya: buka vercel.com, pilih **Add New** lalu **Project**, impor repositori ini, biarkan pengaturan bawaan, lalu tekan **Deploy**. Setiap push ke cabang lain akan mendapat alamat pratinjau sendiri.

## Dashboard admin data (`/admin`)

Tim mengurus kantin, stan, menu, harga, status habis, dan akun admin lewat `/admin`, tanpa mengedit JSON. Pengunjung biasa tetap tanpa login.

- Data disimpan di tabel database (`canteens`, `merchants`, `items`, `admins`, `audit_log`, `login_attempts`) lewat SQLAlchemy Core: **Supabase Postgres** di Vercel, SQLite di laptop. Kantin, stan, dan menu saling terhubung dengan foreign key.
- **Nonaktif, bukan hapus.** Kantin, stan, atau menu yang dinonaktifkan hilang dari situs tapi datanya tetap ada. Kantin nonaktif ikut menyembunyikan semua stannya. Hapus permanen hanya muncul untuk data nonaktif, dan kantin baru bisa dihapus kalau stannya sudah kosong. "Habis" berbeda dari nonaktif: menu habis tetap tampil dengan label habis.
- **Riwayat.** Setiap perubahan tercatat (siapa, kapan, isi sebelum dan sesudah) dan bisa dibatalkan satu per satu dari halaman Riwayat, selama datanya belum diubah lagi sesudahnya.
- **Tidak saling timpa.** Setiap baris punya nomor versi. Form yang dibuka sebelum admin lain menyimpan akan ditolak dengan pesan, bukan menimpa.
- **Akun dan peran.** Pemilik (owner) bisa menambah, menonaktifkan, dan mengatur ulang password akun; editor hanya mengurus data kantin. Semua admin bisa mengganti password sendiri (minimal 12 huruf). Akun yang dinonaktifkan langsung keluar.
- **Batas login.** 5 kali gagal untuk satu nama atau satu IP dalam 15 menit menolak percobaan berikutnya.
- `/admin` hanya aktif kalau `SECRET_KEY` dan `DATABASE_URL` diisi. Tanpa `DATABASE_URL`, situs membaca `data/merchants.json` saja.
- Di laptop: `DATABASE_URL=sqlite:///instance/maksi.db` (folder `instance/` tidak ikut di-commit).

### Menyiapkan di Vercel

1. Buat proyek di [supabase.com](https://supabase.com) (gratis). Buka **Connect**, pilih **Transaction pooler** (port 6543), lalu salin connection string-nya dan isi password database.
2. Di Vercel, buka proyek MakSi, masuk ke **Settings > Environment Variables**, lalu tambahkan:

   | Nama | Isi |
   | --- | --- |
   | `DATABASE_URL` | connection string dari langkah 1 |
   | `SECRET_KEY` | hasil `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `ADMIN_USERS` | JSON pasangan nama dan hash password untuk pemilik pertama, contoh `{"bhre": "scrypt:..."}`. Hanya dipakai sekali, saat tabel akun masih kosong; setelah itu akun diatur dari halaman **Akun admin**. |

   Hash password dibuat oleh masing-masing anggota di laptopnya sendiri, supaya password aslinya tidak pernah dikirim ke siapa pun:

   ```
   python -c "from werkzeug.security import generate_password_hash as g; import getpass; print(g(getpass.getpass('Password: ')))"
   ```

3. Redeploy. Kunjungan pertama membuat tabel dan mengisinya dari versi terbaru di tabel lama `data_versions` (kalau ada, jadi perubahan admin sebelumnya ikut pindah), atau dari `data/merchants.json`. Tabel `data_versions` dibiarkan, tidak dihapus.

Data di database tidak otomatis kembali ke repo. Untuk menyimpannya di GitHub, unduh JSON dari dashboard (**Unduh JSON**), timpa `data/merchants.json`, lalu commit.

## Tautan Video Presentasi
- Video Demo (Maksimal 15 Menit): `https://youtu.be/placeholder` (diperbarui setelah perekaman selesai)
