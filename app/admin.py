"""Admin dashboard for the canteen data (/admin).

Only the team uses it; visitors never log in. It is switched off (404) unless SECRET_KEY and
ADMIN_USERS are set, and on Vercel also DATABASE_URL, because Vercel cannot write files.
ADMIN_USERS is a JSON object of name -> password hash, for example
{"naisya": "scrypt:32768:8:1$..."}; see the README for the command that makes a hash.
"""

import copy
import hmac
import json
import os
import re
import secrets
from typing import Any, Dict, List, Optional, Tuple

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from app.routes import parse_budget
from core.loader import DataValidationError, parse_merchants

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

CATEGORIES = [("food", "Makanan"), ("beverage", "Minuman"), ("snack", "Camilan")]
TAGS = [("halal", "Halal"), ("vegetarian", "Vegetarian"), ("spicy", "Pedas"), ("non-spicy", "Tidak pedas")]
BLANK_ROWS = 3
# Compared against when a name is unknown, so a wrong name takes as long as a wrong password.
_DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


def _users() -> Dict[str, str]:
    try:
        users = json.loads(current_app.config.get("ADMIN_USERS") or "{}")
    except ValueError:
        return {}
    return {str(k).lower(): v for k, v in users.items()} if isinstance(users, dict) else {}


def _csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@admin_bp.context_processor
def _template_helpers():
    return {"csrf_token": _csrf_token, "admin_user": session.get("admin_user")}


@admin_bp.before_request
def _guard():
    config = current_app.config
    if not config.get("SECRET_KEY") or not _users():
        abort(404)
    if os.environ.get("VERCEL") and not config.get("DATABASE_URL"):
        abort(404)
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(expected, request.form.get("csrf_token", "")):
            abort(400)
    if request.endpoint != "admin.login" and not session.get("admin_user"):
        return redirect(url_for("admin.login"))
    return None


# shortcut: no limit on login attempts, because serverless instances share no memory;
# use long passwords, and add a limit in the database if the dashboard gets abused.
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = request.form.get("username", "").strip().lower()
        hashed = _users().get(name)
        password_ok = check_password_hash(hashed or _DUMMY_HASH, request.form.get("password", ""))
        if hashed and password_ok:
            session.clear()
            session["admin_user"] = name
            return redirect(url_for("admin.dashboard"))
        return render_template("admin/login.html", error="Nama atau password salah."), 401
    return render_template("admin/login.html")


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("main.index"))


@admin_bp.route("")
def dashboard():
    data = current_app.store.latest()
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for merchant in sorted(data, key=lambda m: (m["canteen_name"], m["name"])):
        groups.setdefault(merchant["canteen_name"], []).append(merchant)
    return render_template(
        "admin/dashboard.html",
        groups=groups,
        versions=current_app.store.versions(15),
        keeps_history=current_app.store.keeps_history,
    )


@admin_bp.route("/merchant/<merchant_id>", methods=["GET", "POST"])
def merchant(merchant_id: str):
    data = current_app.store.latest()
    existing = _find(data, merchant_id)
    if existing is None and merchant_id != "new":
        abort(404)
    canteens = _canteens(data)

    if request.method == "GET":
        return _render_merchant(existing or _empty_merchant(), canteens, [])

    edited, errors = _merchant_from_form(request.form, existing or _empty_merchant(), data, canteens)
    if errors:
        return _render_merchant(edited, canteens, errors), 400

    def change(current):
        current = [m for m in current if m["id"] != edited["id"]]
        position = next((i for i, m in enumerate(data) if m["id"] == edited["id"]), len(current))
        current.insert(position, edited)
        parse_merchants(current, strict=True)
        return current

    verb = "Ubah" if existing else "Tambah"
    error = _save(change, f"{verb} stan {edited['name']}")
    if error:
        return _render_merchant(edited, canteens, [error]), 400
    flash(f"Stan {edited['name']} tersimpan.")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/merchant/<merchant_id>/delete", methods=["POST"])
def delete_merchant(merchant_id: str):
    target = _find(current_app.store.latest(), merchant_id) or abort(404)

    def change(current):
        current = [m for m in current if m["id"] != merchant_id]
        parse_merchants(current, strict=True)
        return current

    error = _save(change, f"Hapus stan {target['name']}")
    flash(error or f"Stan {target['name']} dihapus.")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/item/<merchant_id>/<item_id>/toggle", methods=["POST"])
def toggle_item(merchant_id: str, item_id: str):
    def change(current):
        current = copy.deepcopy(current)
        merchant_data = _find(current, merchant_id) or abort(404)
        item = next((i for i in merchant_data["items"] if i["id"] == item_id), None) or abort(404)
        item["is_available"] = not item.get("is_available", True)
        return current

    error = _save(change, f"Ubah status menu {item_id}")
    if error:
        flash(error)
    return redirect(url_for("admin.dashboard") + f"#{merchant_id}")


@admin_bp.route("/versions/<int:version_id>/restore", methods=["POST"])
def restore(version_id: int):
    old = current_app.store.version(version_id)
    if old is None:
        abort(404)

    def change(_current):
        parse_merchants(old, strict=True)
        return old

    error = _save(change, f"Pulihkan versi {version_id}")
    flash(error or f"Data dikembalikan ke versi {version_id}.")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/export.json")
def export():
    body = json.dumps(current_app.store.latest(), ensure_ascii=False, indent=2) + "\n"
    return Response(body, mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=merchants.json"})


def _save(change, note: str) -> Optional[str]:
    """Apply change to the newest data and store it. Returns an error message, or None."""
    try:
        current_app.store.update(change, author=session["admin_user"], note=note)
    except DataValidationError as err:
        return f"Data tidak disimpan: {err}"
    current_app.clear_data_cache()
    return None


def _find(data: List[Dict[str, Any]], merchant_id: str) -> Optional[Dict[str, Any]]:
    return next((m for m in data if m["id"] == merchant_id), None)


def _canteens(data: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    seen: Dict[str, Dict[str, str]] = {}
    for m in data:
        seen.setdefault(m["canteen_id"], {"id": m["canteen_id"], "name": m["canteen_name"], "faculty": m["faculty"]})
    return sorted(seen.values(), key=lambda c: c["name"])


def _empty_merchant() -> Dict[str, Any]:
    return {"id": "", "name": "", "canteen_id": "", "canteen_name": "", "faculty": "",
            "rating": "", "description": "", "items": []}


def _render_merchant(merchant_data, canteens, errors):
    rows = list(merchant_data["items"]) + [{} for _ in range(BLANK_ROWS)]
    return render_template("admin/merchant.html", merchant=merchant_data, rows=rows, canteens=canteens,
                           errors=errors, categories=CATEGORIES, tags=TAGS)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "kantin"


def _unique(base: str, taken: set) -> str:
    n = 1
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def _merchant_from_form(form, existing, data, canteens) -> Tuple[Dict[str, Any], List[str]]:
    """Build the merchant from the posted form, keeping fields the form does not show."""
    errors: List[str] = []
    merchant_data = copy.deepcopy(existing)
    merchant_data["name"] = form.get("name", "").strip()
    merchant_data["description"] = form.get("description", "")
    if not merchant_data["name"]:
        errors.append("Nama stan wajib diisi.")

    choice = form.get("canteen_id", "")
    if choice == "__new__":
        canteen_name = form.get("new_canteen_name", "").strip()
        faculty = form.get("new_faculty", "").strip()
        if not canteen_name or not faculty:
            errors.append("Kantin baru butuh nama kantin dan fakultas.")
        merchant_data.update(canteen_id=_slug(canteen_name), canteen_name=canteen_name, faculty=faculty)
    else:
        canteen = next((c for c in canteens if c["id"] == choice), None)
        if canteen is None:
            errors.append("Pilih kantin.")
        else:
            merchant_data.update(canteen_id=canteen["id"], canteen_name=canteen["name"], faculty=canteen["faculty"])

    rating_raw = form.get("rating", "").strip().replace(",", ".")
    try:
        merchant_data["rating"] = float(rating_raw)
        if not 0 <= merchant_data["rating"] <= 5:
            raise ValueError
    except ValueError:
        merchant_data["rating"] = rating_raw
        errors.append("Rating harus angka 0 sampai 5, misalnya 4.5.")

    if not merchant_data["id"]:
        merchant_data["id"] = _unique(f"m_{merchant_data['canteen_id'] or 'baru'}", {m["id"] for m in data})

    old_items = {i["id"]: i for i in existing.get("items", [])}
    taken_ids = {i["id"] for m in data for i in m["items"]}
    rows = sorted({int(k.split("-")[1]) for k in form if re.match(r"items-\d+-", k)})
    items = []
    for row in rows:
        p = f"items-{row}-"
        name = form.get(p + "name", "").strip()
        if form.get(p + "delete") or not name:
            continue
        item = copy.deepcopy(old_items.get(form.get(p + "id", ""), {}))
        if not item.get("id"):
            item["id"] = _unique(f"{merchant_data['id']}_item", taken_ids)
            taken_ids.add(item["id"])
        item["name"] = name
        item["category"] = form.get(p + "category", "")
        if item["category"] not in {c for c, _ in CATEGORIES}:
            errors.append(f"Pilih kategori untuk \"{name}\".")

        price_raw = form.get(p + "price", "").strip()
        price, price_error = parse_budget(price_raw)
        item["price"] = price if not price_error else price_raw
        if price_error:
            errors.append(f"Harga \"{name}\" harus angka bulat lebih dari 0, misalnya 12000 atau 12.000.")

        score_raw = form.get(p + "satisfaction_score", "").strip().replace(",", ".")
        try:
            item["satisfaction_score"] = float(score_raw)
            if not 0 <= item["satisfaction_score"] <= 100:
                raise ValueError
        except ValueError:
            item["satisfaction_score"] = score_raw
            errors.append(f"Skor kepuasan \"{name}\" harus angka 0 sampai 100.")

        calories_raw = form.get(p + "calories", "").strip()
        if calories_raw.isdigit():
            item["calories"] = int(calories_raw)
        elif calories_raw:
            item["calories"] = calories_raw
            errors.append(f"Kalori \"{name}\" harus angka bulat atau dikosongkan.")
        else:
            item["calories"] = None

        item["dietary_tags"] = form.getlist(p + "tags")
        item["description"] = form.get(p + "description", "")
        item["is_available"] = bool(form.get(p + "available"))
        items.append(item)

    if not items:
        errors.append("Stan butuh paling sedikit satu menu.")
    merchant_data["items"] = items
    return merchant_data, errors
