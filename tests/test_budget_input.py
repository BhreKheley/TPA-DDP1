"""Tes input nominal dan alur galat di beranda MakSi.

Mencakup format rupiah yang biasa diketik mahasiswa (15.000, Rp 15.000),
penolakan 0, negatif, desimal, dan nominal di atas batas, serta formulir
yang tetap terisi saat input salah.
"""

import pytest

from app.routes import MAX_BUDGET, parse_budget


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("15000", 15000),
        ("15.000", 15000),
        ("15,000", 15000),
        ("Rp 15.000", 15000),
        ("rp15.000", 15000),
        ("Rp. 20.000", 20000),
        ("  10000  ", 10000),
        ("1.000.000", 1_000_000),
    ],
)
def test_parse_budget_accepts_common_rupiah_formats(raw, expected):
    assert parse_budget(raw) == (expected, None)


@pytest.mark.parametrize(
    "raw, keyword",
    [
        ("", "wajib"),
        (None, "wajib"),
        ("abc", "angkanya saja"),
        ("15000.5", "angkanya saja"),
        ("15.00", "angkanya saja"),
        ("0", "lebih dari 0"),
        ("-5000", "minus"),
        ("1000001", "terlalu besar"),
        ("9" * 30, "terlalu besar"),
    ],
)
def test_parse_budget_rejects_with_actionable_message(raw, keyword):
    value, error = parse_budget(raw)
    assert value is None
    assert keyword in error.lower()


def test_max_budget_is_one_million():
    assert MAX_BUDGET == 1_000_000


def test_dotted_budget_reaches_results(client):
    response = client.get("/recommend?budget=15.000&mode=combo")
    assert response.status_code == 200
    assert "Rp 15.000" in response.get_data(as_text=True)


def test_invalid_budget_stays_on_home_and_keeps_choices(client):
    response = client.get("/recommend?budget=abc&mode=tumbler&dietary=halal")
    html = response.get_data(as_text=True)
    assert response.status_code == 400
    assert 'id="recommend-form"' in html, "Galat tampil di beranda, bukan halaman terpisah"
    assert 'value="abc"' in html
    assert 'value="tumbler" id="mode-tumbler" checked' in html
    assert 'value="halal" checked' in html
    assert 'aria-invalid="true"' in html


def test_zero_budget_is_rejected_on_web(client):
    response = client.post("/recommend", data={"budget": "0"})
    assert response.status_code == 400
    assert "lebih dari 0" in response.get_data(as_text=True)


def test_home_prefills_canteen_from_directory(client):
    merchants = client.application.get_merchants()
    name = sorted({m.canteen_name for m in merchants})[0]
    html = client.get("/", query_string={"canteen": name}).get_data(as_text=True)
    assert f'value="{name}" selected' in html


def test_unknown_canteen_in_directory_shows_empty_state(client):
    html = client.get("/merchants?canteen=zzz").get_data(as_text=True)
    assert "belum ada di data" in html


def test_method_not_allowed_uses_app_error_page(client):
    response = client.put("/recommend")
    assert response.status_code == 405
    assert "MakSi" in response.get_data(as_text=True)
