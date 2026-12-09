"""Read-only canteen data from the JSON file in the repo.

Used when DATABASE_URL is not set (tests, and Vercel before a database is connected).
With a database the app uses core.db.SqlStore instead, which also powers /admin.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

Dataset = List[Dict[str, Any]]


class FileStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def latest(self) -> Dataset:
        return json.loads(self.path.read_text(encoding="utf-8"))
