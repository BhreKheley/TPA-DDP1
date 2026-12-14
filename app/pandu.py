"""Pandu, maskot MakSi: jumlah frame per suasana hati (sumber tunggal)."""

MOODS = {
    "lapar": 3,
    "semangat": 2,
    "menghitung": 4,
    "kenyang": 1,
    "bangga": 2,
    "bingung": 1,
    "sedih": 2,
    "kaget": 1,
    "menunjuk": 1,
    "melambai": 2,
    "ngemil": 2,
    "pusing": 4,
    "tidur": 4,
    "joget": 4,
    "nyanyi": 2,
    "makan": 3,
}

PANDU_DIR = "brand/pandu"

BANGGA_MIN_LEFT = 2_000

# Sapaan Pandu di beranda menurut jam WIB: (jam mulai, kalimat), dicari dari belakang
HELLO_LINES = [
    (0, "Belum tidur? Laper nih. Uang makanmu hari ini berapa?"),
    (5, "Pagi. Sarapan dulu yuk. Uang makanmu hari ini berapa?"),
    (10, "Jam makan siang nih. Uang makanmu hari ini berapa?"),
    (15, "Sore-sore laper lagi. Uang makanmu hari ini berapa?"),
    (18, "Makan malam di kampus? Uang makanmu hari ini berapa?"),
    (22, "Belum tidur? Laper nih. Uang makanmu hari ini berapa?"),
]


def hello_line(hour: int) -> str:
    """Kalimat sapaan Pandu untuk jam (0 sampai 23, WIB)."""
    return next(line for start, line in reversed(HELLO_LINES) if hour >= start)


def result_mood(result) -> tuple[str, str]:
    """Pilih suasana hati Pandu dan kalimatnya dari hasil rekomendasi (None = uang belum diisi)."""
    from . import format_rupiah  # impor lambat: app/__init__ mengimpor modul ini

    status = getattr(result, "status", None)
    if status == "SUCCESS" and result.recommendations:
        left = result.recommendations[0].budget_remaining
        if left >= BANGGA_MIN_LEFT:
            return "bangga", f"Hemat, masih sisa {format_rupiah(left)} buat jajan."
        return "kenyang", "Ketemu, paket ini pas di kantong."
    if status == "INSUFFICIENT_BUDGET":
        return "sedih", f"Yah, masih kurang {format_rupiah(result.deficit)}."
    if status == "NO_MATCHING_ITEMS":
        return "bingung", "Belum ada yang cocok. Coba kurangi syarat menunya."
    return "lapar", "Isi uang makanmu dulu ya."
