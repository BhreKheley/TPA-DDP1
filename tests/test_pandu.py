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
