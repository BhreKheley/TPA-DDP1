# Pandu dan MakSi yang Terasa Hidup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the Pandu mascot (13 moods), a Pandu-led guide, a deliberate loader, Maps per canteen, the Kancil rename, honest data dates, and jargon-free landing, Cara Kerja, Tentang, and Tim pages.

**Architecture:** A stdlib Python script renders Pandu once into static pixel SVGs (single frames plus sprite sheets). A Jinja macro places Pandu with a speech bubble, and the server picks the mood from page state, so everything works without JS. `main.js` adds the timed loader, mood swaps on input, the first-visit tour, the "Tanya Pandu" button, and the scroll rail. Data changes are one optional field (`checked_at`) and a display rename. No new dependencies.

**Tech Stack:** Flask, Jinja2, vanilla CSS/JS, pytest. Python 3.10–3.12.

**Spec:** `docs/superpowers/specs/2026-12-08-pandu-dan-maksi-hidup-design.md`

## Global Constraints

- No new dependencies and no build step at runtime. Generated SVGs are committed.
- Every visitor page works with JS disabled. JS only enhances.
- Visitor-facing copy is Indonesian and never contains "knapsack", "skor", "kepuasan", or "algoritma". The admin may keep them.
- `prefers-reduced-motion: reduce` stops every animation: sprites stay on frame 1, no bob, no scroll rail, and the loader waits 600 ms instead of 1.200 ms.
- On a 360×740 phone, the home form stays above the fold.
- Brand: white, yellow `#FFD23F`, black `#141414`, neo-brutal borders and hard shadows. Silkscreen for labels and Pandu bubbles. Plus Jakarta Sans 800 for headings, in Title Case ("Cara Kerja", "Kenapa MakSi", "Tim Kami").
- The canteen ID stays `fasilkom`. The display name is `Kancil (Kantin Pacil) Fasilkom`.
- `checked_at` ships empty for every stall. Never invent dates.
- Commits: Conventional Commits in English, author `Bhre Nabil Faeyza <bhrenabil@gmail.com>`, no Co-Authored-By trailer.
- CI: `pytest` passes, and `flake8 --select=E9,F63,F7,F82` reports 0.

## Review Focus

1. **A malformed `checked_at` reaches the data** (admin JSON import, a hand edit, `"2026-13-40"`, a number). `parse_merchants` rejects it with `DataValidationError`. It must not crash the page. Test in Task 1.
2. **A canteen added from admin has no `CANTEEN_PLACES` entry.** The map still renders, using the `"<canteen_name>, Universitas Indonesia, Depok"` fallback, URL-encoded. Test in Task 4.
3. **The tour target is missing or hidden** (the details panel is collapsed, or JS runs on a page without the form). The tour opens the `<details>` before step 3, and skips any step whose target is absent instead of throwing. Manual check in Task 7.
4. **A visitor presses Back after the loader starts.** The `pageshow` handler hides the loader and clears its timers. A second submit during the delay does not queue a second navigation. Manual check in Task 6.
5. **Old links still say "balgebun"** (`/merchants?canteen=balgebun`, `/?canteen=Balgebun`). They still resolve to the Kancil canteen. Test in Task 1.

---

## File Structure

| File | Responsibility |
| --- | --- |
| `scripts/build_pandu.py` (new) | Pixel model of Pandu (port of the approved mockup) and the SVG writer. Running it rewrites `app/static/brand/pandu/`. |
| `app/static/brand/pandu/*.svg` (generated) | `pandu-<mood>.svg` (1 frame) and `pandu-<mood>-sheet.svg` (n frames side by side) |
| `app/pandu.py` (new) | `MOODS` (name, sheet frame count), `result_mood(result)`, constants. Imported by routes and the app factory. |
| `app/templates/macros/pandu.html` (new) | `pandu(mood, size=96, say=None, cls="")` macro |
| `core/loader.py` | `Merchant.checked_at`, validation, the `balgebun` alias in `canteen_matches` |
| `app/admin.py` | Stamp `checked_at` on save, toggle, and restock |
| `app/routes.py` | `CANTEEN_PLACES`, `maps_urls()`, `checked_at` in summaries, mood context |
| `app/__init__.py` | Error pages pass `mood` |
| templates `base`, `index`, `results`, `merchants`, `about`, `error` | Pandu placements, map block, new sections |
| `app/static/css/style.css` | `.pandu*`, `.tour*`, `.maps-*`, `.scroll-rail`, heading type |
| `app/static/js/main.js` | Loader timing, input moods, tour, Tanya Pandu, result hint, scroll rail |
| `data/merchants.json`, `README.md`, `docs/ARCHITECTURE_AND_WORKFLOW.md`, `tests/test_loader.py` | Rename and docs |

---

### Task 1: Kancil rename, `balgebun` alias, and `checked_at`

**Files:**
- Modify: `data/merchants.json` (the `fasilkom` stall: `canteen_name`, the stall `description`, and the item description that says "Balgebun")
- Modify: `core/loader.py` (`Merchant`, `parse_merchants`, `canteen_matches`)
- Modify: `app/admin.py` (`merchant`, `toggle_item`, `restock_merchant`)
- Modify: `app/routes.py:44` (`CANTEEN_NOTES["fasilkom"]`)
- Modify: `tests/test_loader.py:44` (expected canteen set: replace `"Balgebun"` with `"Kancil"`)
- Test: `tests/test_loader.py`, `tests/test_admin.py`

**Interfaces:**
- Produces: `Merchant.checked_at: Optional[str] = None` (ISO `YYYY-MM-DD`). `canteen_matches(query, canteen_name)` treats `"balgebun"` as matching any name containing "fasilkom".
- Produces: the admin stamps `merchant_dict["checked_at"] = date.today().isoformat()` in the form save, the toggle (on the toggled item's stall), and the restock. Restore leaves the dates untouched.

- [ ] **Step 1: Write failing tests**

```python
# tests/test_loader.py
def test_checked_at_optional_and_validated(sample_merchant_dict):
    m = dict(sample_merchant_dict, checked_at="2026-12-08")
    assert parse_merchants([m])[0].checked_at == "2026-12-08"
    assert parse_merchants([sample_merchant_dict])[0].checked_at is None
    for bad in ["2026-13-40", "kemarin", 20261208]:
        with pytest.raises(DataValidationError):
            parse_merchants([dict(sample_merchant_dict, checked_at=bad)])

def test_balgebun_alias_matches_kancil():
    assert canteen_matches("balgebun", "Kancil (Kantin Pacil) Fasilkom")
    assert canteen_matches("kancil", "Kancil (Kantin Pacil) Fasilkom")
    assert not canteen_matches("balgebun", "Kansas (Kantin Sastra)")

def test_real_data_has_no_balgebun_and_no_dates():
    raw = json.loads(Path("data/merchants.json").read_text(encoding="utf-8"))
    assert "Balgebun" not in json.dumps(raw)
    assert all("checked_at" not in m for m in raw)
```

If `tests/test_loader.py` has no single-merchant fixture, build the dict inline from the first entry of the existing sample fixture.

```python
# tests/test_admin.py  (use the existing logged-in client fixture)
def test_toggle_stamps_checked_at(admin_client, store):
    # toggle one item, then the stall's checked_at == date.today().isoformat()
def test_restore_keeps_old_dates(admin_client, store):
    # save version without checked_at, toggle (stamps), restore v1 -> no checked_at
```

- [ ] **Step 2: Run them, expect FAIL**

Run: `pytest tests/test_loader.py tests/test_admin.py -q`
Expected: the new tests fail (`checked_at` is unknown, and the alias does not match).

- [ ] **Step 3: Implement**

- `Merchant`: add `checked_at: Optional[str] = None`.
- `parse_merchants`: if the key is present and not `None`, it must be a `str` that `date.fromisoformat` accepts. Otherwise raise `DataValidationError(f"Merchant '{m_name}' has invalid 'checked_at'")`.
- `canteen_matches`: before the regexes, `if q == "balgebun": q = "fasilkom"` (comment: `# nama lama kantin Fasilkom`).
- Admin: a helper `_stamp(merchant_dict)` sets today's ISO date, called inside each `change()`.
- Data: set `canteen_name` to `Kancil (Kantin Pacil) Fasilkom`. Reword both descriptions to say "Kancil" instead of "Balik Gedung Bundar (Balgebun)". Set `CANTEEN_NOTES["fasilkom"]` to `"Kancil (Kantin Pacil), tempat makan harian anak Fasilkom UI."` (do not invent what "Pacil" stands for).

- [ ] **Step 4: Run the whole suite, expect PASS**

Run: `pytest -q`
Expected: all tests pass. Fix any other test that asserted "Balgebun".

- [ ] **Step 5: Commit**

```bash
git add core/loader.py app/admin.py app/routes.py data/merchants.json tests/
git commit -m "feat(data): rename Balgebun to Kancil and add optional checked_at dates"
```

---

### Task 2: Pandu assets and macro

**Files:**
- Create: `scripts/build_pandu.py`
- Create: `app/static/brand/pandu/` (generated SVGs)
- Create: `app/pandu.py`
- Create: `app/templates/macros/pandu.html`
- Modify: `app/static/css/style.css` (append a `/* Pandu */` block)
- Test: `tests/test_pandu.py` (new)

**Interfaces:**
- Produces (`app/pandu.py`):
  - `MOODS: dict[str, int]` maps the mood to its frame count. Use exactly `{"lapar":3,"semangat":2,"menghitung":4,"kenyang":1,"bangga":2,"bingung":1,"sedih":2,"kaget":1,"menunjuk":1,"melambai":2,"ngemil":2,"pusing":4,"tidur":4}`.
  - `PANDU_DIR = "brand/pandu"`.
- Produces (macro): `pandu(mood, size=96, say=None, cls="")` renders
  `<figure class="pandu pandu--{mood} {cls}" style="--pandu-size:{size}px;--frames:{n}">` containing a `<span class="pandu-sprite" style="background-image:url(sheet)">` (or an `<img>` of the single frame when `n == 1`), then `<figcaption class="pandu-say">{say}</figcaption>` when `say` is set. The image has `alt=""` when `say` is set, and `alt="Pandu {mood}"` otherwise. For the sprite span, use `role="img"` plus `aria-label` in that case.
- The app factory registers `MOODS` as a Jinja global `PANDU_MOODS`.

- [ ] **Step 1: Write failing tests**

```python
# tests/test_pandu.py
import subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
from app.pandu import MOODS

def test_build_script_self_check_passes():
    r = subprocess.run([sys.executable, "scripts/build_pandu.py", "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr

def test_every_mood_has_frame_and_sheet():
    d = Path("app/static/brand/pandu")
    for mood, n in MOODS.items():
        one = ET.parse(d / f"pandu-{mood}.svg").getroot()
        assert one.get("viewBox") == "0 0 34 34"
        if n > 1:
            sheet = ET.parse(d / f"pandu-{mood}-sheet.svg").getroot()
            assert sheet.get("viewBox") == f"0 0 {34 * n} 34"

def test_macro_renders_bubble(client):  # any page using the macro, after Task 3
    ...
```

The third test is added in Task 3. Leave it out here.

- [ ] **Step 2: Run, expect FAIL** (`ModuleNotFoundError: app.pandu`)

Run: `pytest tests/test_pandu.py -q`

- [ ] **Step 3: Implement `scripts/build_pandu.py`**

- Port `build(mood, t)` and its helpers (`ell`, `paint`, `px`, `get`, `Rm`, `blob`, the per-mood pose, eyes, mouth, and prop tables) from the approved mockup. The mockup is copied into the repo as `docs/superpowers/specs/pandu32-mockup.js`; copy it from `C:\Users\sriha\AppData\Local\Temp\claude\f2620e2097550e52\21fe5f15-1081-4e6c-b63b-36f02b18a1b9\scratchpad\pandu32.js` as part of this step. Keep the same 34×34 grid (32 art + 1 px margin) and the same palette hex values.
- Frame `t` values per mood, so each sheet frame hits a distinct state:

| Mood | t values |
| --- | --- |
| lapar | `[0,3,6]` |
| semangat | `[0,3]` |
| menghitung | `[0,2,4,6]` |
| bangga | `[0,4]` |
| sedih | `[0,4]` |
| melambai | `[0,3]` |
| ngemil | `[0,2]` |
| pusing | `[0,3,6,9]` |
| tidur | `[0,4,8,12]` |
| all others | `[0]` |

- Writer: for each grid row, merge consecutive same-color cells into one `<rect x y width height=1 fill>`. Emit `<svg xmlns viewBox="0 0 W 34" shape-rendering="crispEdges">`. The sheet places frame `i` at x offset `34*i`.
- Fix the two rough spots the spec names: the paws in the Kenyang (`belly`) and Ngemil (`bowl`) poses. Paws must not merge into a blob with the arm outline. Shift them 1 px down and inward until a 1 px yellow gap shows. Check at 8× in the browser.
- `--check`: build every mood in memory, assert each grid is 34×34 and that every frame has non-transparent pixels, then exit 0. With no flag, write the files.
- `app/pandu.py`: `MOODS` and `PANDU_DIR` as above. `scripts/build_pandu.py` imports `MOODS` from it so the counts never drift.

- [ ] **Step 4: Generate and add the CSS**

Run: `python scripts/build_pandu.py`

CSS (`/* Pandu */`):
- `.pandu{width:var(--pandu-size);margin:0;display:flex;flex-direction:column;align-items:center;gap:8px}`
- `.pandu-sprite{display:block;width:var(--pandu-size);aspect-ratio:1;background-size:calc(var(--pandu-size)*var(--frames)) 100%;image-rendering:pixelated}`
- `@media (prefers-reduced-motion:no-preference){.pandu-sprite{animation:pandu-frames calc(var(--frames)*.36s) steps(var(--frames)) infinite}.pandu{animation:pandu-bob .9s steps(2) infinite}}`
- `@keyframes pandu-frames{to{background-position-x:calc(var(--pandu-size)*var(--frames)*-1)}}`
- `@keyframes pandu-bob{50%{transform:translateY(-2px)}}`
- `.pandu--tidur` gets no bob.
- `.pandu-say`: Silkscreen 13px, white card, 2px ink border, `--hard-sm` shadow, a small tail via `::before`.

- [ ] **Step 5: Run tests, expect PASS**

Run: `pytest tests/test_pandu.py -q`

- [ ] **Step 6: Commit**

```bash
git add scripts/build_pandu.py app/pandu.py app/static/brand/pandu app/templates/macros/pandu.html app/static/css/style.css app/__init__.py tests/test_pandu.py docs/superpowers/specs/pandu32-mockup.js
git commit -m "feat(brand): add the Pandu pixel mascot with 13 moods"
```

---

### Task 3: Moods wired to page state

**Files:**
- Modify: `app/pandu.py` (add `result_mood`)
- Modify: `app/routes.py` (`recommend` passes `pandu_mood`, `pandu_say`)
- Modify: `app/__init__.py` (error handlers pass `mood`)
- Modify: `app/templates/results.html`, `error.html`, `index.html` (hero)
- Test: `tests/test_pandu.py`, `tests/test_app.py`

**Interfaces:**
- Consumes: `pandu()` macro, `MOODS`.
- Produces: `BANGGA_MIN_LEFT = 2_000` and `result_mood(result: RecommendationResult) -> tuple[str, str]`, which returns `(mood, say)`:
  - `SUCCESS`: if the top package leaves at least `BANGGA_MIN_LEFT`, return `("bangga", f"Hemat! Masih sisa {rupiah(left)} buat jajan.")`. Otherwise return `("kenyang", "Ketemu! Paket ini pas di kantong.")`.
  - `INSUFFICIENT_BUDGET`: `("sedih", f"Yah, masih kurang {rupiah(deficit)}.")`
  - `NO_MATCHING_ITEMS`: `("bingung", "Nggak ada menu yang cocok. Coba hapus filter?")`
  - The missing-budget state: `("lapar", "Isi uang makanmu dulu ya.")`
  - Reuse the existing rupiah formatter from `app/__init__.py`. Import it, don't duplicate it.
- Error mapping: 404 and 405 use `tidur` with "Zzz... halaman ini nggak ada."; 400 and 500 use `pusing` with "Aduh, ada yang error. Coba lagi sebentar ya." API JSON responses are unchanged.
- Home hero: `pandu("lapar", 120, "Laper nih. Uang makanmu hari ini berapa?", "hero-pandu")`. On phones under 600 px, use `--pandu-size:64px` and hide the bubble (`.hero-pandu .pandu-say{display:none}` under 600 px) to keep the form above the fold.

- [ ] **Step 1: Write failing tests**

```python
def test_result_mood_branches(make_result):
    assert result_mood(make_result("SUCCESS", left=3000))[0] == "bangga"
    assert "Rp 3.000" in result_mood(make_result("SUCCESS", left=3000))[1]
    assert result_mood(make_result("SUCCESS", left=1999))[0] == "kenyang"
    assert result_mood(make_result("INSUFFICIENT_BUDGET", deficit=2000))[0] == "sedih"
    assert result_mood(make_result("NO_MATCHING_ITEMS"))[0] == "bingung"

def test_404_shows_sleeping_pandu(client):
    r = client.get("/nope"); assert r.status_code == 404
    assert b"pandu--tidur" in r.data

def test_api_404_still_json(client):
    assert client.get("/api/nope").is_json

def test_results_insufficient_shows_sedih(client):
    assert b"pandu--sedih" in client.get("/recommend?budget=1000").data

def test_home_has_lapar_pandu(client):
    assert b"pandu--lapar" in client.get("/").data
```

`make_result` is a small local helper that builds a `RecommendationResult` and a `MealCombination` with the given `budget_remaining` and `deficit`. Read their constructors in `core/budget.py`. Confirm `/recommend?budget=1000` yields `INSUFFICIENT_BUDGET` with the fixture data. If not, use the lowest budget that does.

- [ ] **Step 2: Run, expect FAIL**

Run: `pytest tests/test_pandu.py tests/test_app.py -q`

- [ ] **Step 3: Implement as specified in Interfaces.** Place Pandu beside the page title in `results.html` (state blocks at lines 68, 91, 116, 136) and in `error.html` in place of the alert icon.

- [ ] **Step 4: Run the full suite, expect PASS** (`pytest -q`)

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(web): show Pandu's mood on results, errors, and home"
```

---

### Task 4: Maps per canteen and "dicek tim" dates

**Files:**
- Modify: `app/routes.py` (`CANTEEN_PLACES`, `maps_urls`, `_build_canteen_summaries`, `merchants_catalog`)
- Modify: `app/templates/merchants.html`, `index.html` (canteen cards)
- Modify: `app/static/css/style.css` (`.maps-*`)
- Test: `tests/test_app.py`

**Interfaces:**
- Produces: `CANTEEN_PLACES: Dict[str, str]`, one place string per canteen ID (`dallas`, `kansas`, `takor`, `texas`, `fasilkom`, `pusgiwa`), for example `"Kantin Fasilkom UI, Depok"`. Verify each in Google Maps (the spec leaves the text to the builder).
- Produces: `maps_urls(canteen_id: str, canteen_name: str) -> Dict[str, str]`, which returns `{"embed": "https://maps.google.com/maps?q=<q>&z=17&output=embed", "route": "https://www.google.com/maps/dir/?api=1&destination=<q>", "open": "https://www.google.com/maps/search/?api=1&query=<q>"}`, with `q = quote_plus(place)`. The place comes from `CANTEEN_PLACES` or `f"{canteen_name}, Universitas Indonesia, Depok"`.
- Summaries gain `"checked_at"` (the max over the canteen's stalls, or `None`) and `"maps"` (the `maps_urls` dict).
- `merchants_catalog` passes `active_summary` (the summary dict of the active canteen, or `None`).
- Map block, shown only when `active_summary`: name, note, `{% if checked_at %}Dicek tim {{ checked_at | tanggal }}{% endif %}`, an `<iframe src=embed title="Peta {name}" loading="lazy" referrerpolicy="no-referrer-when-downgrade">` at 240 px tall, a primary button **Rute** (`target="_blank" rel="noopener"`), and `pandu("menunjuk", 96, "Kantinnya di sini. Tekan Rute buat jalan ke sana.")`.
- Add a `tanggal` Jinja filter for Indonesian dates ("8 Des 2026") in `app/__init__.py`.
- Merchant cards in the "Semua" tab and the home canteen cards get a small "Buka di Maps" link (`open` URL, new tab). The stall star gets `aria-label` "Nilai dari tim {rating} dari 5" and a visible `title`.

- [ ] **Step 1: Write failing tests**

```python
def test_kancil_page_has_map_and_route(client):
    html = client.get("/merchants?canteen=fasilkom").get_data(as_text=True)
    assert "Kancil (Kantin Pacil) Fasilkom" in html
    assert "output=embed" in html and "maps/dir/?api=1&amp;destination=" in html
    assert "pandu--menunjuk" in html

def test_maps_urls_fallback_encodes_name():
    u = maps_urls("baru", "Kantin Baru & Jaya")
    assert "Kantin+Baru+%26+Jaya%2C+Universitas+Indonesia%2C+Depok" in u["route"]

def test_no_checked_text_when_dates_empty(client):
    assert "Dicek tim" not in client.get("/merchants?canteen=fasilkom").get_data(as_text=True)

def test_checked_text_when_dated(client_with_dated_data):
    assert "Dicek tim 8 Des 2026" in client_with_dated_data.get("/merchants?canteen=fasilkom").get_data(as_text=True)

def test_all_tab_has_no_iframe(client):
    assert "<iframe" not in client.get("/merchants").get_data(as_text=True)
```

`client_with_dated_data` builds the app with a temp JSON copy whose `fasilkom` stall has `"checked_at": "2026-12-08"`. Follow the pattern `tests/conftest.py` uses for `DATA_PATH`.

- [ ] **Step 2: Run, expect FAIL.** Run: `pytest tests/test_app.py -q`
- [ ] **Step 3: Implement per Interfaces.**
- [ ] **Step 4: Run `pytest -q`, expect PASS.**
- [ ] **Step 5: Commit** `feat(web): add map preview, route button, and check dates per canteen`

---

### Task 5: Landing, Cara Kerja, Tentang, Tim, and type

**Files:**
- Modify: `app/templates/index.html` (sections after the hero), `about.html` (rewrite), `base.html` (footer link text only)
- Modify: `app/static/css/style.css` (`.section-title`, `.page-title`, `.howto-*`, `.why-*`, `.flow-*`, `.team-photo`)
- Create (only if the user supplied photos): `app/static/img/team/<slug>.webp`
- Modify: `app/routes.py` (`TEAM` list passed to `about`)
- Test: `tests/test_app.py`

**Interfaces:**
- Produces: `TEAM: List[Dict[str, str]]` in `routes.py`, with keys `name`, `role`, `line`, `npm`, `photo` (a static path or `""`). Roles in plain words: Bhre Nabil Faeyza, "Logika hitung dan pengujian"; Naisya Alikha Putri, "Data kantin dan alur layar"; Johannes Praba Aji, "Tampilan web dan rilis". NPMs come from the current `about.html`, in the same order. `photo` is set only for files that exist in `app/static/img/team/`.
- Home, after the hero:
  - **Cara Kerja**: 4 cards. The number goes in Silkscreen, with a Pandu at 72 px in the mood shown. Titles and lines:
    1. "Ketik uang makan" (semangat)
    2. "Pilih cara makan" (lapar)
    3. "Pandu menghitung" (menghitung)
    4. "Jalan ke kantin" (menunjuk)
    
    Each card has one plain line. Then the link "Lihat cara kerja lengkap", which goes to `/about#cara-kerja`.
  - **Kenapa MakSi**: 3 points, each one sentence. "Harga dicatat langsung dari kantin", "Satu paket, satu kantin", "Tanpa daftar, tanpa login".
  - **Kantin di MakSi**: the existing section, with the Task 4 links.
- `/about`, in this order, with these headings:
  1. "Kenapa MakSi Ada"
  2. "Cara Kerja" (`id="cara-kerja"`): a 5-step horizontal flow (vertical under 720 px) built from `<ol class="flow">`, with CSS arrows between steps. Copy exactly as the spec §5.5 lists it. The existing real example receipt sits beside it.
  3. "Dari Mana Datanya": the team writes down prices and rates portions at the canteen, and the date shows on each canteen once checked. Stock can run out, so check at the stall.
  4. "Tim Kami" (`id="tim"`): cards with a photo (`<img class="team-photo" width=160 height=160 loading="lazy" alt="Foto {name}">`) or initials, plus name, role, line, and NPM. Then `pandu("melambai", 96, "Halo! Ini tim di balik MakSi.")`.
  5. A closing CTA, "Coba cari makan", with `pandu("ngemil", 96, "Yuk cari makan.")`.
- Type: `.page-title` and `.section-title` use Plus Jakarta Sans 800, `letter-spacing:-0.02em`. Bump each one step on the `--t-*` scale. Check that the home hero and form still fit 360×740.

- [ ] **Step 1: Write failing tests**

```python
JARGON = ["knapsack", "skor", "kepuasan", "algoritma", "dynamic programming"]

@pytest.mark.parametrize("path", ["/", "/about", "/merchants", "/recommend?budget=15000"])
def test_no_jargon_for_visitors(client, path):
    html = client.get(path).get_data(as_text=True).lower()
    assert not [w for w in JARGON if w in html]

def test_about_sections_and_team(client):
    html = client.get("/about").get_data(as_text=True)
    for h in ["Kenapa MakSi Ada", "Cara Kerja", "Dari Mana Datanya", "Tim Kami"]:
        assert h in html
    for n in ["Bhre Nabil Faeyza", "Naisya Alikha Putri", "Johannes Praba Aji"]:
        assert n in html
    assert "pandu--melambai" in html

def test_home_has_howto_and_why(client):
    html = client.get("/").get_data(as_text=True)
    assert "Cara Kerja" in html and "Kenapa MakSi" in html
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** Keep `test_about_page_shows_a_real_example_receipt` passing.
- [ ] **Step 4: Run `pytest -q`, expect PASS.**
- [ ] **Step 5: Commit** `feat(web): rewrite About as Cara Kerja and Tim, add home sections`

---

### Task 6: Deliberate loader with Pandu, and input moods

**Files:**
- Modify: `app/templates/base.html:32-37` (loader markup)
- Modify: `app/static/js/main.js` (`showLoader`, submit and link handlers, budget input)
- Modify: `app/static/css/style.css` (loader block)

**Interfaces:**
- Loader markup: `pandu("menghitung", 112)`, title "Pandu lagi ngitung", `#maksi-loader-line` (rotating copy), `#maksi-loader-sub` (existing "Rp X · mode"), and `.maksi-loader-bar > span` (fill animated by CSS over the delay).
- JS constants: `LOADER_MS = 1200`, `LOADER_MS_REDUCED = 600`, `LINE_MS = 400`, `KAGET_MIN = 50000`.
- Lines, in order: "Ngitung receh dulu...", then "Ngintip menu {kantin}..." (the selected canteen's name, or "semua kantin"), then "Nyari yang paling kenyang...".
- Flow: on a submit or `/recommend` link click that passes client validation, `preventDefault`. Set `busy = true` (ignore further submits). Show the loader immediately (remove the old 250 ms reveal), start the lines and the bar, then after the delay call `form.submit()` (native, bypassing the handler) or `location.assign(href)`. `pageshow` resets `busy`, clears both timers, and hides the loader.
- Home budget input: while the parsed amount is valid, swap the hero Pandu to `semangat`, or to `kaget` when ≥ `KAGET_MIN`, and set the bubble to "Rp X? Siap, Pandu cariin!" or "Wih, sultan! Semua kantin bisa nih.". Revert to `lapar` when the field is empty or invalid. Swap by changing the figure's class and the sprite's `background-image` and `--frames` from `data-` attributes the macro emits (`data-sheet-<mood>` for these three moods only).

- [ ] **Step 1: Manual test plan (JS, no JS test harness in repo)**

Check in the browser via `.claude/launch.json` config `maksi-admin` (port 5002):
1. Submit 15000 on the home page. The loader shows at once, three lines rotate, and results load at about 1.2 s.
2. Click a quick amount, then Back. The loader is hidden, and submitting again works.
3. Double-click submit. Only one navigation happens.
4. With DevTools reduced motion on, there is no animation and the delay is about 0.6 s.
5. With JS disabled, the form submits normally.
6. Type 20000 and the hero shows semangat. Type 60000 and it shows kaget. Clear the field and it shows lapar.

- [ ] **Step 2: Implement per Interfaces.**
- [ ] **Step 3: Run the manual plan, and `pytest -q`** (the server-rendered loader must not break tests).
- [ ] **Step 4: Commit** `feat(web): make the loader a deliberate Pandu moment and react to typed amounts`

---

### Task 7: Pandu's guide (first-visit tour, Tanya Pandu, first result hint)

**Files:**
- Modify: `app/templates/base.html` (Tanya Pandu button, and the tour dialog template in `<template id="tour-tpl">`)
- Modify: `app/templates/index.html` (`data-tour="1".."4"` on the four targets)
- Modify: `app/static/js/main.js`, `app/static/css/style.css` (`.tour*`, `.ask-pandu`, `.hint*`)

**Interfaces:**
- Targets and copy (title / line):
  1. `[data-tour="1"]` budget field: "Ketik uang makanmu" / "Boleh 15000, 15.000, atau Rp 15.000."
  2. `[data-tour="2"]` quick amounts and mode: "Pilih cara makan" / "Makan dan minum, bawa tumbler, atau jajan saja."
  3. `[data-tour="3"]` the `<details>` panel: "Atur kantin kalau perlu" / "Pilih kantin terdekat, halal, atau tidak pedas." The tour opens the `<details>` first.
  4. `[data-tour="4"]` submit button: "Tekan Cari makan" / "Pandu langsung hitungin paket yang pas."
- Storage keys: `maksi-tour` = `"done"`, and `maksi-hint-result` = `"done"`. Wrap all storage access in `try/catch` (private mode).
- Auto-start: on `/` only, when `maksi-tour !== "done"`, 600 ms after load, and never while the loader is visible.
- Dialog: `role="dialog" aria-modal="false" aria-labelledby`. Show a Pandu at 64 px (mood `melambai` on step 1, `lapar` on the others), the title, the line, "1/4", and the buttons **Lewati** and **Lanjut** (the last step says **Mulai cari**, which focuses the budget input). Escape counts as Lewati. On finishing, focus returns to the element that had focus before. The target gets `.is-tour-target` (4 px yellow outline, `--hard` shadow, `scroll-margin`). The target is scrolled with `scrollIntoView({block:"center"})`. A step whose target is missing is skipped.
- Desktop (≥ 720 px): the dialog sits below the target, or above it when below would overflow the viewport. Phone: a fixed bottom sheet.
- **Tanya Pandu**: a fixed button, bottom-right, 56 px, with Pandu `lapar` frame 1 and `aria-label="Tanya Pandu"`. Rendered only when JS adds `.has-js` to `<html>`, so there is no dead button without JS. On `/` it restarts the tour. On other pages it opens a one-step dialog with that page's tip:
  - `/recommend`: "Nota paling atas yang paling pas. Sisa uangmu di baris paling bawah."
  - `/merchants`: "Pilih tab kantin buat lihat peta dan rutenya."
  - `/about`: "Mau langsung coba? Tekan Coba cari makan di bawah."
  - Hidden on `/admin`.
- First result hint: on `/recommend` with a `.nota-lead` present and the hint not done, show a small dismissible bubble anchored to `.nota-lead`: "Ini notanya. Totalnya di bawah, sisa uangmu di paling bawah." It has a close button and sets `done`.

- [ ] **Step 1: Write a failing server test** for the markup the JS needs:

```python
def test_home_has_four_tour_targets(client):
    html = client.get("/").get_data(as_text=True)
    assert all(f'data-tour="{i}"' in html for i in "1234")

def test_admin_has_no_ask_pandu(admin_client):
    assert "ask-pandu" not in admin_client.get("/admin").get_data(as_text=True)
```

- [ ] **Step 2: Run, expect FAIL. Implement. Run `pytest -q`, expect PASS.**
- [ ] **Step 3: Manual check (browser, 360 and 1280 px):**
  1. A fresh profile gets the tour, all 4 steps, and the `<details>` opens on step 3.
  2. Reloading does not show the tour again.
  3. Tanya Pandu replays it.
  4. Escape skips it and focus returns.
  5. Tab moves through the dialog buttons.
  6. On `/recommend` the hint appears once.
  7. On `/merchants` Tanya Pandu shows the tip.
  8. With JS off there is no button and no tour, and the page is unchanged.
- [ ] **Step 4: Commit** `feat(web): add Pandu's first-visit tour, Tanya Pandu, and a first-result hint`

---

### Task 8: Scroll rail (desktop)

**Files:**
- Modify: `app/templates/index.html`, `about.html` (`<div class="scroll-rail" aria-hidden="true"><span class="scroll-rail-pandu"></span></div>` at the end of content)
- Modify: `app/static/css/style.css`, `app/static/js/main.js`

**Interfaces:**
- CSS: hidden by default. Under `@media (min-width:960px) and (prefers-reduced-motion:no-preference)` it shows as a fixed 4 px track at `right:16px; top:20vh; height:60vh`. The Pandu head (`pandu-lapar.svg`, 40 px) is positioned by `--p` (0 to 1): `top: calc(var(--p) * (60vh - 40px))`. At `--p ≥ .98` the rail swaps to `pandu-kenyang.svg` via a `.is-end` class.
- JS: a passive `scroll` listener, throttled with `requestAnimationFrame`, sets `--p = scrollY / (scrollHeight - innerHeight)` on the rail. It does nothing if the rail is not displayed.

- [ ] **Step 1: Implement.**
- [ ] **Step 2: Manual check:** at 1280 px, Pandu moves down with the scroll and turns kenyang at the bottom. At 360 px or with reduced motion, there is no rail.
- [ ] **Step 3: Commit** `feat(web): add a Pandu scroll rail on wide screens`

---

### Task 9: Docs and final verification

**Files:**
- Modify: `docs/ARCHITECTURE_AND_WORKFLOW.md`, `README.md`

- [ ] **Step 1: Update the docs** per spec §5.8:
  - §1 user flow: add the tour, the loader, and the map/route nodes.
  - §2 screen map and table: Tentang with Cara Kerja and Tim, Kantin with map.
  - New section "Pandu": the mood-to-state table from spec §5.2.
  - New section "Dari mana data dan seberapa segar": `checked_at`, and the admin stamping rules.
  - §6: a note that renaming in a live Supabase DB is done via `/admin` after release.
  - README: rename Balgebun, and mention `python scripts/build_pandu.py`.
- [ ] **Step 2: Full check:**

Run: `pytest -q` → all pass.
Run: `python -m flake8 . --select=E9,F63,F7,F82 --count` → `0`.
Run: `python scripts/build_pandu.py --check` → exit 0, and `git status` shows no SVG changes (the committed assets match the script).
Browser, 360×740 and 1280: home (form above the fold, Pandu, sections), results (each of the 4 states), `/merchants?canteen=fasilkom` (map, route), `/about` (flow, team, rail), and 404. Repeat once with JS disabled and once with reduced motion.
- [ ] **Step 3: Commit** `docs: describe Pandu, the guide, maps, and data freshness`
