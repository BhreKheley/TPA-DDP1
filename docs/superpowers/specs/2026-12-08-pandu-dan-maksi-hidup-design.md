# Rancangan: Pandu dan MakSi yang terasa hidup

Tanggal: 8 Desember 2026. Status: menunggu persetujuan.

## 1. Maksud

MakSi sudah menghitung paket makan dengan benar, tapi terasa datar. Tim ingin pengunjung merasa ada yang menemani dan bekerja untuk mereka, seperti di siinfo.vercel.app. Caranya: maskot dengan ekspresi, layar muat yang sengaja terlihat, gerak kecil, dan panduan.

Pengguna adalah mahasiswa UI yang ingin tahu "uang segini dapat makan apa, di mana". Mereka tidak login dan tidak peduli cara hitungnya. Produk tidak boleh memakai istilah teknis.

## 2. Tujuan, bukan tujuan, dan yang dianggap gagal

**Tujuan**

1. Maskot **Pandu** (panda piksel 32×32 berjakun kuning dengan makara Fasilkom) muncul di setiap keadaan aplikasi, dengan 13 mood.
2. Panduan oleh Pandu: tur empat langkah sekali di kunjungan pertama, ditambah petunjuk sesuai keadaan.
3. Layar muat yang sengaja tampil sekitar 1,2 detik dengan Pandu Menghitung dan kalimat yang berganti.
4. Landing, Cara Kerja, Tentang, dan Tim yang jelas. Kartu tim memakai foto asli.
5. Tiap kantin punya pratinjau Google Maps dan tombol Rute yang membuka aplikasi Maps.
6. "Balgebun" diganti menjadi "Kancil (Kantin Pacil) Fasilkom".
7. Tidak ada istilah teknis (knapsack, skor kepuasan, algoritma) di halaman pengunjung.
8. Data jujur: tampilkan kapan data dicek tim. Jangan menjanjikan stok real-time.
9. Alur pengguna dan arsitektur digambar ulang dengan jelas di `docs/ARCHITECTURE_AND_WORKFLOW.md` dan dalam bentuk sederhana di halaman Cara Kerja.

**Bukan tujuan (sekarang)**

- Tombol "lapor habis" dari pengunjung. Ini tahap berikutnya (pilihan 3 di diskusi).
- Login pengunjung, akun, atau riwayat.
- Buku tamu atau pesan dari pengunjung.
- Mengedit tempat peta dari halaman admin.

**Dianggap gagal walau jalan**

- Formulir di beranda HP turun di bawah layar pertama karena maskot atau hiasan.
- Halaman tidak bisa dipakai tanpa JavaScript.
- Tur muncul lagi setiap kali halaman dibuka, atau tidak bisa dilewati.
- Animasi tetap jalan untuk pengguna yang memilih kurangi gerak (`prefers-reduced-motion`).
- Ada kata "knapsack", "skor", atau "algoritma" yang terlihat pengunjung.

## 3. Batasan

- Flask + Jinja + CSS + `main.js` biasa. Tidak ada dependensi baru, tidak ada build step.
- Semua fitur jalan tanpa JS. JS hanya menambah.
- Gaya MakSi: putih, kuning, hitam, neo-brutal, Silkscreen + Plus Jakarta Sans.
- Hosting Vercel: tidak bisa menulis file saat jalan. Semua aset dibuat saat pengembangan.
- CI: pytest di Python 3.10 sampai 3.12 dan flake8 (gagal hanya untuk E9, F63, F7, F82).
- Commit atas nama Bhre Nabil Faeyza, Conventional Commits berbahasa Inggris, tanpa trailer Co-Authored-By.

## 4. Pendekatan yang dipertimbangkan

| Pendekatan | Untung | Rugi |
| --- | --- | --- |
| **1. Gambar jadi + JS kecil (dipilih)** | Pandu tampil tanpa JS, ringan, tanpa dependensi | Gambar perlu dibuat ulang lewat skrip kalau desain berubah |
| 2. Mesin canvas di browser | Paling fleksibel | JS berat, Pandu hilang tanpa JS |
| 3. Pustaka tur (driver.js, Shepherd) | Tur cepat jadi | Dependensi baru, gaya harus dibongkar |

Tim memilih pendekatan 1.

## 5. Rancangan

### 5.1 Aset Pandu

- Skrip `scripts/build_pandu.py` (Python standar, tanpa dependensi) menyimpan peta piksel dan menulis SVG ke `app/static/brand/pandu/`. Satu file per mood: `pandu-<mood>.svg`, 32×32 unit, satu `<rect>` per baris warna yang sama (digabung supaya file kecil), dengan `shape-rendering="crispEdges"`.
- Mood yang bergerak (lapar, semangat, menghitung, sedih, menunjuk, melambai, ngemil, pusing, tidur) punya **sprite sheet** horizontal 2 sampai 4 frame (`pandu-<mood>-sheet.svg`). CSS menganimasikannya dengan `background-position` dan `steps(n)`.
- Bentuk gambar mengikuti mockup yang disetujui di diskusi (`scratchpad/pandu32.js`): kepala dengan sorotan dan bayangan, tambalan mata yang digambar per piksel, telinga dalam, jakun kuning tiga tingkat warna, kerah kemeja, kancing, saku, manset, makara biru-merah berbingkai, dan bayangan lantai. Tangan di Kenyang dan Ngemil dirapikan per piksel.
- Makro Jinja `pandu(mood, size=96, say=None)` di `app/templates/macros/pandu.html` membuat `<figure class="pandu pandu--<mood>">` berisi gambar dan balon bicara opsional. `alt=""` karena isi balon sudah membawa pesannya. Kalau tanpa balon, `alt="Pandu <mood>"`.
- Tanpa JS dan dengan `prefers-reduced-motion`, sprite tetap di frame pertama.

### 5.2 Peta mood ke keadaan

| Mood | Tempat | Kalimat contoh |
| --- | --- | --- |
| Lapar | Beranda, di samping judul | Laper nih. Uang makanmu hari ini berapa? |
| Semangat | Beranda, saat nominal valid diketik (JS ganti gambar) | Rp 15.000? Siap, Pandu cariin! |
| Kaget | Beranda, saat nominal di atas Rp 50.000 (JS) | Wih, sultan! Semua kantin bisa nih. |
| Menghitung | Layar muat | Ngitung receh dulu... / Ngintip menu {kantin}... / Nyari yang paling kenyang... |
| Kenyang | Hasil, ada paket | Ketemu! Paket ini pas di kantong. |
| Bangga | Hasil, paket hemat dengan sisa ≥ Rp 2.000 | Hemat! Masih sisa Rp X buat jajan. |
| Sedih | Hasil, uang kurang | Yah, masih kurang Rp X. |
| Bingung | Hasil, tidak ada menu yang cocok | Nggak ada menu yang cocok. Coba hapus filter? |
| Menunjuk | Halaman Kantin, di samping peta | Kantinnya di sini. Tekan Rute buat jalan ke sana. |
| Melambai | Halaman Tentang, bagian Tim | Halo! Ini tim di balik MakSi. |
| Ngemil | Halaman Tentang, penutup ("Coba cari makan") | Yuk cari makan. |
| Pusing | Halaman galat 500 dan 400 | Aduh, ada yang error. Coba lagi sebentar ya. |
| Tidur | Halaman galat 404 dan 405 | Zzz... halaman ini nggak ada. |

Ambang Kaget (Rp 50.000) disimpan di `main.js`. Bangga dipilih di server: kalau paket teratas menyisakan ≥ Rp 2.000, Pandu Bangga dengan sisa dari paket itu. Kalau tidak, Pandu Kenyang. Konstantanya di `routes.py`. (Keputusan pembuat.)

### 5.3 Layar muat

- Memakai `#maksi-loader` yang sudah ada. Koin diganti Pandu Menghitung (sprite 4 frame) dan bar isi.
- Saat formulir dikirim atau tautan `/recommend` ditekan, JS mencegah navigasi, menampilkan loader, mengganti kalimat setiap 400 ms, lalu berpindah halaman setelah **1.200 ms**. Kalimat kedua memakai nama kantin terpilih kalau ada.
- `prefers-reduced-motion`: loader tetap tampil, tanpa gerak, dengan jeda 600 ms.
- Tanpa JS: formulir dikirim biasa.
- `pageshow` dari tombol kembali menyembunyikan loader (sudah ada).

### 5.4 Panduan oleh Pandu

**Tur pertama kali (beranda saja)**

- Empat langkah: kolom nominal, nominal cepat dan cara makan, Kantin dan preferensi, tombol Cari makan.
- Tiap langkah: elemen diberi bingkai kuning tebal (kelas `.is-tour-target`, `outline` + `box-shadow` keras). Balon Pandu muncul di dekatnya dengan judul, satu kalimat, penanda "1/4", dan tombol Lewati dan Lanjut. Langkah terakhir: "Mulai cari".
- Muncul otomatis sekali kalau `localStorage['maksi-tour']` belum `done`. Lewati atau selesai menyimpan `done`.
- Tombol "Tanya Pandu" (ikon Pandu kecil, pojok kanan bawah, semua halaman pengunjung) memutar ulang tur di beranda. Di halaman lain, tombol ini membuka petunjuk singkat halaman itu.
- Aksesibilitas: balon `role="dialog"`, `aria-labelledby`, fokus pindah ke tombol Lanjut, Escape = Lewati, fokus kembali ke elemen semula setelah tur. Tidak ada jebakan fokus di halaman.
- Di HP, balon menempel di bawah layar (bottom sheet), elemen digulir ke tengah.
- Tanpa JS: tidak ada tur. Tiga langkah "Cara pakainya" di beranda tetap jadi panduan.

**Petunjuk sesuai keadaan**

- Dirender di server lewat makro `pandu()` sesuai keadaan halaman (tabel 5.2), jadi jalan tanpa JS.
- Hasil pertama kali (`localStorage['maksi-hint-result']`): satu balon kecil di nota pertama, "Ini notanya. Totalnya di bawah, sisa uangmu di paling bawah." Bisa ditutup, tidak muncul lagi.

### 5.5 Halaman

**Beranda (landing)**

1. Hero: judul, satu kalimat, formulir (tetap di layar pertama HP 360×740), Pandu Lapar di samping judul (desktop) atau kecil di atas judul (HP, 64 px).
2. Cara Kerja: empat kartu bernomor (Ketik uang makan, Pilih cara makan, Pandu menghitung, Jalan ke kantin), masing-masing dengan Pandu mood yang cocok, plus tautan "Lihat cara kerja lengkap".
3. Kenapa MakSi: tiga poin (harga dicatat langsung dari kantin, satu paket satu kantin jadi tidak bolak-balik, tanpa daftar dan tanpa login).
4. Kantin di MakSi: kartu per kantin dengan catatan, tanggal "dicek tim", tautan Lihat menu, dan tautan Buka di Maps.

**Tentang (`/about`)** diganti dari teks teknis menjadi:

1. Kenapa MakSi ada.
2. Cara Kerja: alur bergambar lima langkah (diagram HTML/CSS sederhana, bukan gambar): Kamu ketik uang → Pandu menyaring menu yang ada → Pandu mencoba pasangan makanan dan minuman di tiap kantin → Pandu menaruh yang paling kenyang dan paling hemat di atas → Kamu jalan ke kantin. Disertai nota contoh dari data asli (sudah ada).
3. Dari mana datanya: tim mencatat harga dan menilai porsi langsung di kantin, dengan tanggal dicek. Stok bisa habis, jadi cek di stan.
4. Tim: tiga kartu dengan foto, nama, peran dalam bahasa biasa, satu kalimat, dan NPM. Pandu Melambai. Kalau foto seseorang belum ada, kartunya memakai inisial seperti sekarang. Foto hanya dipasang dari file yang diserahkan tim ke `app/static/img/team/`. (Keputusan pembuat.)
5. Penutup dengan tombol Coba cari makan dan Pandu Ngemil.

**Kantin (`/merchants`)**: saat satu kantin dipilih, di atas daftar stan muncul blok kantin berisi nama, catatan, "dicek tim {tanggal}", pratinjau peta (iframe `https://maps.google.com/maps?q=<tempat>&z=17&output=embed`, `loading="lazy"`, `title` jelas, tinggi 240 px), tombol **Rute** (`https://www.google.com/maps/dir/?api=1&destination=<tempat>`, tab baru), dan Pandu Menunjuk. Di tab "Semua", tiap kartu stan punya tautan kecil "Buka di Maps" untuk kantinnya.

**Hasil** dan **galat** memakai mood dari tabel 5.2.

**Penanda gulir**: hanya di desktop (≥ 960 px) di halaman Tentang dan beranda. Pandu mini di rel tipis di tepi kanan bergerak turun mengikuti scroll. Dimatikan untuk reduced motion. Dekoratif (`aria-hidden`).

### 5.6 Data

- `canteen_name` untuk `fasilkom` menjadi `Kancil (Kantin Pacil) Fasilkom`. ID tetap `fasilkom`. Ubah `CANTEEN_NOTES["fasilkom"]`, deskripsi stan yang menyebut Balgebun, `tests/test_loader.py`, README, dan dokumen. `canteen_matches` tetap menerima "balgebun" sebagai alias supaya tautan lama jalan.
- Tempat peta: kamus `CANTEEN_PLACES` di `routes.py`, di sebelah `CANTEEN_NOTES` (nama tempat yang dikenali Google Maps). Kantin baru dari admin memakai `"<canteen_name>, Universitas Indonesia, Depok"`.
- Tanggal dicek: kolom opsional `checked_at` (`YYYY-MM-DD`) per stan, divalidasi di `parse_merchants`. Admin mengisinya otomatis dengan tanggal hari itu setiap kali stan disimpan. Kantin menampilkan tanggal terbaru dari stannya. Kalau kosong, kalimatnya tidak tampil.
- Saat rilis, `checked_at` kosong untuk semua stan (keputusan tim: jangan mengarang tanggal). Kalimat "dicek tim" baru muncul setelah tim mengecek ulang lewat admin.
- `checked_at` diperbarui saat stan disimpan dari formulir, saat menu ditandai habis atau tersedia, dan saat "Tandai semua tersedia". Memulihkan versi lama tetap memakai tanggal di versi itu. (Keputusan pembuat.)
- Data di Supabase: `PostgresStore` hanya menyalin `data/merchants.json` sekali sebagai versi 1. Perubahan nama dan tanggal di file JSON berlaku untuk penyimpanan file dan test. Kalau database live sudah terisi, tim mengganti nama kantin Fasilkom lewat `/admin` (satu stan) setelah rilis. Ini ditulis di catatan rilis. (Keputusan pembuat.)
- `satisfaction_score` dan `rating` tetap dipakai di belakang. Bintang di kartu stan diberi label "Nilai dari tim". Kata "skor" dan "kepuasan" tidak tampil ke pengunjung (admin boleh).

### 5.7 Bahasa dan tipografi

- Tulis ulang `about.html` dan teks di `results.html` yang menyebut cara hitung teknis.
- Judul halaman dan bagian: Plus Jakarta Sans 800, sedikit lebih besar dari sekarang, huruf kapital di awal kata seperti referensi ("Cara Kerja", "Kenapa MakSi", "Tim Kami"). Silkscreen untuk label kecil, nomor langkah, dan balon Pandu.
- Paragraf tetap Plus Jakarta Sans 400/500.

### 5.8 Dokumen

`docs/ARCHITECTURE_AND_WORKFLOW.md`: perbarui alur pengguna (tambah tur, layar muat, peta), peta layar (Tentang baru, Kantin dengan peta), dan tambah bagian "Pandu" (tabel mood ke keadaan) serta "Dari mana data dan seberapa segar".

## 6. Diserahkan ke pembuat

- Detail piksel akhir tiap mood, dengan mockup sebagai acuan.
- Posisi balon tur di desktop (atas atau bawah elemen) sesuai ruang yang tersedia.
- Teks `CANTEEN_PLACES` per kantin. Cek di Google Maps bahwa tiap nama jatuh di titik yang benar.
- Nama file foto tim dan potongannya (persegi, sekitar 320 px, WebP atau JPEG di bawah 60 KB).

## 7. Pengujian

- Test baru: halaman Tentang tidak memuat kata "knapsack" atau "skor". Fasilkom tampil sebagai Kancil. `/merchants?canteen=fasilkom` memuat iframe peta dan tautan rute. Galat 404 memuat Pandu Tidur. Hasil uang kurang memuat Pandu Sedih. `parse_merchants` menerima dan menolak `checked_at`.
- Skrip `build_pandu.py` punya self-check: tiap mood menghasilkan SVG 32×32 yang valid.
- Cek manual di browser 360, 375, dan 1280 px: formulir tetap di layar pertama, tur bisa dilewati dan diulang, loader tampil sekitar 1,2 detik, reduced motion mematikan gerak, dan semua halaman jalan dengan JS dimatikan.
