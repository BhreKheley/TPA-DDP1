import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from app.pandu import MOODS


def test_build_script_self_check_passes():
    r = subprocess.run(
        [sys.executable, "scripts/build_pandu.py", "--check"],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr


def test_every_mood_has_frame_and_sheet():
    d = Path("app/static/brand/pandu")
    for mood, n in MOODS.items():
        one = ET.parse(d / f"pandu-{mood}.svg").getroot()
        assert one.get("viewBox") == "0 0 34 34"
        if n > 1:
            sheet = ET.parse(d / f"pandu-{mood}-sheet.svg").getroot()
            assert sheet.get("viewBox") == f"0 0 {34 * n} 34"


def make_result(status, left=0, deficit=0):
    from core.budget import MealCombination, RecommendationResult

    combo = MealCombination(
        items=[], total_cost=10000, budget_limit=10000 + left, budget_remaining=left,
        total_satisfaction=1.0, is_exact_match=left == 0, canteen_names=[], package_type="optimal",
    )
    recs = [combo] if status == "SUCCESS" else []
    return RecommendationResult(
        status=status, budget=10000 + left, recommendations=recs, cheapest_item_price=1, deficit=deficit
    )


def test_result_mood_branches():
    from app.pandu import result_mood

    assert result_mood(make_result("SUCCESS", left=3000))[0] == "bangga"
    assert "Rp 3.000" in result_mood(make_result("SUCCESS", left=3000))[1]
    assert result_mood(make_result("SUCCESS", left=2000))[0] == "bangga"
    assert result_mood(make_result("SUCCESS", left=1999))[0] == "kenyang"
    assert result_mood(make_result("INSUFFICIENT_BUDGET", deficit=2000)) == ("sedih", "Yah, masih kurang Rp 2.000.")
    assert result_mood(make_result("NO_MATCHING_ITEMS"))[0] == "bingung"
    assert result_mood(None)[0] == "lapar"


def test_hello_line_follows_wib_hour():
    from app.pandu import hello_line
    assert hello_line(0).startswith("Belum tidur")
    assert hello_line(4).startswith("Belum tidur")
    assert hello_line(5).startswith("Pagi")
    assert hello_line(12).startswith("Jam makan siang")
    assert hello_line(17).startswith("Sore")
    assert hello_line(19).startswith("Makan malam")
    assert hello_line(23).startswith("Belum tidur")
    assert all(hello_line(h).endswith("Uang makanmu hari ini berapa?") for h in range(24))
