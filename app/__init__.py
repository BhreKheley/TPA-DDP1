"""Flask application package and factory for Smart Meal Finder.

Universitas Indonesia DDP1 - Kelompok 5
Johannes Praba Aji (NPM 2606748465)
"""

import os
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from markupsafe import Markup, escape
from flask import Flask, jsonify, render_template, request

from core.loader import Merchant, parse_merchants
from core.db import SqlStore
from core.store import FileStore
from .pandu import MOODS as PANDU_MOODS, hello_line


DIET_LABELS = {
    "spicy": "pedas",
    "pedas": "pedas",
    "non-spicy": "tidak pedas",
    "tidak pedas": "tidak pedas",
}


def diet_labels(tags: Any) -> str:
    """Mengubah tag diet di data (bahasa Inggris atau campuran) menjadi label bahasa Indonesia."""
    seen = []
    for tag in sorted(tags or []):
        if str(tag).lower() in ("halal", "vegetarian"):  # masih ada di data lama, tidak ditampilkan
            continue
        label = DIET_LABELS.get(str(tag).lower(), str(tag))
        if label not in seen:
            seen.append(label)
    return ", ".join(seen)


def format_rupiah(value: Any) -> str:
    """Jinja filter formatting numbers into standard Indonesian Rupiah notation."""
    if value is None:
        return "Rp 0"
    try:
        val = int(value)
        formatted = f"{val:,}".replace(",", ".")
        return f"Rp {formatted}"
    except (ValueError, TypeError):
        return f"Rp {value}"


_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def tanggal(value: Any) -> str:
    """Jinja filter: tanggal ISO (YYYY-MM-DD) menjadi bentuk Indonesia, misalnya "8 Des 2026"."""
    try:
        d = date.fromisoformat(str(value))
    except ValueError:
        return str(value)
    return f"{d.day} {_BULAN[d.month - 1]} {d.year}"


WIB = timezone(timedelta(hours=7), "WIB")


def waktu(value: Any) -> str:
    """Jinja filter: a stored time (UTC; SQLite gives it without a zone) shown in WIB, e.g. "9 Des 2026, 16:04"."""
    if not isinstance(value, datetime):
        return "-" if value is None else str(value)
    local = (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).astimezone(WIB)
    return f"{local.day} {_BULAN[local.month - 1]} {local.year}, {local:%H:%M}"


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Creates and configures the Flask application instance."""
    app = Flask(__name__)

    # Base configuration
    app.config.from_mapping(
        DATA_PATH=os.environ.get("DATA_PATH"),
        DATABASE_URL=os.environ.get("DATABASE_URL"),
        # Admin dashboard: both must be set in the environment, never in code
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        ADMIN_USERS=os.environ.get("ADMIN_USERS"),
        # Seconds before data is re-read; None = read once (file). Set below for Postgres.
        DATA_CACHE_SECONDS=None,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=bool(os.environ.get("VERCEL")),
        TESTING=False,
    )

    if test_config:
        app.config.update(test_config)

    # Register custom Jinja filters
    app.jinja_env.filters["format_rupiah"] = format_rupiah
    app.jinja_env.filters["tanggal"] = tanggal
    app.jinja_env.filters["waktu"] = waktu
    app.jinja_env.filters["diet_labels"] = diet_labels
    app.jinja_env.globals["PANDU_MOODS"] = PANDU_MOODS
    app.jinja_env.globals["pandu_hello"] = lambda: hello_line(datetime.now(WIB).hour)
    app.jinja_env.filters["rupiah_nowrap"] = lambda value: Markup(
        '<span class="nowrap">{}</span>'.format(escape(format_rupiah(value)))
    )

    # Data kantin: tabel di DATABASE_URL (Supabase, atau sqlite:///instance/maksi.db di laptop), selain itu file JSON.
    # DATA_PATH dipakai tes untuk menunjuk salinan data; tanpa itu dipakai data/merchants.json.
    default_path = Path(__file__).resolve().parent.parent / "data" / "merchants.json"
    if app.config["DATABASE_URL"]:
        seed_path = app.config.get("DATA_PATH")
        app.store = SqlStore(app.config["DATABASE_URL"],
                             Path(seed_path) if seed_path and Path(seed_path).is_file() else default_path)
        if app.config["DATA_CACHE_SECONDS"] is None:
            # Other Vercel instances see an admin edit within this many seconds
            app.config["DATA_CACHE_SECONDS"] = 30
    else:
        data_path = app.config.get("DATA_PATH")
        app.store = FileStore(Path(data_path) if data_path and Path(data_path).is_file() else default_path)

    cache: Dict[str, Any] = {}

    def get_merchants() -> List[Merchant]:
        ttl = app.config["DATA_CACHE_SECONDS"]
        stale = ttl is not None and time.monotonic() - cache.get("at", 0.0) >= ttl
        if "merchants" not in cache or stale:
            try:
                data = app.store.latest() if not isinstance(app.store, FileStore) or app.store.path.is_file() else []
                cache["merchants"] = parse_merchants(data, strict=not app.config.get("TESTING")) if data else []
            except Exception:
                # Database sempat gagal: tetap pakai data terakhir yang berhasil dibaca, kalau ada
                if "merchants" not in cache:
                    raise
                app.logger.exception("Gagal membaca data kantin; memakai data lama")
            cache["at"] = time.monotonic()
        return cache["merchants"]

    app.get_merchants = get_merchants
    app.clear_data_cache = lambda: cache.pop("merchants", None)

    # Register routes blueprint
    from app.routes import TEAM, TEAM_NAME, main_bp
    app.register_blueprint(main_bp)
    app.jinja_env.globals["TEAM"] = TEAM  # footer dan halaman Tentang memakai data tim yang sama
    app.jinja_env.globals["TEAM_NAME"] = TEAM_NAME

    @app.context_processor
    def ticker():
        """Angka untuk strip berjalan di atas navbar, diambil dari data yang sedang dipakai."""
        try:
            merchants = get_merchants()
        except Exception:
            return {"ticker": None}  # halaman galat tetap tampil walau data gagal dibaca
        prices = [it.price for m in merchants for it in m.items if it.is_available]
        if not prices:
            return {"ticker": None}
        return {"ticker": {
            "canteens": len({m.canteen_name for m in merchants}),
            "menus": len(prices),
            "cheapest": min(prices),
        }}
    from app.admin import admin_bp
    app.register_blueprint(admin_bp)

    # Error handlers
    @app.errorhandler(400)
    def bad_request(error):
        msg = getattr(error, "description", "Permintaan tidak valid.")
        if request.path.startswith("/api/"):
            return jsonify({"status": "ERROR", "message": msg, "error": msg}), 400
        return render_template("error.html", code=400, mood="pusing", say="Aduh, ada yang salah. Coba lagi sebentar ya.", title="Ada isian yang belum benar", message="Coba isi lagi dari beranda."), 400

    @app.errorhandler(404)
    def not_found(error):
        msg = "Mungkin alamatnya salah ketik. Coba mulai lagi dari beranda."
        if request.path.startswith("/api/"):
            return jsonify({"status": "ERROR", "error": msg, "message": msg}), 404
        return render_template("error.html", code=404, mood="tidur", say="Zzz… halaman ini nggak ada.", title="Halamannya tidak ada", message=msg), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        msg = "Buka MakSi dari beranda, lalu cari makan seperti biasa."
        if request.path.startswith("/api/"):
            return jsonify({"status": "ERROR", "error": msg, "message": msg}), 405
        return render_template("error.html", code=405, mood="tidur", say="Zzz… halaman ini nggak ada.", title="Halaman ini tidak bisa dibuka lewat sini", message=msg), 405

    @app.errorhandler(500)
    def internal_error(error):
        msg = "Coba lagi sebentar lagi."
        if request.path.startswith("/api/"):
            return jsonify({"status": "ERROR", "error": msg, "message": msg}), 500
        return render_template("error.html", code=500, mood="pusing", say="Aduh, ada yang salah. Coba lagi sebentar ya.", title="MakSi sedang bermasalah", message=msg), 500

    return app
