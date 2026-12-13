# Catatan review pull request

> **Sekilas:** tiga fitur pertama MakSi (data, algoritma, aplikasi web) masuk ke `main` lewat pull request. Setiap PR ditinjau anggota lain sebelum digabung. Dokumen ini mencatat isi tiap PR, apa yang diperiksa, dan catatan reviewernya.

MakSi (dulu Smart Meal Finder) · DDP1 Gasal 2026/2027 · Tim Seribu Perak

| PR | Fitur | Penulis | Reviewer | Disetujui |
|---|---|---|---|---|
| [#1](#pr-1-data-kantin-dan-pemuat-data) | Data kantin dan pemuat data | Naisya | Bhre | 10 November 2026 |
| [#2](#pr-2-algoritma-knapsack-dan-tesnya) | Algoritma knapsack dan tesnya | Bhre | Johannes | 17 November 2026 |
| [#3](#pr-3-aplikasi-web-flask-dan-ci) | Aplikasi web Flask dan CI | Johannes | Naisya | 21 November 2026 |

Pembagian tugas tim:

| Anggota | NPM | Bagian |
|---|---|---|
| Naisya Alikha Putri | 2606888276 | Data kantin dan desain UX |
| Bhre Nabil Faeyza | 2606887563 | Logika hitung dan pengujian |
| Johannes Praba Aji | 2606748465 | Aplikasi web dan CI |

Semua PR di bawah digabung ke `main` dengan merge commit (`--no-ff`).

---

## PR #1: Data kantin dan pemuat data

- Judul: `feat(data,loader): UI canteen dataset and schema validation data loader`
- Cabang: `feature/data-and-loader` ke `main`
- Author: Naisya (@naisyaalika)
- Reviewer: Bhre (@BhreKheley)
- Disetujui: 10 November 2026

### Isi perubahan

- `data/merchants.json`: 10 stan di 6 kantin UI, total 41 menu seharga Rp 2.000 sampai Rp 25.000
  - Dallas (FMIPA)
  - Pusgiwa
  - Takor (FISIP)
  - Kansas (FIB)
  - Kantek (FT)
  - Balgebun (Fasilkom)
- `core/loader.py`:
  - Enum `Category` (`FOOD`, `BEVERAGE`, `SNACK`)
  - Dataclass `MenuItem` yang tidak bisa diubah (`frozen=True`) dan `Merchant`
  - Kelas galat `MealFinderDataError`, `DataFileNotFoundError`, `JSONParseError`, `DataValidationError`
  - `load_merchants` dengan mode `strict`, ditambah `extract_all_items` dan `filter_items`
- `tests/test_loader.py`: 11 tes

### Yang diperiksa

| Butir | Syarat | Hasil |
|---|---|---|
| Jumlah kantin | Minimal 6 kantin UI | 6 kantin terisi |
| Rentang harga | Rp 2.000 sampai Rp 25.000 | Termurah Es Teh Tawar Rp 2.000, termahal Ikan Dori Teriyaki Rp 25.000 |
| Kategori | Hanya `food`, `beverage`, `snack` | Dicek lewat enum `Category` |
| Tag diet | Huruf kecil | Disimpan sebagai `frozenset` huruf kecil |
| Data tidak berubah | `MenuItem` tidak bisa diubah setelah dibuat | Mengubahnya memunculkan `FrozenInstanceError` |
| Data rusak | Galat yang jelas | Dicoba dengan JSON rusak dan harga negatif |
| Tes | Semua tes pemuat data lolos | 11 dari 11 lolos |

### Catatan reviewer

Bhre mencocokkan harga dengan kondisi di kantin. Menurutnya `MenuItem` yang tidak bisa diubah dan tag diet berbentuk `frozenset` aman dipakai di perhitungan knapsack.

---

## PR #2: Algoritma knapsack dan tesnya

- Judul: `feat(core,tests): knapsack 0/1 dynamic programming budget optimizer and test suite`
- Cabang: `feature/budget-algorithm` ke `main`
- Author: Bhre (@BhreKheley)
- Reviewer: Johannes (@Ojokz)
- Disetujui: 17 November 2026

### Isi perubahan

- `core/budget.py`:
  - `MealCombination`: satu paket berisi daftar menu, total harga, sisa uang, skor kepuasan, tanda uang pas, dan jenis paket
  - `RecommendationResult`: status (`SUCCESS`, `INSUFFICIENT_BUDGET`, `NO_MATCHING_ITEMS`), kekurangan uang, harga termurah, dan pilihan cadangan
  - `knapsack_01_dp`: knapsack 0/1 dengan tabel dua dimensi; harga dibagi FPB-nya supaya tabel tetap kecil, lalu pilihan menu ditelusuri balik dari tabel
  - `recommend_meals`: paket 1 makanan + 1 minuman per kantin, urutan paket terbaik, hitungan kekurangan uang, dan pilihan cadangan
- `tests/conftest.py`: data contoh untuk tes
- `tests/test_budget.py`:
  - Knapsack dibandingkan dengan cara greedy
  - Pembagian dengan FPB
  - Uang pas
  - Filter kantin dan diet
  - Input besar

### Yang diperiksa

| Butir | Syarat | Hasil |
|---|---|---|
| Hasil optimal | Menemukan jawaban yang terlewat oleh cara greedy | Lolos pada contoh yang menggagalkan greedy |
| Pembagian FPB | Tabel tetap kecil untuk harga ribuan | Di bawah 15 ms untuk uang sampai Rp 100.000 |
| Paket lengkap | Selalu ada makanan dan minuman saat `require_combo=True` | Terpenuhi |
| Kekurangan uang | Selisih dihitung saat uang tidak cukup | Uang Rp 5.000 dengan paket termurah Rp 10.000 memberi kekurangan Rp 5.000 |
| Uang pas | `is_exact_match` menyala saat sisa Rp 0 | Terpenuhi |
| Filter | Hanya menu dari kantin dan diet yang dipilih | Terpenuhi |
| Tes | Semua tes algoritma lolos | `tests/test_budget.py` lolos semua |

### Catatan reviewer

Johannes menjalankan tesnya sendiri dan 163 tes lolos. Dua hal yang ia catat: pembagian FPB menjaga tabel tetap kecil walau uangnya puluhan ribu, dan hitungan kekurangan uang berguna untuk halaman hasil saat uang pengguna kurang.

---

## PR #3: Aplikasi web Flask dan CI

- Judul: `feat(app,ci): Flask web application, Makara UI templates, and GitHub Actions CI workflow`
- Cabang: `feature/web-app-and-ci` ke `main`
- Author: Johannes (@Ojokz)
- Reviewer: Naisya (@naisyaalika)
- Disetujui: 21 November 2026

### Isi perubahan

- `app/__init__.py`: `create_app` dan filter Jinja `format_rupiah`
- `app/routes.py`: rute `/`, `/recommend`, `/merchants`, `/api/recommend`, dan `/api/merchants`
- `app/templates/`:
  - `base.html`: navigasi, logo, dan footer
  - `index.html`: kolom uang makan, tombol nominal Rp 10.000 sampai Rp 25.000, pilihan kantin, dan mode paket
  - `results.html`: kartu paket, bagian uang yang terpakai, tanda uang pas, keterangan kekurangan uang, dan menu hemat
  - `merchants.html`: daftar stan per kantin
  - `error.html`: halaman galat 400 dan 404
- `app/static/css/style.css`: tema kuning Makara (`#FFC700`), disusun untuk layar HP lebih dulu, tombol minimal 44 px, tanpa geser ke samping
- `app/static/js/main.js`: pratinjau nominal rupiah dan tombol nominal
- `tests/test_app.py` untuk rute web, dan `tests/e2e/` untuk tes ujung ke ujung
- `.github/workflows/ci.yml`: lint dan pytest di Python 3.10, 3.11, dan 3.12

### Yang diperiksa

| Butir | Syarat | Hasil |
|---|---|---|
| Struktur Flask | `create_app()` dan filter rupiah | `format_rupiah` menulis Rp 15.000 |
| Rute | Semua rute membalas 200 dengan isi yang benar | Dicek di browser dan test client |
| Tampilan HP | Nyaman di layar 375 px ke atas | Elemen tersusun ke bawah, tombol mudah disentuh |
| Ikon | Tanpa emoji | Ikon SVG di `macros/icons.html` |
| Uang kurang | Ada pilihan saat uang mepet | Uang Rp 10.000 menampilkan menu hemat |
| API | `/api/recommend` membalas JSON | 200 untuk input benar, 400 untuk input salah |
| CI | Lint dan pytest otomatis di GitHub | `ci.yml` berjalan |
| Tes | Semua tes lolos | 163 tes lolos |

### Catatan reviewer

Naisya mencoba tampilannya di HP dan bisa dipakai dengan satu tangan. Saat uang Rp 10.000, halaman hasil tetap menampilkan menu hemat yang masih terbeli. CI di GitHub lolos pada push pertama.
