"""Modul Rute Web & REST API Controller (Flask Web Application)
Smart Meal Finder - DDP1 Gasal 2026/2027 Kelompok 5

Modul ini menghubungkan antarmuka peramban (browser) dan klien API dengan modul logika
inti (core/budget.py). Bertanggung jawab atas:
1. Menerima permintaan HTTP (GET dan POST) dari formulir pencarian mahasiswa.
2. Memvalidasi input nominal Rupiah (menolak nilai negatif, teks non-angka, input kosong).
3. Memanggil fungsi `recommend_meals` untuk mengeksekusi algoritma knapsack DP.
4. Merender halaman web Jinja2 responsif atau menyajikan data JSON untuk REST API.

Kontributor:
- Johannes Praba Aji (NPM: 2606748465) - Pengembang Utama Web App & CI/CD
- Bhre Nabil Faeyza (NPM: 2606887563) - Reviewer PR #3 & Integrasi Logika
- Naisya Alikha Putri (NPM: 2606888276) - Data Kantin 
"""

import os
import re
from urllib.parse import quote_plus
from typing import Any, Dict, List, Optional, Set, Tuple
from flask import (
    Blueprint,
    current_app,
    jsonify,
    render_template,
    request,
)

from core.budget import recommend_meals
from core.loader import OLD_CANTEEN_NAMES, canteen_matches
from .pandu import result_mood

# Inisialisasi Blueprint Flask untuk modularitas rute aplikasi
main_bp = Blueprint("main", __name__)

DIETARY_OPTIONS: List[Dict[str, str]] = [
    {"id": "halal", "label": "Halal"},
    {"id": "vegetarian", "label": "Vegetarian"},
    {"id": "spicy", "label": "Pedas"},
    {"id": "non-spicy", "label": "Tidak Pedas"},
]

CANTEEN_NOTES: Dict[str, str] = {
    "dallas": "Di Bawah Lindungan Allah SWT. Posisinya tepat di bawah musala FMIPA UI.",
    "kansas": "Kantin Sastra dengan atap kerucut khasnya di lingkungan FIB UI.",
    "takor": "Taman Korea di FISIP UI. Area ini dulunya akrab disapa Balsem (Balik Semak).",
    "texas": "Kantin Teknik (Kantek) di FT UI, bersebelahan dengan Jembatan Teksas.",
    "fasilkom": "Kancil (Kantin Pacil), tempat makan harian anak Fasilkom UI.",
    "pusgiwa": "Kantin Pusat Kegiatan Mahasiswa UI, titik kumpul anak UKM dan kepanitiaan.",
}

# Teks pencarian Google Maps per kantin. Kantin tanpa entri di sini (misalnya baru
# ditambah dari admin) memakai nama kantin + "Universitas Indonesia, Depok".
CANTEEN_PLACES: Dict[str, str] = {
    "dallas": "Kantin Dallas FMIPA UI, Depok",
    "kansas": "Kantin Sastra Universitas Indonesia",
    "takor": "Taman Korea FISIP UI, Depok",
    "texas": "Kantin Teknik FT UI, Depok",
    "fasilkom": "Kantin Fasilkom UI, Depok",
    "pusgiwa": "Pusat Kegiatan Mahasiswa (Pusgiwa) Universitas Indonesia",
}


def maps_urls(canteen_id: str, canteen_name: str, map_query: str = "") -> Dict[str, str]:
    """Tautan Google Maps (tanpa API key): peta tersemat, rute, dan buka di Maps.
    map_query (diatur admin: alamat atau "lat,lng") menang atas lokasi bawaan."""
    place = map_query or CANTEEN_PLACES.get(canteen_id) or f"{canteen_name}, Universitas Indonesia, Depok"
    q = quote_plus(place)
    return {
        "embed": f"https://maps.google.com/maps?q={q}&z=17&output=embed",
        "route": f"https://www.google.com/maps/dir/?api=1&destination={q}",
        "open": f"https://www.google.com/maps/search/?api=1&query={q}",
    }


def _extract_canteen_list(merchants) -> List[str]:
    """Mengekstrak daftar nama kantin UI unik dan terurut dari dataset merchant."""
    canteens = sorted(list({m.canteen_name for m in merchants}))
    return canteens


def _build_canteen_summaries(merchants) -> List[Dict[str, Any]]:
    """Menyusun ringkasan data terverifikasi untuk setiap kantin dari dataset aktif."""
    grouped: Dict[str, Dict[str, Any]] = {}
    for m in merchants:
        entry = grouped.setdefault(
            m.canteen_name,
            {
                "canteen_id": m.canteen_id,
                "canteen_name": m.canteen_name,
                "faculty": m.faculty,
                "lore": CANTEEN_NOTES.get(m.canteen_id, f"Kawasan kantin {m.faculty}."),
                "merchant_count": 0,
                "available_count": 0,
                "min_price": None,
                "checked_at": None,
                "maps": maps_urls(m.canteen_id, m.canteen_name, m.map_query),
            },
        )
        entry["merchant_count"] += 1
        if m.checked_at and (entry["checked_at"] is None or m.checked_at > entry["checked_at"]):
            entry["checked_at"] = m.checked_at
        for it in m.items:
            if it.is_available:
                entry["available_count"] += 1
                if entry["min_price"] is None or it.price < entry["min_price"]:
                    entry["min_price"] = it.price
    return [grouped[name] for name in sorted(grouped.keys())]


def _parse_dietary_params(form_or_args) -> Optional[List[str]]:
    """Mengekstrak preferensi diet (halal, pedas, vegetarian) dari query string atau form data."""
    raw_list = form_or_args.getlist("dietary")
    tags: Set[str] = set()

    for item in raw_list:
        if "," in item:
            for part in item.split(","):
                if part.strip():
                    tags.add(part.strip().lower())
        elif item.strip():
            tags.add(item.strip().lower())

    return list(tags) if tags else None


def _resolve_dining_mode(source) -> tuple[bool, bool, str]:
    """Mengonversi parameter `mode` atau flag `require_combo`/`food_only` secara konsisten."""
    raw_mode = source.get("mode", "").strip().lower()
    if raw_mode == "tumbler":
        return False, True, "tumbler"
    if raw_mode == "flexible":
        return False, False, "flexible"
    if raw_mode == "combo":
        return True, False, "combo"

    raw_combo = source.get("require_combo")
    if raw_combo is None:
        raw_combo = source.get("combo")

    food_only = str(source.get("food_only", "off")).lower() in ("true", "1", "on", "yes")
    if food_only:
        return False, True, "tumbler"

    if raw_combo is not None:
        require_combo = str(raw_combo).lower() not in ("false", "0", "off", "no")
    else:
        require_combo = True

    active_mode = "combo" if require_combo else "flexible"
    return require_combo, False, active_mode


def _match_canteen(query: str, merchants) -> List[Any]:
    """Stan di kantin yang dicari. ID kantin yang persis sama menang, supaya "fasilkom"
    tidak ikut menyeret kantin lain yang namanya memuat kata Fasilkom."""
    q = query.strip().lower()
    q = OLD_CANTEEN_NAMES.get(q, q)
    by_id = [m for m in merchants if m.canteen_id.lower() == q]
    return by_id or [m for m in merchants if canteen_matches(q, m.canteen_name) or canteen_matches(q, m.faculty)]


def _recommend(merchants, canteen: Optional[str], **options):
    """recommend_meals dengan kantin dicocokkan seperti di halaman Stan (ID, nama lama, nama, fakultas)."""
    scope = _match_canteen(canteen, merchants) if canteen else merchants
    # Tidak ada stan yang cocok: biarkan recommend_meals yang menjelaskan filternya
    return recommend_meals(merchants_or_items=scope or merchants, canteen_filter=None if scope else canteen, **options)


def _compute_dataset_metrics(merchants) -> Dict[str, int]:
    """Menghitung metrik terverifikasi langsung dari dataset aktif (tanpa angka fiktif)."""
    canteens = {m.canteen_name for m in merchants}
    available_items = sum(1 for m in merchants for it in m.items if it.is_available)
    return {
        "canteen_count": len(canteens),
        "merchant_count": len(merchants),
        "available_item_count": available_items,
    }


MAX_BUDGET = 1_000_000
ABOUT_EXAMPLE_BUDGET = 15_000
_RUPIAH_PATTERN = re.compile(r"^(?:\d+|\d{1,3}(?:[.,]\d{3})+)$")


def parse_budget(raw: Optional[str]) -> Tuple[Optional[int], Optional[str]]:
    """Mengubah teks nominal menjadi rupiah bulat.

    Menerima 15000, 15.000, 15,000, dan Rp 15.000. Titik atau koma hanya boleh
    sebagai pemisah ribuan, jadi 15000.5 tetap ditolak.
    Mengembalikan (nilai, None) jika valid, atau (None, pesan galat) jika tidak.
    """
    text = (raw or "").strip()
    if not text:
        return None, "Uang makan wajib diisi. Ketik angka, misalnya 15000."
    negative = text.startswith("-")
    text = re.sub(r"^-?\s*(rp\.?)?\s*", "", text, flags=re.IGNORECASE).replace(" ", "")
    if not _RUPIAH_PATTERN.match(text):
        return None, "Tulis angkanya saja, misalnya 15000 atau 15.000."
    value = int(re.sub(r"[.,]", "", text))
    if negative and value > 0:
        return None, "Uang makan tidak bisa minus. Isi lebih dari 0, misalnya 15000."
    if value <= 0:
        return None, "Isi lebih dari 0, misalnya 15000."
    if value > MAX_BUDGET:
        return None, "Angkanya terlalu besar. Paling banyak Rp 1.000.000."
    return value, None


def _render_home(merchants, status: int = 200, error: Optional[str] = None, form: Optional[Dict[str, Any]] = None):
    """Merender beranda. Saat input salah, formulir diisi ulang dan galat tampil di bawah kolom."""
    return render_template(
        "index.html",
        canteens=_extract_canteen_list(merchants),
        canteen_summaries=_build_canteen_summaries(merchants),
        metrics=_compute_dataset_metrics(merchants),
        dietary_options=DIETARY_OPTIONS,
        budget_error=error,
        form=form or {},
    ), status


@main_bp.route("/", methods=["GET"])
def index():
    """Beranda: formulir uang makan, cara pakai, dan daftar kantin.

    ?canteen=... dari halaman Kantin mengisi pilihan kantin di formulir.
    """
    merchants = current_app.get_merchants()
    canteen = request.args.get("canteen", "").strip()
    names = _extract_canteen_list(merchants)
    match = canteen if canteen in names else (
        min((m.canteen_name for m in _match_canteen(canteen, merchants)), default="") if canteen else ""
    )
    form = {"canteen": match} if match else {}
    return _render_home(merchants, form=form)


@main_bp.route("/recommend", methods=["GET", "POST"])
def recommend():
    """Memproses nominal dan menampilkan paket, selisih uang, atau galat di beranda."""
    merchants = current_app.get_merchants()
    canteens = _extract_canteen_list(merchants)
    source = request.form if request.method == "POST" else request.args

    raw_budget = source.get("budget")
    if request.method == "GET" and raw_budget is None:
        return _render_home(merchants)

    budget_val, error = parse_budget(raw_budget)
    if error:
        form = {
            "budget": (raw_budget or "").strip()[:20],
            "mode": source.get("mode", "combo"),
            "canteen": source.get("canteen", ""),
            "dietary": _parse_dietary_params(source) or [],
        }
        return _render_home(merchants, status=400, error=error, form=form)

    # 2. Ekstraksi Filter Kantin, Tag Diet, dan Mode Makan
    canteen = source.get("canteen", "").strip() or None
    dietary_tags = _parse_dietary_params(source)
    require_combo, food_only, active_mode = _resolve_dining_mode(source)

    # 3. Panggil Mesin Algoritma Knapsack DP
    result = _recommend(
        merchants,
        canteen,
        budget=budget_val,
        dietary_preferences=dietary_tags,
        require_combo=require_combo,
        food_only=food_only,
    )

    pandu_mood, pandu_say = result_mood(result)
    return render_template(
        "results.html",
        pandu_mood=pandu_mood,
        pandu_say=pandu_say,
        result=result,
        budget=budget_val,
        canteen=canteen or "Semua kantin",
        selected_canteen_raw=canteen or "",
        dietary=dietary_tags or [],
        dietary_options=DIETARY_OPTIONS,
        require_combo=require_combo,
        food_only=food_only,
        active_mode=active_mode,
        deficit=result.deficit,
        cheapest_item_price=result.cheapest_item_price,
        fallback_recommendations=getattr(result, "fallback_recommendations", []),
        canteens=canteens,
    )


@main_bp.route("/merchants", methods=["GET"])
def merchants_catalog():
    """Katalog Stan Kantin: Menampilkan direktori seluruh stan makanan di kantin kampus UI."""
    merchants = current_app.get_merchants()
    canteens = _extract_canteen_list(merchants)
    selected_canteen = request.args.get("canteen", "").strip()

    filtered_merchants = _match_canteen(selected_canteen, merchants) if selected_canteen else merchants

    # Tab yang menyala: kantin yang tersaring, kalau hanya satu (link beranda memakai ID, misalnya texas)
    shown_canteens = {m.canteen_name for m in filtered_merchants}
    active_canteen = shown_canteens.pop() if selected_canteen and len(shown_canteens) == 1 else ""

    active_summary = next(
        (c for c in _build_canteen_summaries(merchants) if c["canteen_name"] == active_canteen),
        None,
    ) if active_canteen else None

    return render_template(
        "merchants.html",
        active_summary=active_summary,
        maps_open={m.canteen_id: maps_urls(m.canteen_id, m.canteen_name, m.map_query)["open"] for m in filtered_merchants},
        merchants=filtered_merchants,
        all_merchants=merchants,
        canteens=canteens,
        selected_canteen=selected_canteen,
        active_canteen=active_canteen,
    )


# Foto tim: taruh bhre/naisya/johannes(.webp/.jpg/.png) di app/static/img/team/. Tanpa file, kartu memakai inisial.
# Tautan yang dikosongkan tidak ditampilkan.
TEAM_NAME = "Tim Seribu Perak"
TEAM: List[Dict[str, Any]] = [
    {
        "name": "Bhre Nabil Faeyza",
        "role": "Ketua · Logika hitung dan pengujian",
        "line": "Merancang cara MakSi memilih paket terbaik dari uangmu, lalu menulis tes otomatis supaya hitungannya selalu benar.",
        "photo": "img/team/bhre",
        "links": {
            "github": "https://github.com/BhreKheley",
            "instagram": "https://www.instagram.com/bhrenabil",
            "linkedin": "https://www.linkedin.com/in/bhrenabil/",
        },
    },
    {
        "name": "Naisya Alikha Putri",
        "role": "Data dan desain UX",
        "line": "Mengumpulkan menu dan harga langsung dari kantin, menjaga datanya rapi, dan merancang tampilan serta teks aplikasi.",
        "photo": "img/team/naisya",
        "links": {
            "github": "https://github.com/naisyaalika",
            "instagram": "https://www.instagram.com/naisyaalikhaa",
            "linkedin": "https://www.linkedin.com/in/naisya-alikha-putri-b64805428/",
        },
    },
    {
        "name": "Johannes Praba Aji",
        "role": "Pengembangan web dan rilis",
        "line": "Membangun aplikasi web agar nyaman di HP maupun laptop, serta menyiapkan pengujian dan rilis otomatis tiap ada perubahan.",
        "photo": "img/team/johannes",
        "links": {
            "github": "https://github.com/Ojokz",
            "instagram": "https://www.instagram.com/ojokz",
            "linkedin": "https://www.linkedin.com/in/johannes-praba-aji-25627a281/",
        },
    },
]


@main_bp.route("/about", methods=["GET"])
def about():
    """Halaman Tentang: cara kerja dengan satu contoh nyata dari data, dan tim di balik MakSi."""
    merchants = current_app.get_merchants()
    example = recommend_meals(merchants_or_items=merchants, budget=ABOUT_EXAMPLE_BUDGET)
    return render_template(
        "about.html",
        metrics=_compute_dataset_metrics(merchants),
        example_budget=ABOUT_EXAMPLE_BUDGET,
        example=example.recommendations[0] if example.recommendations else None,
        team=_team_with_photos(),
    )


@main_bp.route("/relawan", methods=["GET"])
def volunteers():
    """Papan relawan: kontributor yang setuju namanya tampil, diurutkan dari usulan yang disetujui."""
    from core.db import SqlStore, volunteer_board
    board = []
    if isinstance(current_app.store, SqlStore):
        with current_app.store.begin() as conn:
            board = volunteer_board(conn)
    return render_template("relawan.html", board=board)


def _team_with_photos() -> List[Dict[str, Any]]:
    """Pakai foto anggota kalau filenya ada di static/img/team (jpg, webp, atau png)."""
    team = []
    for member in TEAM:
        photo = ""
        for ext in (".webp", ".jpg", ".jpeg", ".png"):
            if os.path.exists(os.path.join(current_app.static_folder, member["photo"] + ext)):
                photo = member["photo"] + ext
                break
        team.append({**member, "photo": photo})
    return team


@main_bp.route("/api/recommend", methods=["GET"])
def api_recommend():
    """Endpoint REST API: Mengembalikan rekomendasi menu dalam format JSON."""
    budget_val, error = parse_budget(request.args.get("budget"))
    if error:
        return jsonify({"status": "ERROR", "message": error}), 400

    canteen = request.args.get("canteen", "").strip() or None
    dietary_tags = _parse_dietary_params(request.args)
    require_combo, food_only_api, _ = _resolve_dining_mode(request.args)

    merchants = current_app.get_merchants()
    result = _recommend(
        merchants,
        canteen,
        budget=budget_val,
        dietary_preferences=dietary_tags,
        require_combo=require_combo,
        food_only=food_only_api,
    )

    return jsonify(result.to_dict()), 200


@main_bp.route("/api/merchants", methods=["GET"])
def api_merchants():
    """Endpoint REST API: Mengembalikan seluruh data merchant dan daftar menu dalam format JSON."""
    merchants = current_app.get_merchants()
    canteen_filter = request.args.get("canteen", "").strip()
    if canteen_filter:
        merchants = _match_canteen(canteen_filter, merchants)

    serialized = []
    for m in merchants:
        serialized.append({
            "id": m.id,
            "name": m.name,
            "canteen_id": m.canteen_id,
            "canteen_name": m.canteen_name,
            "faculty": m.faculty,
            "rating": m.rating,
            "description": m.description,
            "items": [it.to_dict() for it in m.items],
        })

    return jsonify({"merchants": serialized, "count": len(serialized)}), 200
