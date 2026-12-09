# Desain: database relasional untuk admin MakSi

Status: menunggu persetujuan Bhre. Tanggal: 2026-12-09.

## Kenapa

Sekarang semua data kantin adalah satu JSON per versi (`data_versions.data`). Kantin tidak punya
catatan sendiri (disalin ke setiap stan), tidak ada aktif/nonaktif, dan akun admin hanya bisa diatur
lewat env di Vercel. Tim mau admin yang lebih leluasa: kantin, stan, menu, dan akun admin masing-masing
punya CRUD sendiri, saling terikat, dan bisa dinonaktifkan alih-alih dihapus.

## Tujuan

- Lima tabel relasional dengan foreign key: kantin, stan, menu, admin, catatan perubahan.
- Kantin, stan, dan menu bisa dinonaktifkan; yang nonaktif hilang dari situs publik, datanya tetap ada.
- Hapus permanen hanya untuk data yang sudah nonaktif, dan kantin hanya bisa dihapus kalau tidak punya stan.
- Akun admin dikelola dari dashboard, dengan dua peran.
- Setiap perubahan tercatat per baris (siapa, kapan, sebelum, sesudah) dan bisa dibatalkan per catatan.
- Batas percobaan login, sekarang mungkin karena ada tempat bersama untuk menyimpannya.

## Bukan tujuan

- Situs publik tidak berubah tampilannya; hanya sumber datanya.
- Tidak ada pendaftaran admin dari luar, tidak ada lupa-password lewat email.
- Tidak ada API JSON baru.

## Anti-tujuan (gagal walau jalan)

- Data yang sudah diubah admin di produksi hilang saat pindah ke tabel baru.
- Admin biasa bisa menaikkan perannya sendiri, atau pemilik terakhir bisa terkunci keluar.
- Situs publik mati kalau database sebentar tidak bisa dihubungi (cache lama tetap dipakai, seperti sekarang).

## Pendekatan yang dipertimbangkan

- **A. JSON berversi disusun ulang.** Paling kecil, riwayat gratis, tapi akun admin tetap di env dan
  tidak ada relasi yang dijaga database.
- **B. Tabel relasional (dipilih Bhre).** Relasi dijaga database, akun admin di dashboard, riwayat per
  baris. Kode lebih banyak dan pulihkan-versi diganti batalkan-per-catatan.

## Skema

Semua `id` kantin, stan, dan menu tetap slug teks yang dipakai sekarang (`dallas`, `m_dallas_01`,
`dallas_food_01`), supaya tautan dan data awal tidak berubah. Setiap tabel data punya `version`
(bilangan) untuk mencegah dua admin saling menimpa: simpan hanya berhasil kalau `version` masih sama
dengan saat form dibuka.

```
canteens   id PK, name UNIQUE, faculty, map_query, is_active, version, created_at, updated_at
merchants  id PK, canteen_id FK -> canteens.id (RESTRICT), name, rating 0..5, description,
           checked_at, is_active, version, created_at, updated_at
items      id PK, merchant_id FK -> merchants.id (RESTRICT), name, category IN (food, beverage, snack),
           price > 0, satisfaction_score 0..100, calories NULL, description, dietary_tags (teks JSON),
           is_available, is_active, version, created_at, updated_at
admins     username PK, password_hash, role IN (owner, editor), is_active, created_at, last_login_at
audit_log  id PK, at, username, action, entity, entity_id, before (JSON), after (JSON)
login_attempts  id PK, username, ip, at
```

Aturan yang dijaga:

- Situs publik hanya melihat menu yang aktif, di stan aktif, di kantin aktif. Stan tanpa menu aktif
  tidak tampil.
- Menonaktifkan kantin tidak mengubah stannya; stannya ikut tersembunyi karena kantinnya nonaktif.
  Mengaktifkan lagi langsung memunculkan semuanya.
- "Habis" (`is_available`) tetap terpisah dari "nonaktif" (`is_active`): menu habis masih tampil
  dengan label habis, menu nonaktif tidak tampil.
- Hapus permanen: menu dan stan hanya kalau nonaktif; stan ikut menghapus menunya. Kantin hanya kalau
  nonaktif dan tidak punya stan (RESTRICT).
- Pindah menu ke stan lain dan pindah stan ke kantin lain tetap bisa.

## Akun admin

- `owner`: semua hal, termasuk kelola akun. `editor`: semua data kantin, tidak bisa kelola akun.
- Owner bisa menambah akun (nama, peran, password awal yang dia isi sendiri), mengganti peran,
  menonaktifkan, dan mengatur ulang password. Setiap admin bisa mengganti password sendiri.
- Tidak bisa menonaktifkan atau menurunkan owner aktif terakhir, dan tidak bisa mengubah peran sendiri.
- Akun pertama: kalau tabel `admins` kosong, isi dari env `ADMIN_USERS` sebagai owner. Setelah itu env
  tidak dipakai lagi untuk login.
- Sesi menyimpan nama admin; setiap permintaan memeriksa akunnya masih aktif dan membaca perannya dari
  database, jadi akun yang dinonaktifkan langsung keluar.
- Login: 5 gagal untuk satu nama atau satu IP dalam 15 menit menolak percobaan berikutnya selama 15
  menit. Password minimal 12 huruf.

## Riwayat

`audit_log` mencatat setiap tambah, ubah, aktif/nonaktif, pindah, dan hapus, beserta isi baris sebelum
dan sesudahnya. Halaman Riwayat menampilkannya dengan halaman dan saringan per jenis data. Tombol
"Batalkan" mengembalikan baris ke isi `before`, hanya kalau baris itu belum diubah lagi sesudahnya
(memakai `version`). Tombol pulihkan-seluruh-versi yang lama hilang.

## Penyimpanan dan pindah data

- Pakai SQLAlchemy Core (bukan ORM) supaya SQL yang sama jalan di Postgres (Vercel/Supabase) dan
  SQLite (laptop dan test). Satu dependensi baru: `SQLAlchemy`.
- `DATABASE_URL` diisi: Postgres. Kosong di laptop: SQLite di `instance/maksi.db`. Kosong di Vercel:
  situs publik membaca `data/merchants.json` dan admin mati, seperti sekarang.
- Tabel dibuat otomatis kalau belum ada. Kalau tabel `canteens` kosong, isi dari baris terbaru
  `data_versions` (jadi perubahan admin di produksi ikut pindah), atau dari `data/merchants.json` kalau
  tabel itu tidak ada. Tabel `data_versions` dibiarkan, tidak dihapus.
- Situs publik tetap memakai `parse_merchants` dan cache yang ada: lapisan baru menyusun daftar stan
  aktif dalam bentuk JSON yang sama seperti sekarang, jadi `core/` dan rute publik hampir tidak berubah.
- Unduh JSON tetap ada (untuk memperbarui data di repo), berisi data aktif saja dalam format sekarang.

## Halaman admin (frontend mengikuti)

- Kantin, Stan, Menu: tombol Hapus diganti Nonaktifkan/Aktifkan; Hapus permanen hanya muncul di
  baris nonaktif. Saringan status tambah "Nonaktif".
- Kantin bisa dibuat langsung tanpa stan.
- Halaman baru: Akun admin (owner saja), Ganti password (semua).
- Riwayat: daftar per catatan dengan Batalkan.

## Dibiarkan ke pembangun

- Nama file dan pembagian modul, selama `core/` tetap tanpa Flask.
- Cara menampilkan before/after di Riwayat.
- Detail CSS, selama mengikuti komponen admin yang sudah ada.

## Keputusan yang aku ambil sendiri (cek ya)

- SQLAlchemy Core sebagai satu-satunya dependensi baru.
- SQLite untuk laptop dan test, jadi test tidak butuh Postgres.
- Batas login 5 kali per 15 menit, password minimal 12 huruf.
- Pulihkan-seluruh-versi diganti batalkan-per-catatan.
