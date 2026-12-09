# Database relasional admin MakSi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ganti penyimpanan JSON berversi dengan tabel relasional (kantin, stan, menu, admin, catatan perubahan, percobaan login), lengkap dengan aktif/nonaktif, akun admin di dashboard, dan batalkan per perubahan.

**Architecture:** `core/db.py` (tanpa Flask) memegang skema SQLAlchemy Core, pengisian data awal, bacaan publik, dan semua operasi tulis bertanda `version` plus catatan `audit_log`. `app/admin.py` (login, akun, riwayat, unduhan) dan `app/admin_data.py` (kantin, stan, menu) hanya memanggil fungsi itu. Situs publik tetap memakai `app.store.latest()` yang mengembalikan stan aktif dalam bentuk JSON lama, jadi `parse_merchants`, cache, dan rute publik tidak berubah.

**Tech Stack:** Flask 3.1, SQLAlchemy 2 Core, psycopg 3 (Postgres/Supabase), sqlite3 (laptop dan test), pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-admin-database-relasional-design.md`

## Global Constraints

- Satu dependensi baru saja: `SQLAlchemy==2.0.*` di `requirements.txt`. Tanpa ORM.
- `core/` tidak boleh mengimpor Flask.
- ID tetap slug teks lama (`dallas`, `m_dallas_01`, `dallas_food_01`); ID baru dibuat dengan `_slug`/`_unique` yang sudah ada.
- `category` hanya `food`, `beverage`, `snack`; `price` bulat > 0; `rating` 0..5; `satisfaction_score` 0..100; `role` hanya `owner`, `editor`.
- Batas login: 5 gagal per nama atau per IP dalam 15 menit menolak percobaan berikutnya. Password minimal 12 huruf.
- Teks UI admin bahasa Indonesia, tanpa kata yang dilarang tes jargon di halaman publik.
- Semua POST admin tetap lewat CSRF di `_guard`; header anti-frame tetap.
- Commit: Conventional Commits bahasa Inggris, penulis "Bhre Nabil Faeyza" <bhrenabil@gmail.com>, tanpa trailer Co-Authored-By.

**Ruling (beda kecil dari spec):** tanpa `DATABASE_URL` aplikasi membaca `data/merchants.json` dan admin mati, di mana pun. Di laptop admin dinyalakan dengan `DATABASE_URL=sqlite:///instance/maksi.db`. Alasan: tes publik dan `DATA_PATH` tetap jalan tanpa diubah; biayanya satu baris di README.

## Review Focus

- Dua admin menyimpan baris yang sama: yang kedua ditolak dengan pesan "sudah diubah admin lain", bukan menimpa.
- Database pernah berisi data_versions dari produksi: data awal diambil dari baris terbaru, bukan dari file repo.
- Owner menonaktifkan atau menurunkan dirinya / owner aktif terakhir: ditolak.
- Akun dinonaktifkan saat sesinya masih terbuka: permintaan berikutnya diarahkan ke login.
- Batalkan perubahan yang barisnya sudah diubah lagi: ditolak, tidak menimpa perubahan terbaru.

---

### Task 1: Skema, data awal, dan bacaan publik

**Files:**
- Create: `core/db.py`, `tests/test_db.py`
- Modify: `core/store.py` (hapus `PostgresStore` dan bagian tulis `FileStore`), `app/__init__.py:95-105`, `requirements.txt`

**Interfaces:**
- Produces: `class SqlStore(url: str, seed_path: Path)` dengan atribut `engine` dan method `latest() -> List[dict]` (stan aktif di kantin aktif, hanya menu aktif, stan tanpa menu aktif dibuang; bentuk dict sama dengan `data/merchants.json` plus `checked_at`, `map_query` kalau ada). Tabel SQLAlchemy `canteens, merchants, items, admins, audit_log, login_attempts` diekspor dari `core/db.py`. `seed(conn, data: List[dict]) -> None` mengubah JSON lama jadi baris.
- `create_app`: `DATABASE_URL` ada → `app.store = SqlStore(url, default_path)`; selain itu `FileStore` baca saja.

- [ ] **Step 1: Write the failing tests** di `tests/test_db.py`:

```python
def test_seed_from_json_gives_the_same_public_data(tmp_path):
    store = SqlStore(f"sqlite:///{tmp_path}/t.db", REAL_DATA)
    assert parse_merchants(store.latest()) == parse_merchants(json.loads(REAL_DATA.read_text("utf-8")))

def test_seed_prefers_latest_data_versions_row(tmp_path):
    # buat tabel data_versions dengan dua baris; baris terbaru punya stan bernama "Dari Produksi"
    ...
    assert any(m["name"] == "Dari Produksi" for m in SqlStore(url, REAL_DATA).latest())

def test_inactive_canteen_hides_its_stalls_and_inactive_item_is_gone(tmp_path):
    # set canteens.is_active=false untuk 'dallas' dan items.is_active=false untuk 'fasilkom' pertama
    assert not any(m["canteen_id"] == "dallas" for m in store.latest())

def test_foreign_keys_restrict_deleting_a_canteen_with_stalls(tmp_path):
    with pytest.raises(IntegrityError): conn.execute(delete(canteens).where(canteens.c.id == "dallas"))
```

- [ ] **Step 2: Run** `python -m pytest tests/test_db.py -q` → FAIL (`core.db` belum ada).
- [ ] **Step 3: Implement.** Kolom persis seperti tabel "Skema" di spec; `dietary_tags` teks JSON; `created_at`/`updated_at`/`at` UTC; `version` mulai 1. SQLite butuh `PRAGMA foreign_keys=ON` lewat event `connect`. Postgres: `create_engine(url, connect_args={"prepare_threshold": None})`, `pool_pre_ping=True`; ubah awalan `postgres://`/`postgresql://` jadi `postgresql+psycopg://`. `create_all` lalu seed dalam satu transaksi kalau `canteens` kosong. Pertahankan `pg_advisory_xact_lock` saat seed di Postgres.
- [ ] **Step 4: Run** `python -m pytest -q` → semua tes publik lulus, tes `test_db.py` lulus (tes admin lama boleh merah sampai Task 4).
- [ ] **Step 5: Commit** `feat(db): relational tables seeded from the current data`

### Task 2: Operasi tulis bertanda versi dan catatan perubahan

**Files:**
- Modify: `core/db.py`
- Test: `tests/test_db.py`

**Interfaces:**
- Produces (semua menerima `conn` dalam transaksi, `user: str`):
  - `class Conflict(Exception)`, `class Blocked(Exception)` (pesan bahasa Indonesia untuk admin).
  - `insert(conn, table, values: dict, user) -> dict` (mengisi `version=1`, waktu, mencatat audit `create`).
  - `update(conn, table, id: str, values: dict, expected_version: int, user, action="update") -> dict` (`UPDATE ... WHERE id=:id AND version=:v`, 0 baris → `Conflict`; `version+1`; audit dengan before/after).
  - `set_active(conn, table, id, active: bool, expected_version, user) -> dict` (memanggil `update`, action `activate`/`deactivate`).
  - `remove(conn, table, id, expected_version, user) -> None` (hanya kalau `is_active` false, selain itu `Blocked`; stan ikut menghapus menunya dengan audit per menu; kantin dengan stan → `Blocked`).
  - `undo(conn, audit_id: int, user) -> None` (kembalikan baris ke `before`; `create` → hapus, `delete` → sisipkan lagi; kalau `version` baris sekarang bukan `after.version` → `Conflict`).
  - `row(conn, table, id) -> Optional[dict]`.

- [ ] **Step 1: Write the failing tests**: `test_update_with_old_version_is_refused` (dua `update` dengan versi 1 → kedua `Conflict`), `test_remove_needs_inactive_first` (`Blocked`), `test_removing_a_stall_removes_its_items_and_logs_each`, `test_undo_restores_before_and_refuses_after_newer_change`, `test_audit_records_who_and_both_sides`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** fungsi di atas di `core/db.py`.
- [ ] **Step 4: Run** `python -m pytest tests/test_db.py -q` → PASS.
- [ ] **Step 5: Commit** `feat(db): versioned writes, soft disable, audited undo`

### Task 3: Akun admin, peran, dan batas login

**Files:**
- Modify: `app/admin.py` (login, `_guard`, logout, akun, ganti password), `core/db.py` (`admins`, `login_attempts` helper)
- Create: `app/templates/admin/accounts.html`, `app/templates/admin/account.html`, `app/templates/admin/password.html`
- Test: `tests/test_admin_accounts.py`

**Interfaces:**
- Produces: `bootstrap_admins(conn, users: Dict[str, str]) -> None` (isi `admins` sebagai owner hanya kalau kosong); `login_blocked(conn, username, ip, now) -> bool`; `record_failed_login(conn, username, ip)`; di Flask `g.admin = {"username", "role"}` diisi `_guard` dari database tiap permintaan (akun nonaktif/tidak ada → `session.clear()` lalu ke login). Dekorator `owner_only`.
- Rute: `GET/POST /admin/accounts` (daftar + tambah), `GET/POST /admin/account/<username>` (peran, aktif, atur ulang password), `GET/POST /admin/password` (ganti password sendiri, wajib password lama).

- [ ] **Step 1: Write the failing tests**: `test_first_login_creates_owner_from_env`, `test_sixth_wrong_password_is_blocked_even_if_right` (5 gagal lalu password benar → 429 dan tidak masuk), `test_editor_cannot_open_accounts` (403), `test_last_owner_cannot_be_demoted_or_disabled`, `test_cannot_change_own_role`, `test_disabled_account_is_logged_out_on_next_request`, `test_password_shorter_than_12_is_refused`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Pembandingan waktu tetap pakai `_DUMMY_HASH`. Catat `last_login_at`. Perubahan akun tercatat di `audit_log` dengan `before`/`after` tanpa `password_hash`. Sidebar: tautan "Akun admin" hanya untuk owner, "Ganti password" untuk semua.
- [ ] **Step 4: Run** `python -m pytest tests/test_admin_accounts.py -q` → PASS.
- [ ] **Step 5: Commit** `feat(admin): admin accounts with roles and login limits`

### Task 4: Halaman kantin, stan, dan menu di atas tabel

**Files:**
- Create: `app/admin_data.py` (rute data, didaftarkan pada `admin_bp`)
- Modify: `app/admin.py` (hapus fungsi data lama: `_save`, `_validate`, `_rev`, `_check_rev`, `_merchant_from_form` versi lama), templat `canteens.html`, `canteen.html`, `merchants.html`, `merchant.html`, `items.html`, `item.html`, `_ui.html`
- Test: `tests/test_admin.py` (tulis ulang untuk perilaku baru; pertahankan tes CSRF, export CSV, tanpa ask-pandu, anti-frame)

**Interfaces:**
- Consumes: Task 2 (`insert`, `update`, `set_active`, `remove`, `Conflict`, `Blocked`), Task 3 (`g.admin`).
- Form mengirim `version` tersembunyi (menggantikan `rev`). `Conflict`/`Blocked`/validasi → 400 dengan pesan di form; sukses → redirect ke daftar dengan flash.
- Rute (semua POST tulis): `/admin/canteen/new`, `/admin/canteen/<id>`, `/admin/canteen/<id>/active`, `/admin/canteen/<id>/delete`; sama untuk `merchant` dan `item` (`/admin/item/<id>`; stan tujuan lewat field `merchant_id`). `toggle` habis/tersedia dan `restock` tetap.
- Form stan hanya isian stan (menu diatur di halaman Menu). Kantin bisa dibuat tanpa stan.
- Daftar: saringan status `active`/`inactive`/`soldout`, tombol Nonaktifkan/Aktifkan; Hapus permanen hanya di baris nonaktif.

- [ ] **Step 1: Write the failing tests**: `test_disabling_a_canteen_hides_it_from_the_public_site`, `test_canteen_can_be_created_without_stalls`, `test_delete_button_only_for_inactive_rows`, `test_stale_form_is_refused` (buka form, ubah lewat form lain, kirim form pertama → 400 "admin lain"), `test_item_moves_between_stalls`, `test_public_map_uses_admin_position`, `test_invalid_price_is_shown_and_nothing_saved`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** Setiap simpan: satu `with store.engine.begin() as conn:` lalu `app.clear_data_cache()`. Validasi isian di Flask (nama wajib, batas 120/1000/200 huruf, angka) sebelum memanggil `core/db.py`; nama kantin unik ditangkap dari `IntegrityError` jadi pesan.
- [ ] **Step 4: Run** `python -m pytest -q` → semua PASS.
- [ ] **Step 5: Commit** `feat(admin): canteen, stall and menu pages on relational tables`

### Task 5: Riwayat, dashboard, unduhan, dokumen

**Files:**
- Modify: `app/admin.py` (`history`, `undo`, `dashboard` aktivitas dari `audit_log`, `export`, `export_csv`), `app/templates/admin/history.html`, `README.md`, `.claude/launch.json` (lokal saja, tidak di-commit)
- Test: `tests/test_admin.py`

**Interfaces:**
- Consumes: Task 2 `undo`, tabel `audit_log`.
- `GET /admin/history?entity=&page=` (20 per halaman), `POST /admin/history/<audit_id>/undo`. Export JSON = `store.latest()`; CSV tambah kolom `is_active` stan dan menu, semua baris termasuk nonaktif.

- [ ] **Step 1: Write the failing tests**: `test_history_lists_changes_and_undo_works`, `test_undo_refused_after_newer_change`, `test_dashboard_activity_counts_audit_rows`, `test_export_json_matches_public_data`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**; README: bagian admin menjelaskan `DATABASE_URL` (Supabase dan `sqlite:///instance/maksi.db` lokal), akun pertama dari `ADMIN_USERS`, peran, nonaktif vs hapus; tambahkan `instance/` ke `.gitignore`.
- [ ] **Step 4: Run** `python -m pytest -q` dan `python -m flake8 . --count --select=E9,F63,F7,F82` → PASS, 0. Cek browser 375/768/1280/1440 di semua halaman admin.
- [ ] **Step 5: Commit** `feat(admin): per-change history with undo, docs`
