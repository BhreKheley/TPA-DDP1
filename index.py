"""Titik masuk MakSi untuk Vercel.

Vercel mencari objek Flask bernama `app` di file ini. Untuk menjalankan
di komputer sendiri, tetap pakai `python run.py`.
"""

from app import create_app

app = create_app()
