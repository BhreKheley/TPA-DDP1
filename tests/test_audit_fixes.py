"""Tes untuk temuan audit MakSi (Desember 2026).

Setiap tes di sini gagal pada kode sebelum perbaikan:
- preferensi rasa (pedas / tidak pedas) tidak boleh membuang minuman dari paket makan dan minum
- nama kantin dicocokkan per kata utuh, bukan potongan huruf
- tab kantin menyala walau halaman dibuka dengan ID kantin (contoh: texas untuk Kantek)
- mode jajan memakai knapsack 0/1 sehingga gabungan jajan terbaik ikut ditawarkan
"""

from pathlib import Path

import pytest

from app import create_app
from core.budget import knapsack_01_dp, recommend_meals
from core.loader import Category, filter_items, load_merchants

REAL_DATA = Path(__file__).resolve().parent.parent / "data" / "merchants.json"


@pytest.fixture(scope="module")
def real_merchants():
    return load_merchants(REAL_DATA, strict=True)


@pytest.mark.parametrize("taste", ["spicy", "non-spicy"])
def test_taste_preference_keeps_drink_in_meal_and_drink_mode(real_merchants, taste):
    result = recommend_meals(real_merchants, 20000, dietary_preferences=[taste], require_combo=True)
    assert result.status == "SUCCESS"
    for combo in result.recommendations:
        categories = {it.category for it in combo.items}
        assert Category.BEVERAGE in categories, f"Paket '{[i.name for i in combo.items]}' kehilangan minuman"


def test_taste_preference_still_applies_to_food(real_merchants):
    result = recommend_meals(real_merchants, 20000, dietary_preferences=["spicy"], require_combo=True)
    for combo in result.recommendations:
        foods = [it for it in combo.items if it.category == Category.FOOD]
        assert foods and all("spicy" in it.dietary_tags for it in foods)


def test_single_letter_does_not_match_every_canteen(real_merchants):
    result = recommend_meals(real_merchants, 20000, canteen_filter="a")
    assert result.status == "NO_MATCHING_ITEMS"


def test_whole_word_canteen_match_still_works(real_merchants):
    items = [it for m in real_merchants for it in m.items]
    takor = filter_items(items, canteen_name="takor")
    assert takor and all(it.canteen_name == "Takor (Taman Korea)" for it in takor)


def test_directory_tab_lights_up_for_canteen_id():
    client = create_app().test_client()
    html = client.get("/merchants?canteen=texas").get_data(as_text=True)
    assert 'aria-current="page">Kantek (Kantin Teknik)</a>' in html


def test_snack_mode_offers_knapsack_optimal_set(real_merchants):
    budget = 25000
    result = recommend_meals(real_merchants, budget, require_combo=False)
    assert result.status == "SUCCESS"

    best_per_canteen = 0.0
    by_canteen = {}
    for m in real_merchants:
        for it in m.items:
            # Mode jajan = camilan dan minuman; makanan berat tidak ikut gabungan knapsack
            if it.is_available and it.category != Category.FOOD:
                by_canteen.setdefault(it.canteen_name, []).append(it)
    for items in by_canteen.values():
        _, _, satisfaction = knapsack_01_dp(items, budget)
        best_per_canteen = max(best_per_canteen, satisfaction)

    knapsack_sets = [c for c in result.recommendations if len(c.items) > 2 and all(it.category != Category.FOOD for it in c.items)]
    assert knapsack_sets, "Mode jajan harus menawarkan gabungan camilan dan minuman hasil knapsack"
    assert max(c.total_satisfaction for c in knapsack_sets) == pytest.approx(best_per_canteen, abs=0.01)


def test_snack_mode_knapsack_never_adds_heavy_meals(real_merchants):
    result = recommend_meals(real_merchants, 100000, require_combo=False)
    big_sets = [c for c in result.recommendations if len(c.items) > 3]
    assert all(it.category != Category.FOOD for c in big_sets for it in c.items)


# --- Audit putaran 2 -------------------------------------------------------

def test_api_accepts_dotted_budget_like_the_web_form():
    client = create_app().test_client()
    response = client.get("/api/recommend", query_string={"budget": "15.000"})
    assert response.status_code == 200
    assert response.get_json()["budget"] == 15000


def test_api_rejects_budget_above_the_web_limit():
    client = create_app().test_client()
    response = client.get("/api/recommend", query_string={"budget": "1" + "0" * 30})
    assert response.status_code == 400


def test_api_merchants_matches_canteen_on_whole_words():
    client = create_app().test_client()
    assert client.get("/api/merchants?canteen=a").get_json()["count"] == 0
    assert client.get("/api/merchants?canteen=takor").get_json()["count"] > 0


def test_home_does_not_promise_rp_0_when_a_canteen_is_sold_out(tmp_path):
    import json
    data = json.loads(REAL_DATA.read_text(encoding="utf-8"))
    for merchant in data:
        if merchant["canteen_id"] == "texas":
            for item in merchant["items"]:
                item["is_available"] = False
    path = tmp_path / "merchants.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    html = create_app({"DATA_PATH": str(path)}).test_client().get("/").get_data(as_text=True)
    assert "mulai Rp 0" not in html
    assert "belum ada menu" in html


def test_pages_keep_working_on_old_data_when_the_database_fails_once():
    """Data sudah pernah terbaca, lalu database gagal sesaat: halaman tetap tampil, bukan error 500."""
    from app import create_app

    app = create_app({"TESTING": True, "DATA_CACHE_SECONDS": 0})
    client = app.test_client()
    assert client.get("/merchants").status_code == 200

    def broken():
        raise OSError("database down")

    app.store.latest = broken
    assert client.get("/merchants").status_code == 200
    assert client.get("/api/recommend?budget=20000").status_code == 200


def test_duplicate_item_ids_are_rejected():
    import pytest
    from core.loader import DataValidationError, parse_merchants

    item = {"id": "x1", "name": "Nasi", "category": "food", "price": 10000, "satisfaction_score": 70}
    data = [
        {"id": "m1", "name": "A", "canteen_name": "K", "faculty": "F", "rating": 4, "items": [item]},
        {"id": "m2", "name": "B", "canteen_name": "K", "faculty": "F", "rating": 4, "items": [item]},
    ]
    with pytest.raises(DataValidationError):
        parse_merchants(data)


def test_ticker_shows_real_numbers_and_nav_says_profil():
    from app import create_app

    html = create_app({"TESTING": True}).test_client().get("/").get_data(as_text=True)
    assert "menu siap dipilih" in html and "built-in method" not in html
    assert ">Tentang MakSi</a>" in html
