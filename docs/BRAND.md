# Panduan brand MakSi

MakSi singkatan dari makan siang. Aplikasinya menjawab satu pertanyaan mahasiswa UI: dengan uang segini, aku bisa makan apa di kantin, dan sisanya berapa.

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

## Gaya bahasa

- Bahasa sehari-hari anak kampus, tetap sopan: "Makan siang pas di kantong".
- Tidak ada istilah teknis di layar. Tulis "gabungan menu" dan "paling mengenyangkan", bukan "knapsack" atau "skor kepuasan". Istilah teknis cukup ada di dokumen untuk tim.
- Tanpa tanda seru, tanpa kata promosi, tanpa titik di akhir judul dan tombol.
- Tombol memakai kata kerja: "Cari makan", "Coba bawa tumbler".
- Pesan galat menyebut cara memperbaikinya: "Isi nominal lebih dari 0, misalnya 15000".
