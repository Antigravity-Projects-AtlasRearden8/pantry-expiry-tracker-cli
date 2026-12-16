"""Local JSON storage and item helpers for Pantry Expiry Tracker."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Optional

DEFAULT_PANTRY_PATH = Path.home() / ".pantry_tracker.json"


@dataclass
class PantryItem:
    """Represents a single item stored in the local pantry."""

    name: str
    expires: str  # ISO format YYYY-MM-DD
    qty: float = 1.0
    unit: str = "item"
    category: str = "general"
    low: bool = False

    def expiry_date(self) -> date:
        """Return the parsed expiry date."""
        return date.fromisoformat(self.expires)

    def days_until_expiry(self, today: Optional[date] = None) -> int:
        """Return signed days until expiry (negative means already expired)."""
        ref = today or date.today()
        return (self.expiry_date() - ref).days

    def needs_restock(self, days: int, today: Optional[date] = None) -> bool:
        """Return True if item is expired, expiring within `days`, low, or empty."""
        return self.low or self.qty <= 0 or self.days_until_expiry(today) <= days


def resolve_pantry_path(cli_path: Optional[str] = None) -> Path:
    """Resolve the pantry JSON path from CLI flag, PANTRY_FILE env var, or default."""
    if cli_path:
        return Path(cli_path).expanduser()
    env_path = os.environ.get("PANTRY_FILE")
    if env_path:
        return Path(env_path).expanduser()
    return DEFAULT_PANTRY_PATH


def validate_iso_date(value: str) -> str:
    """Validate YYYY-MM-DD date string and return it normalized."""
    parsed = date.fromisoformat(value)
    return parsed.isoformat()


def load_items(path: Path) -> list[PantryItem]:
    """Load pantry items from a JSON file, returning an empty list if missing."""
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"Expected a JSON list in {path}")
    return [PantryItem(**entry) for entry in raw]


def save_items(path: Path, items: list[PantryItem]) -> None:
    """Persist pantry items to a JSON file, creating parent directories if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [asdict(item) for item in items]
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
