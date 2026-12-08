# Arsitektur dan alur kerja MakSi

MakSi (makan siang) membantu mahasiswa UI mencari menu kantin kampus Depok yang muat di uang makannya. Pengguna mengetik nominal, memilih cara makan, lalu membaca hasilnya sebagai nota berisi menu, total, dan sisa uang. Tidak ada login dan tidak ada izin lokasi.

Diagram di dokumen ini memakai Mermaid, jadi tampil langsung di GitHub.

## 1. Alur pengguna

```mermaid
flowchart TD
    A([Buka MakSi]) --> B[Ketik uang makan<br/>15000, 15.000, atau Rp 15.000<br/>atau tekan nominal cepat]
    B --> C{Nominal valid?<br/>angka bulat, 1 sampai 1.000.000}
    C -- tidak --> C1[Pesan merah di bawah kolom<br/>isian lain tetap tersimpan] --> B
    C -- ya --> D[Pilih cara makan:<br/>makan dan minum, bawa tumbler,<br/>atau jajan bebas]
    D --> E{Perlu atur kantin<br/>atau preferensi?}
    E -- ya --> E1[Buka Kantin dan preferensi:<br/>kantin, halal, vegetarian,<br/>pedas atau tidak pedas] --> F
    E -- tidak --> F[Tekan Cari makan]
    A -. pertama kali .-> T1[Tur Pandu 4 langkah<br/>bisa dilewati, sekali saja]
    T1 -.-> B
    F --> LD[Layar muat Pandu<br/>sekitar 1,2 detik]
    LD --> G{Hasil}
    G -- ada paket --> H[Nota per paket:<br/>menu, total, sisa]
    G -- uang kurang --> I[Masih kurang Rp X<br/>+ menu yang tetap terbeli]
    G -- filter terlalu sempit --> J[Tidak ada menu yang cocok]
    I --> I1[Coba bawa tumbler / lihat jajanan /<br/>pakai nominal termurah] --> G
    J --> J1[Hapus filter] --> G
    H --> K{Mau ubah?}
    K -- cara makan --> K1[Tekan pilihan cara makan<br/>di atas nota] --> G
    K -- nominal atau kantin --> L[Tekan Ubah di ringkasan,<br/>lalu Cari lagi] --> G
    K -- lihat stan --> N[Tekan nama kantin di nota:<br/>halaman Kantin terbuka di kantin itu]
    K -- tidak --> M([Jalan ke kantin])
    N --> P[Peta kantin dan tombol Rute<br/>di halaman Kantin]
    P --> M
    N --> N1[Hitung paket di kantin ini:<br/>beranda dengan kantin terisi] --> B
```

Tur pertama kali muncul sekali di beranda (disimpan di `localStorage['maksi-tour']`), bisa dilewati, dan diputar ulang lewat tombol Tanya Pandu. Layar muat tampil sekitar 1,2 detik (600 ms kalau pengguna memilih kurangi gerak); tanpa JavaScript formulir langsung terkirim. Di halaman Kantin, peta dan tombol Rute membuka Google Maps ke kantin itu.

Jalur tercepat sesuai rancangan: dua langkah, ketik nominal lalu baca daftar. Pilihan kantin dan preferensi disembunyikan di bagian yang bisa dibuka supaya formulir di HP tetap pendek.

Formulir memakai GET, jadi alamat hasil bisa dibagikan ke teman, dimuat ulang tanpa peringatan "kirim ulang formulir", dan tombol kembali di HP bekerja seperti biasa. Kalau nominal salah, server menampilkan beranda lagi dengan pesan di bawah kolom dan isian yang sudah dipilih, bukan halaman galat terpisah.

## 2. Peta layar

```mermaid
flowchart LR
    Home["Beranda /<br/>formulir, cara pakai,<br/>daftar kantin"] -->|Cari makan| Hasil["Hasil /recommend<br/>nota paket"]
    Hasil -->|Ubah| Hasil
    Hasil -->|Beranda| Home
    Home -->|Kantin| Dir["Kantin /merchants<br/>tab kantin, peta, Rute, cari menu"]
    Home -->|Tentang| Abt["Tentang /about<br/>Cara Kerja, data, Tim Kami"]
    Dir -->|Cari paket di kantin ini| Hasil
    Home -. nominal salah .-> Err["Halaman galat<br/>400 atau 404"]
    Err --> Home
```

| Layar | Isi | Tujuan |
| --- | --- | --- |
| Beranda | Hero dengan Pandu, kolom nominal, empat nominal cepat, tiga cara makan, kantin dan preferensi (opsional), tombol Cari makan, Cara Kerja, Kenapa MakSi, daftar kantin (Lihat menu, Buka di Maps) | Sampai ke hasil secepat mungkin |
| Hasil | Ringkasan pencarian yang bisa diubah di tempat, nota per paket, penjelasan cara memilih paket | Memutuskan mau makan apa |
| Uang kurang | Selisih yang kurang, tiga jalan keluar, menu yang tetap terbeli | Tidak pernah halaman kosong |
| Kantin | Tab per kantin, pencarian langsung, saring kategori, daftar menu dengan harga. Saat satu kantin dipilih: catatan, tanggal "dicek tim" (kalau ada), pratinjau peta Google Maps, tombol Rute. Di tab Semua: tautan "Buka di Maps" per kantin | Melihat semua pilihan dan tahu jalan ke kantin |
| Tentang | Kenapa MakSi ada, Cara Kerja (alur lima langkah dan satu nota contoh dari data saat itu), dari mana datanya, Tim Kami (Kelompok 5), penutup Coba cari makan | Menjelaskan cara kerja dan siapa pembuatnya |
| Admin | Ringkasan angka, menu tersedia per kantin, tabel semua menu dengan saringan, stan, riwayat perubahan, unduh JSON dan CSV | Tim memperbarui data tanpa menyentuh kode |

## 3. Arsitektur sistem

```mermaid
flowchart LR
    subgraph Browser["Browser HP atau laptop"]
        UI["HTML + CSS<br/>JS kecil opsional"]
    end
    subgraph Server["Server Flask (Python)"]
        R["app/routes.py<br/>rute, validasi input,<br/>render Jinja"]
        T["app/templates<br/>base, index, results,<br/>merchants, about, error"]
        subgraph Core["core: logika murni"]
            B["budget.py<br/>recommend_meals<br/>knapsack_01_dp"]
            L["loader.py<br/>load_merchants<br/>validasi skema"]
        end
    end
    D[("data/merchants.json<br/>kantin, stan, menu, harga")]

    UI -- "GET /, GET /recommend,<br/>GET /merchants" --> R
    R --> T
    T -- HTML --> UI
    R -- panggil fungsi --> B
    R -- get_merchants --> L
    L -- baca dan validasi --> D
    B -. memakai model .-> L
```

- Hanya `app` yang berbicara dengan browser, dan hanya `core` yang menyentuh data. Keduanya terhubung lewat pemanggilan fungsi biasa, jadi logika bisa diuji tanpa menjalankan server.
- Semua fitur berjalan tanpa JavaScript. `main.js` hanya menambah pratinjau rupiah, nominal cepat, validasi sebelum kirim, dan pencarian langsung di halaman Kantin.
- Server tidak menyimpan data pengguna.

### Struktur folder

```
app/
  __init__.py          create_app(), filter rupiah dan label diet, halaman galat
  routes.py            rute web dan API
  pandu.py             mood Pandu dan result_mood
  templates/           base, index, results, merchants, about, error, macros/icons.html, macros/pandu.html
  static/css/style.css token warna, tipografi, tata letak mobile-first
  static/js/main.js    interaksi kecil (opsional)
  static/brand/        logo SVG, ikon aplikasi, ekspor PNG, pandu/ (SVG maskot)
  static/manifest.webmanifest
core/
  loader.py            model MenuItem dan Merchant, memuat dan memvalidasi JSON
  budget.py            kandidat paket per kantin, knapsack 0/1 untuk jajan, kasus uang kurang
data/merchants.json    hasil survei lapangan
scripts/build_pandu.py pembuat SVG Pandu (--check untuk verifikasi)
tests/                 pytest unit dan e2e (dijalankan CI di setiap push)
docs/                  dokumen ini, BRAND.md, catatan review PR
```

## 4. Alur satu permintaan

```mermaid
sequenceDiagram
    actor M as Mahasiswa
    participant B as Browser
    participant R as routes.recommend
    participant L as loader
    participant K as budget.recommend_meals
    M->>B: ketik 15000, pilih makan dan minum
    B->>R: GET /recommend?budget=15.000&mode=combo
    R->>R: parse_budget (15.000 menjadi 15000; kosong, 0, desimal, atau di atas 1.000.000 balik ke beranda + pesan, 400)
    R->>L: get_merchants()
    L-->>R: daftar Merchant tervalidasi
    R->>K: recommend_meals(budget, filter kantin, diet, mode)
    K->>K: saring menu tersedia dan sesuai filter
    K->>K: kandidat paket per kantin (pasangan menu, knapsack 0/1 untuk jajan)
    alt ada paket
        K-->>R: SUCCESS + paket
        R-->>B: results.html (nota)
    else uang kurang
        K-->>R: INSUFFICIENT_BUDGET + selisih + menu yang terbeli
        R-->>B: results.html (masih kurang Rp X)
    else filter kosong
        K-->>R: NO_MATCHING_ITEMS
        R-->>B: results.html (tidak ada menu yang cocok)
    end
    B-->>M: baca total dan sisa
```

## 5. Logika inti

1. **Saring.** Ambil menu yang tersedia, sesuai kantin dan preferensi diet, dan sesuai cara makan (bawa tumbler hanya makanan berat).
2. **Bentuk kandidat paket per kantin.** Kombinasi hanya dibentuk dalam satu kantin.
   - *Makan dan minum*: coba semua pasangan 1 makanan + 1 minuman, juga dengan tambahan 1 camilan.
   - *Bawa tumbler*: makanan berat saja.
   - *Jajan saja*: semua menu satuan dan pasangan, ditambah satu gabungan dari `knapsack_01_dp`. Knapsack 0/1 memperlakukan uang makan sebagai kapasitas, harga sebagai bobot, dan skor kepuasan sebagai nilai, lalu dengan pemrograman dinamis mencari gabungan camilan dan minuman dengan nilai tertinggi yang totalnya tidak melewati anggaran, berapa pun jumlah itemnya.
   - Preferensi pedas atau tidak pedas hanya berlaku untuk makanan dan camilan, karena minuman tidak punya rasa pedas.
3. **Label paket.** Paket dengan nilai tertinggi diberi label Paling kenyang, yang termurah Paling hemat.
4. **Uang kurang.** Jika tidak ada paket yang muat untuk cara makan itu, hitung selisih ke paket termurah dan tampilkan menu satuan yang tetap terbeli.

## 6. Pandu

Pandu adalah maskot MakSi. Gambarnya SVG piksel yang dibuat oleh `scripts/build_pandu.py` dan disimpan di `app/static/brand/pandu/` (satu file per mood, plus sprite sheet untuk mood yang bergerak). Makro `pandu()` di `app/templates/macros/pandu.html` memasangnya di server, jadi tampil tanpa JavaScript. Mood hasil dipilih di `app/pandu.py` (`result_mood`). Dengan kurangi gerak atau tanpa JS, sprite diam di frame pertama.

| Mood | Tempat | Kalimat contoh |
| --- | --- | --- |
| Lapar | Beranda, di samping judul | Laper nih. Uang makanmu hari ini berapa? |
| Semangat | Beranda, saat nominal valid diketik (JS ganti gambar) | Rp 15.000? Siap, Pandu cariin! |
| Kaget | Beranda, saat nominal di atas Rp 50.000 (JS) | Wih, sultan! Semua kantin bisa nih. |
| Menghitung | Layar muat | Ngitung receh dulu... / Ngintip menu {kantin}... / Nyari yang paling kenyang... |
| Kenyang | Hasil, ada paket | Ketemu! Paket ini pas di kantong. |
| Bangga | Hasil, paket teratas menyisakan Rp 2.000 atau lebih | Hemat! Masih sisa Rp X buat jajan. |
| Sedih | Hasil, uang kurang | Yah, masih kurang Rp X. |
| Bingung | Hasil, tidak ada menu yang cocok | Nggak ada menu yang cocok. Coba hapus filter? |
| Menunjuk | Halaman Kantin, di samping peta | Kantinnya di sini. Tekan Rute buat jalan ke sana. |
| Melambai | Halaman Tentang, bagian Tim | Halo! Ini tim di balik MakSi. |
| Ngemil | Halaman Tentang, penutup | Yuk cari makan. |
| Pusing | Halaman galat 500 dan 400 | Aduh, ada yang error. Coba lagi sebentar ya. |
| Tidur | Halaman galat 404 dan 405 | Zzz... halaman ini nggak ada. |

Pandu juga jadi pemandu: tur empat langkah di beranda (sekali saja, `localStorage['maksi-tour']`), tombol Tanya Pandu di semua halaman pengunjung, satu petunjuk di nota pertama (`localStorage['maksi-hint-result']`), dan rel penanda gulir di layar lebar. Kalau desain Pandu berubah, jalankan `python scripts/build_pandu.py` dan commit SVG-nya; `--check` dipakai untuk memastikan SVG di repo sama dengan skrip.

## 7. Dari mana data dan seberapa segar

- Harga dan porsi dicatat tim langsung di kantin dan disimpan di `data/merchants.json` (atau di Supabase, lihat bagian 8). MakSi tidak punya data stok langsung: menu bisa habis, jadi pengunjung diminta mengecek di stan.
- Tiap stan punya kolom opsional `checked_at` (`YYYY-MM-DD`), divalidasi di `parse_merchants` di `core/loader.py`. Halaman Kantin menampilkan tanggal terbaru dari stan di kantin itu sebagai "dicek tim". Kalau kosong, kalimatnya tidak tampil. Saat rilis kolom ini kosong untuk semua stan; tanggal tidak dikarang.
- Admin mengisi `checked_at` dengan tanggal hari itu setiap kali stan disimpan dari formulir, saat satu menu ditandai habis atau tersedia, dan saat "Tandai semua tersedia". Memulihkan versi lama memakai tanggal yang ada di versi itu.
- Nilai stan (bintang) di kartu diberi label "Nilai dari tim".
- Kantin Fasilkom bernama "Kancil (Kantin Pacil) Fasilkom" dengan ID `fasilkom`. Tautan lama dengan `balgebun` tetap terbuka.
- Tempat peta tiap kantin ada di `CANTEEN_PLACES` di `app/routes.py`. Kantin baru dari admin memakai `"<nama kantin>, Universitas Indonesia, Depok"`.

## 8. Keputusan: data pindah ke Supabase untuk dashboard admin

Rancangan memilih file JSON dan menyebut akan ditinjau ulang "jika data melewati beberapa ratus merchant". Alasan meninjau ulang lebih awal: tim ingin menambah data seluruh kantin UI lewat halaman admin, dan Vercel tidak bisa menulis file.

- **Yang berubah:** `core/store.py` memilih tempat data. Dengan `DATABASE_URL`, data disimpan di Supabase Postgres sebagai satu nilai JSON per versi (tabel `data_versions`). Tanpa itu, dipakai `data/merchants.json` seperti sebelumnya.
- **Yang tetap:** bentuk data, validasi (`parse_merchants`), dan seluruh logika rekomendasi. Pengunjung tetap tanpa login; hanya `/admin` yang butuh login.
- **Dua admin menyimpan bersamaan:** penyimpanan memakai kunci di Postgres, jadi perubahan diterapkan bergantian di atas data terbaru dan tidak saling menghapus. Kalau dua orang mengedit stan yang sama di waktu yang sama, simpanan terakhir yang berlaku.
- **Data baru terlihat:** setiap instance Vercel membaca ulang data paling lama 30 detik sekali.
- **Catatan rilis (ganti nama di database live):** database Supabase hanya menyalin `data/merchants.json` sekali, sebagai versi 1. Perubahan nama kantin di file JSON (misalnya Balgebun menjadi Kancil (Kantin Pacil) Fasilkom) tidak ikut masuk ke database yang sudah terisi. Setelah rilis, ganti nama kantin Fasilkom lewat `/admin`; tanggal "dicek tim" juga baru terisi setelah stan disimpan dari sana.

```mermaid
flowchart LR
    A[Admin di /admin] -->|login + CSRF| R[app/admin.py]
    R -->|validasi parse_merchants| S[core/store.py]
    S -->|DATABASE_URL ada| P[(Supabase Postgres<br/>data_versions)]
    S -->|tanpa DATABASE_URL| F[(data/merchants.json)]
    V[Pengunjung] --> W[app/routes.py] --> C[get_merchants<br/>cache 30 detik] --> S
```

## 9. Alur kerja tim

```mermaid
flowchart LR
    I[Issue atau tugas<br/>dari rencana kerja] --> Br[Buat branch<br/>feat/..., fix/..., docs/...]
    Br --> C[Commit kecil<br/>satu perubahan per commit]
    C --> P[Pull request ke main]
    P --> CI{CI: pytest<br/>Python 3.10 sampai 3.12}
    CI -- gagal --> C
    CI -- lulus --> Rv[Review oleh anggota lain]
    Rv -- minta perubahan --> C
    Rv -- setuju --> Mg[Merge commit<br/>bukan squash]
    Mg --> Main[(main selalu bisa dijalankan)]
```

| Anggota | Bidang | Meninjau milik |
| --- | --- | --- |
| Bhre Nabil Faeyza | Logika inti (`core/budget.py`) dan pengujian | Naisya |
| Naisya Alikha Putri | Data kantin, `core/loader.py`, alur layar | Johannes |
| Johannes Praba Aji | Aplikasi web, templat dan tampilan, CI | Bhre |
