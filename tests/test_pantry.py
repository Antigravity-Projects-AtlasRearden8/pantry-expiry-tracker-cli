"""Offline tests for Pantry Expiry Tracker CLI."""

from datetime import date
from pathlib import Path

from pantry_tracker.cli import main


def test_add_and_list(tmp_path: Path, capsys) -> None:
    db = tmp_path / "pantry.json"
    today = date(2026, 12, 16)

    rc = main(
        ["--file", str(db), "add", "Greek Yogurt", "--expires", "2026-12-20", "--qty", "2", "--unit", "tubs", "--category", "dairy"],
        today=today,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "Added 'Greek Yogurt'" in out

    rc = main(["--file", str(db), "list"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Greek Yogurt (2 tubs)" in out
    assert "dairy" in out
    assert "in 4d" in out


def test_warn_expired_and_expiring_soon(tmp_path: Path, capsys) -> None:
    db = tmp_path / "pantry.json"
    today = date(2026, 12, 16)

    main(["--file", str(db), "add", "Broth", "--expires", "2026-12-13"], today=today)
    main(["--file", str(db), "add", "Milk", "--expires", "2026-12-18"], today=today)
    main(["--file", str(db), "add", "Pasta", "--expires", "2027-06-01"], today=today)
    capsys.readouterr()

    rc = main(["--file", str(db), "warn", "--days", "5"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Broth" in out
    assert "EXPIRED 3 day(s) ago" in out
    assert "Milk" in out
    assert "expires in 2 day(s)" in out
    assert "Pasta" not in out


def test_shop_remainder_list(tmp_path: Path, capsys) -> None:
    db = tmp_path / "pantry.json"
    today = date(2026, 12, 16)

    main(["--file", str(db), "add", "Eggs", "--expires", "2026-12-19", "--category", "dairy"], today=today)
    main(["--file", str(db), "add", "Coffee", "--expires", "2027-03-01", "--low", "--category", "beverages"], today=today)
    main(["--file", str(db), "add", "Rice", "--expires", "2027-09-01", "--category", "grains"], today=today)
    capsys.readouterr()

    rc = main(["--file", str(db), "shop", "--days", "5"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Shopping Remainder List:" in out
    assert "[ ] Eggs (dairy) - expiring in 3d" in out
    assert "[ ] Coffee (beverages) - marked low" in out
    assert "Rice" not in out


def test_use_restock_and_remove(tmp_path: Path, capsys) -> None:
    db = tmp_path / "pantry.json"
    today = date(2026, 12, 16)

    main(["--file", str(db), "add", "Oats", "--expires", "2027-01-10", "--qty", "2", "--unit", "bags"], today=today)
    capsys.readouterr()

    rc = main(["--file", str(db), "use", "Oats", "--qty", "2"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Remaining: 0 bags" in out

    rc = main(["--file", str(db), "shop"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Oats" in out
    assert "out of stock" in out

    rc = main(["--file", str(db), "restock", "Oats", "--expires", "2027-05-01", "--qty", "3"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Restocked 'Oats'" in out

    rc = main(["--file", str(db), "remove", "Oats"], today=today)
    assert rc == 0
    out = capsys.readouterr().out
    assert "Removed 'Oats'" in out


def test_invalid_date_returns_error(tmp_path: Path, capsys) -> None:
    db = tmp_path / "pantry.json"
    rc = main(["--file", str(db), "add", "BadItem", "--expires", "12-20-2026"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "Error:" in err
