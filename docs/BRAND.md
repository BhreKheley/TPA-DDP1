# Panduan brand MakSi

> **Sekilas:** MakSi tampil seperti struk kantin yang ramah. Koin piksel kuning, huruf piksel untuk wajahnya, huruf yang mudah dibaca untuk isinya, nota sebagai bentuk hasil, dan Pandu sebagai teman yang menunjukkan jalan. Dokumen ini berisi aturan agar semua tampilan dan teks MakSi terasa dibuat oleh satu tangan.

MakSi singkatan dari makan siang. Aplikasinya menjawab satu pertanyaan mahasiswa UI: dengan uang segini, aku bisa makan apa di kantin, dan sisanya berapa.

**Isi:** [Logo](#logo-koin-piksel-yang-tergigit) · [Warna](#warna) · [Huruf](#huruf) · [Ikon](#ikon) · [Nota](#nota-ciri-khas-antarmuka) · [Pandu](#pandu-maskot-maksi) · [Gaya bahasa](#gaya-bahasa)

![Logo MakSi di atas kuning](../app/static/brand/png/maksi-logo-on-yellow.png)

## Logo: koin piksel yang tergigit

Logo digambar sebagai pixel art di grid 16x16, sejalan dengan huruf piksel Silkscreen. Gaya piksel juga mengingatkan pada layar mesin kasir dan angka di struk.

| Bagian | Bentuk | Makna |
| --- | --- | --- |
| Koin kuning | Lingkaran piksel dengan cincin hitam di dalamnya | Uang saku. Cincin dalam seperti cetakan di koin rupiah |
| Bekas gigitan | Dua lekukan dan satu "gigi" piksel di kanan atas | Uang yang "dimakan": MakSi mengubah uangmu menjadi makanan |
| Garis tengah | Garis hitam mendatar | Tanda minus. Harga dikurangi dari uangmu, dan yang tersisa ditunjukkan di nota sebagai baris **Sisa** |

Karena berbasis piksel, logo hanya dipakai di ukuran kelipatan 16: 16, 32, 48, 64, dan seterusnya. Di ukuran lain pikselnya jadi tidak rata.

### Berkas

Semua ada di `app/static/brand/`.

| Berkas | Pakai untuk |
| --- | --- |
| `maksi-mark.svg` | Logo utama, favicon, header aplikasi |
| `maksi-mark-mono-black.svg`, `maksi-mark-mono-white.svg` | Cetak satu warna, latar berwarna, stempel |
| `maksi-app-icon.svg` | Sumber ikon aplikasi di layar HP |
| `maksi-logo-horizontal-light.svg`, `-dark.svg` | Lockup logo dan tulisan. Teksnya memakai fon Silkscreen, jadi untuk dokumen di luar web pakai versi PNG |
| `png/maksi-logo-horizontal-light.png`, `-dark.png`, `maksi-logo-on-yellow.png` | Slide, video, README, media sosial (latar transparan kecuali versi kuning) |
| `png/maksi-mark-512.png` | Foto profil, avatar repositori |
| `png/favicon-16.png`, `favicon-32.png`, `apple-touch-icon-180.png`, `icon-192.png`, `icon-512.png` | Favicon dan ikon aplikasi (dipakai `manifest.webmanifest`) |

### Aturan pakai

- Ruang kosong di sekeliling logo minimal 4 piksel grid (seperempat lebar koin).
- Ukuran terkecil: 16px untuk ikon saja, 132px lebar untuk logo dengan tulisan. Saat diperbesar, matikan penghalusan gambar (`image-rendering: pixelated`) supaya pikselnya tetap tajam.
- Di latar gelap pakai `maksi-logo-horizontal-dark`. Di latar kuning pakai versi mono hitam.
- Jangan menambah bayangan, gradasi, kilau, atau garis luar, dan jangan menghaluskan pikselnya. Jangan memutar koin; gigitan selalu di kanan atas.
- Jangan menaruh logo MakSi berdampingan dengan logo resmi Universitas Indonesia seolah-olah aplikasi resmi. MakSi adalah proyek mahasiswa.

## Warna

| Nama | Hex | Peran |
| --- | --- | --- |
| Kertas | `#FFFFFF` / `#FAFAF7` | Latar halaman dan kartu |
| Tinta | `#141414` | Teks utama, garis logo, pilihan aktif |
| Kuning | `#F5C400` | Tombol utama, pilihan nominal, sorotan baris Sisa |
| Kuning muda | `#FFF5CC` | Latar pilihan yang aktif |
| Abu tinta | `#4F4D48`, `#6E6B64` | Teks kedua dan keterangan |

Kuning tidak pernah dipakai sebagai warna teks di atas putih karena kontrasnya terlalu rendah. Teks di atas kuning selalu tinta. Hijau dan merah hanya untuk status (cukup, kurang). Mode gelap memakai token yang sama dengan nilai yang dibalik, lihat `:root` di `app/static/css/style.css`.

## Huruf

Dua peran, masing-masing satu keluarga:

- **Silkscreen** (huruf piksel) untuk teks pendek yang jadi wajah MakSi: tulisan logo, judul beranda, label nota, nomor langkah, dan angka Sisa. Kalimat yang lebih panjang, termasuk judul halaman, memakai Plus Jakarta Sans tebal supaya mudah dibaca. Bentuk pikselnya mengingatkan pada layar mesin kasir dan struk. Dipakai hanya di 18px ke atas, karena di ukuran kecil huruf piksel sulit dibaca.
- **Plus Jakarta Sans** untuk semua teks lain: paragraf, tombol, label, kolom isian, dan harga. Huruf ini mudah dibaca di layar HP, cocok dengan nuansa lokal, dan punya angka tabular untuk daftar harga.

| Peran | Huruf | Ukuran (token) | Tebal |
| --- | --- | --- | --- |
| Judul beranda | Silkscreen | 28px HP, 36px tablet, 48px desktop (`--t-xl` sampai `--t-3xl`) | 700 |
| Tulisan logo | Silkscreen | 22px (`--t-lg`) | 700 |
| Angka Sisa | Silkscreen | 22px (`--t-lg`) | 700 |
| Label nota, nomor langkah | Silkscreen | 15 sampai 18px | 700 |
| Judul halaman | Plus Jakarta Sans | 22 sampai 28px (`--t-lg`, `--t-xl`) | 700 |
| Judul bagian | Plus Jakarta Sans | 18px (`--t-md`) | 700 |
| Nominal di kolom isian | Plus Jakarta Sans | 28px (`--t-xl`) | 700 |
| Teks biasa, tombol, harga | Plus Jakarta Sans | 16px (`--t-base`) | 400 sampai 700 |
| Keterangan, label | Plus Jakarta Sans | 15px (`--t-sm`) | 400 dan 500 |
| Catatan kecil | Plus Jakarta Sans | 14px (`--t-xs`) | 400 |

- Semua `font-size` di `style.css` memakai token `var(--t-*)`.
- Semua angka rupiah memakai `tabular-nums` supaya kolom harga sejajar.
- Judul memakai `text-wrap: balance` dan paragraf memakai `text-wrap: pretty`, supaya tidak ada satu kata yang tertinggal sendirian di baris terakhir.

### Tanda baca

| Pakai | Bukan | Contoh |
|---|---|---|
| Elipsis `…` (satu karakter) | Tiga titik `...` | Ngitung receh dulu… |
| Kutip lengkung `“ ”` | Kutip lurus `" "` | Kantin “Kansas” belum ada di data |
| Titik tengah `·` sebagai pemisah | Garis miring atau tanda hubung | 3 stan · 12 menu |
| `Rp 15.000` (spasi, titik ribuan) | `Rp15000`, `Rp. 15,000` | Masih kurang Rp 2.000 |

## Ikon

Satu set buatan sendiri di `app/templates/macros/icons.html`: grid 24, garis 1.5, ujung membulat, warna mengikuti teks. Tidak ada emoji di antarmuka.

| Nama | Gambar | Dipakai di |
| --- | --- | --- |
| `food` | Mangkuk nasi mengepul | Makanan berat, mode makan dan minum |
| `beverage` | Gelas es teh dengan sedotan | Minuman |
| `snack` | Gorengan segitiga | Camilan, mode jajan bebas |
| `tumbler` | Botol minum | Mode bawa tumbler |
| `coin` | Koin dengan tanda minus | Uang makan |
| `receipt` | Nota sobek | Hasil |
| `location`, `search`, `sliders`, `star`, `alert`, `check`, `clock`, `arrow-left`, `arrow-right`, `chevron-down`, `x` | Ikon antarmuka | Navigasi dan status |

## Nota: ciri khas antarmuka

Setiap paket hasil ditampilkan sebagai nota kantin: daftar menu dengan harga di kanan, garis putus-putus, Total, lalu **Sisa** yang paling besar dan disorot kuning. Bagian bawah nota bergerigi seperti kertas yang disobek. Bentuk ini hanya dipakai untuk hasil, supaya pengguna langsung mengenali "ini jawabannya".

## Pandu, maskot MakSi

Pandu adalah panda piksel berjaket kuning. Dia selalu lapar dan jago berhitung, dan ekspresinya berubah mengikuti uang yang diketik pengguna. Tugasnya menemani, bukan menghias: setiap kali muncul, Pandu memberi tahu keadaan (sedang menghitung, uang cukup, uang kurang, halaman tidak ada) atau menunjuk ke langkah berikutnya.

### Wujud

- Digambar di grid 34x34: 32 piksel gambar dan 1 piksel tepi. Warnanya dari palet logo: tinta `#141414`, putih, dan kuning `#FFD23F` dengan dua bayangan yang lebih gelap.
- Pipi merah muda hanya muncul saat senang (`kenyang`, `bangga`, `melambai`, `ngemil`).
- Ditampilkan dengan `image-rendering: pixelated`. Jangan menambah bayangan, gradasi, atau garis luar, sama seperti logo.

### Suasana hati

Daftarnya ada di `app/pandu.py` (`MOODS`), yang juga menjadi satu-satunya sumber jumlah frame. Suasana hati dengan lebih dari 1 frame beranimasi lewat sprite sheet.

| Suasana | Frame | Dipakai saat |
| --- | --- | --- |
| `lapar` | 3 | Beranda sebelum uang diisi, tombol Tanya Pandu |
| `semangat` | 2 | Ajakan mulai, halaman Stan sebelum kantin dipilih |
| `menghitung` | 4 | Layar tunggu saat paket sedang dihitung |
| `kenyang` | 1 | Ada paket yang pas di kantong |
| `bangga` | 2 | Ada paket dan sisa uangnya minimal Rp 2.000 |
| `bingung` | 1 | Tidak ada menu yang cocok dengan filter |
| `sedih` | 2 | Uangnya kurang, beserta selisihnya |
| `kaget` | 1 | Nominal di beranda besar sekali, cukup untuk semua kantin |
| `menunjuk` | 1 | Menunjuk daftar stan atau peta kantin |
| `melambai` | 2 | Halaman Tentang dan kartu tim |
| `ngemil` | 2 | Halaman Tentang |
| `pusing` | 4 | Halaman galat 400 dan 500 |
| `tidur` | 4 | Halaman galat 404 dan 405 |
| `makan` | 3 | Halaman Tentang (makan dengan sumpit) |
| `joget` | 4 | Panggung Pandu (easter egg Rp 5.000), halaman Tentang |
| `nyanyi` | 2 | Panggung Pandu, halaman Tentang |

Suasana hati di halaman hasil dipilih oleh `result_mood()` di `app/pandu.py`, bukan di template.

### Cara memakai

- Selalu lewat macro `pandu(mood, size, say, cls)` di `app/templates/macros/pandu.html`. Jangan menaruh `<img>` Pandu langsung.
- Ukuran yang dipakai: 48 (kartu tim), 56 (kepala halaman), 72 (ilustrasi bagian), 80 (beranda), 96 (bawaan), 112 (layar tunggu), 168 (halaman Tentang). Pilih salah satunya supaya ukuran Pandu konsisten.
- Paling banyak satu Pandu yang bicara (`say`) di satu layar.
- Kalau Pandu tidak bicara, macro memberi teks alternatif `Pandu <suasana>`. Kalau bicara, kalimatnya sudah menjadi teks, jadi gambarnya dianggap hiasan.
- Pandu bermata bulat (`lapar`, `makan`) mendapat lapisan mata dari `fx.js`: berkedip setiap 2 sampai 6 detik dan melirik ke arah kursor sejauh 1 piksel.
- Sapaan Pandu di beranda mengikuti jam WIB (`hello_line()` di `app/pandu.py`).
- Saat pengguna memilih mengurangi gerakan (`prefers-reduced-motion`), sprite berhenti di frame pertama dan Pandu tidak melompat saat ditekan. Mata juga tidak berkedip atau melirik.

### Cara Pandu bicara

- Kalimat pendek, satu napas, seperti teman di sebelahmu: "Yah, masih kurang Rp 2.000."
- Selalu memuat angka atau langkah yang berguna. "Coba kurangi syarat menunya" lebih baik daripada "Oops".
- Tanpa tanda seru, sama seperti teks antarmuka lain.
- Pandu menyebut dirinya "Pandu", bukan "aku" atau "saya".

### Berkas

- Gambar: `app/static/brand/pandu/`, berisi `pandu-<suasana>.svg` untuk satu frame dan `pandu-<suasana>-sheet.svg` untuk animasi.
- Gambar tidak diedit dengan tangan. Ubah `scripts/build_pandu.py`, lalu jalankan `python scripts/build_pandu.py`.
- `python scripts/build_pandu.py --check` memastikan berkas di repo sama dengan hasil skrip. `--dump <suasana>` mencetak grid-nya sebagai teks.

## Gaya bahasa

MakSi memakai dua nada:

| Di mana | Nada | Contoh |
|---|---|---|
| Aplikasi dan kalimat Pandu | Obrolan kampus yang hangat | "Uangmu cukup buat ini", "Pandu cariin ya" |
| Dokumen (.md) | Bahasa Indonesia baku yang ringan | "Data kantin diubah lewat dashboard admin" |

Aturan untuk keduanya:

- Bahasa sehari-hari anak kampus, tetap sopan: "Makan siang pas di kantong".
- Tidak ada istilah teknis di layar. Tulis "gabungan menu" dan "paling mengenyangkan", bukan "knapsack" atau "skor kepuasan". Istilah teknis cukup ada di dokumen untuk tim.
- Tanpa tanda seru, tanpa kata promosi, tanpa titik di akhir judul dan tombol.
- Tombol memakai kata kerja: "Cari makan", "Coba bawa tumbler".
- Pesan galat menyebut cara memperbaikinya: "Isi nominal lebih dari 0, misalnya 15000".
- Judul memakai huruf kapital hanya di awal kalimat dan nama diri: "Cara kerjanya", bukan "Cara Kerjanya".
- Satu istilah untuk satu hal. Pakai "akun", jangan bergantian dengan "login"; pakai "stan", jangan bergantian dengan "merchant"
