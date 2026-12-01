# Panduan brand MakSi

MakSi singkatan dari makan siang. Aplikasinya menjawab satu pertanyaan mahasiswa UI: dengan uang segini, aku bisa makan apa di kantin, dan sisanya berapa.

![Logo MakSi di atas kuning](../app/static/brand/png/maksi-logo-on-yellow.png)

## Logo: koin yang tergigit

| Bagian | Bentuk | Makna |
| --- | --- | --- |
| Koin kuning | Lingkaran penuh dengan cincin di dalamnya | Uang saku. Cincin dalam seperti cetakan di koin rupiah |
| Bekas gigitan | Tiga lengkung di kanan atas | Uang yang "dimakan": MakSi mengubah nominal menjadi makanan |
| Garis tengah | Satu garis mendatar | Tanda minus. Harga dikurangi dari uangmu, dan yang tersisa ditunjukkan di nota sebagai baris **Sisa** |

Gigitan sengaja tidak mengenai cincin dalam: uangmu terpakai, tapi tidak habis tanpa perhitungan.

### Berkas

Semua ada di `app/static/brand/`.

| Berkas | Pakai untuk |
| --- | --- |
| `maksi-mark.svg` | Logo utama, favicon, header aplikasi |
| `maksi-mark-mono-black.svg`, `maksi-mark-mono-white.svg` | Cetak satu warna, latar berwarna, stempel |
| `maksi-app-icon.svg` | Sumber ikon aplikasi di layar HP |
| `maksi-logo-horizontal-light.svg`, `-dark.svg` | Lockup logo dan tulisan. Teksnya memakai fon Plus Jakarta Sans, jadi untuk dokumen di luar web pakai versi PNG |
| `png/maksi-logo-horizontal-light.png`, `-dark.png`, `maksi-logo-on-yellow.png` | Slide, video, README, media sosial (latar transparan kecuali versi kuning) |
| `png/maksi-mark-512.png` | Foto profil, avatar repositori |
| `png/favicon-16.png`, `favicon-32.png`, `apple-touch-icon-180.png`, `icon-192.png`, `icon-512.png` | Favicon dan ikon aplikasi (dipakai `manifest.webmanifest`) |

### Aturan pakai

- Ruang kosong di sekeliling logo minimal setengah lebar koin.
- Ukuran terkecil: 16px untuk ikon saja, 96px lebar untuk lockup dengan tulisan.
- Di latar gelap pakai `maksi-logo-horizontal-dark`. Di latar kuning pakai versi mono hitam.
- Jangan menambah bayangan, gradasi, kilau, atau garis luar. Jangan memutar koin; gigitan selalu di kanan atas.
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

Satu keluarga untuk seluruh app, termasuk tulisan logo: **Plus Jakarta Sans**. Fon ini dirancang di Jakarta dan nyaman dibaca di layar HP.

| Peran | Ukuran (token) | Tebal |
| --- | --- | --- |
| Judul beranda | 36px HP, 48px tablet, 56px desktop (`--t-2xl` sampai `--t-4xl`) | 700 |
| Tulisan logo | 22px (`--t-lg`) | 700 |
| Judul halaman, nominal, Sisa | 22 sampai 28px (`--t-lg`, `--t-xl`) | 600 |
| Judul nota, nama stan | 18px (`--t-md`) | 600 |
| Teks biasa, tombol | 16px (`--t-base`) | 400 dan 500 |
| Keterangan, label | 15px (`--t-sm`) | 400 dan 500 |
| Catatan kecil | 13px (`--t-xs`) | 400 |

- Tidak ada ukuran di luar tujuh token ini; semua `font-size` di `style.css` memakai `var(--t-*)`.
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

- Bahasa sehari-hari anak kampus, tetap sopan: "Uangmu segini, makan di mana?"
- Tanpa tanda seru, tanpa kata promosi, tanpa titik di akhir judul dan tombol.
- Tombol memakai kata kerja: "Cari makan", "Coba bawa tumbler".
- Pesan galat menyebut cara memperbaikinya: "Isi nominal lebih dari 0, misalnya 15000".
