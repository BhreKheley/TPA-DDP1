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
}

PANDU_DIR = "brand/pandu"

BANGGA_MIN_LEFT = 2_000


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
