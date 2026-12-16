"""Command-line interface for Pantry Expiry Tracker."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path
from typing import Optional

from pantry_tracker.storage import (
    PantryItem,
    load_items,
    resolve_pantry_path,
    save_items,
    validate_iso_date,
)


def _format_qty(qty: float, unit: str) -> str:
    """Format quantity cleanly without trailing .0 for whole numbers."""
    num = int(qty) if qty.is_integer() else qty
    return f"{num} {unit}"


def _find_item(items: list[PantryItem], name: str) -> Optional[PantryItem]:
    """Find an item by case-insensitive name."""
    target = name.strip().lower()
    for item in items:
        if item.name.strip().lower() == target:
            return item
    return None


def cmd_add(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """Add a new item or update an existing item's expiry and quantity."""
    items = load_items(path)
    iso_expiry = validate_iso_date(args.expires)
    existing = _find_item(items, args.name)
    if existing:
        existing.expires = iso_expiry
        existing.qty = args.qty
        existing.unit = args.unit
        existing.category = args.category
        existing.low = args.low
        save_items(path, items)
        print(f"Updated '{existing.name}' (expires {existing.expires}, {_format_qty(existing.qty, existing.unit)}).")
        return 0

    item = PantryItem(
        name=args.name.strip(),
        expires=iso_expiry,
        qty=args.qty,
        unit=args.unit,
        category=args.category,
        low=args.low,
    )
    items.append(item)
    save_items(path, items)
    print(f"Added '{item.name}' (expires {item.expires}, {_format_qty(item.qty, item.unit)}).")
    return 0


def cmd_list(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """List pantry items, optionally filtered by category and sorted."""
    items = load_items(path)
    if args.category:
        cat = args.category.strip().lower()
        items = [i for i in items if i.category.strip().lower() == cat]

    if not items:
        print("Your pantry is empty.")
        return 0

    if args.sort == "name":
        items.sort(key=lambda i: i.name.lower())
    else:
        items.sort(key=lambda i: (i.expires, i.name.lower()))

    for item in items:
        days = item.days_until_expiry(today)
        status = f"EXPIRED {-days}d ago" if days < 0 else (f"expires today" if days == 0 else f"in {days}d")
        low_tag = " [LOW]" if item.low or item.qty <= 0 else ""
        print(
            f"- {item.name} ({_format_qty(item.qty, item.unit)}) | "
            f"{item.category} | {item.expires} ({status}){low_tag}"
        )
    return 0


def cmd_warn(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """Warn about items already expired or expiring within N days."""
    items = load_items(path)
    expiring = [i for i in items if i.days_until_expiry(today) <= args.days]
    expiring.sort(key=lambda i: (i.days_until_expiry(today), i.name.lower()))

    if not expiring:
        print(f"All good! No items expiring within {args.days} day(s).")
        return 0

    print(f"Expiry warning (within {args.days} day(s)):")
    for item in expiring:
        days = item.days_until_expiry(today)
        if days < 0:
            label = f"EXPIRED {-days} day(s) ago ({item.expires})"
        elif days == 0:
            label = f"EXPIRES TODAY ({item.expires})"
        else:
            label = f"expires in {days} day(s) ({item.expires})"
        print(f"  ! {item.name} ({_format_qty(item.qty, item.unit)}) - {label}")
    return 0


def cmd_shop(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """Print a shopping remainder list for expired, expiring, or low items."""
    items = load_items(path)
    needed = [i for i in items if i.needs_restock(args.days, today)]
    needed.sort(key=lambda i: (i.days_until_expiry(today), i.name.lower()))

    if not needed:
        print("Shopping remainder list is empty. Everything is stocked and fresh!")
        return 0

    print("Shopping Remainder List:")
    for item in needed:
        reasons: list[str] = []
        days = item.days_until_expiry(today)
        if days < 0:
            reasons.append("expired")
        elif days <= args.days:
            reasons.append(f"expiring in {days}d")
        if item.qty <= 0:
            reasons.append("out of stock")
        elif item.low:
            reasons.append("marked low")
        reason_text = ", ".join(reasons)
        print(f"  [ ] {item.name} ({item.category}) - {reason_text}")
    return 0


def cmd_use(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """Reduce an item's quantity when used."""
    items = load_items(path)
    item = _find_item(items, args.name)
    if not item:
        print(f"Item '{args.name}' not found.", file=sys.stderr)
        return 1

    item.qty = max(0.0, item.qty - args.qty)
    if item.qty <= 0:
        item.low = True
    save_items(path, items)
    print(f"Used {_format_qty(args.qty, item.unit)} of '{item.name}'. Remaining: {_format_qty(item.qty, item.unit)}.")
    return 0


def cmd_restock(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """Restock an existing item with a new expiry date and quantity."""
    items = load_items(path)
    item = _find_item(items, args.name)
    if not item:
        print(f"Item '{args.name}' not found.", file=sys.stderr)
        return 1

    item.expires = validate_iso_date(args.expires)
    item.qty = args.qty
    item.low = False
    save_items(path, items)
    print(f"Restocked '{item.name}' ({_format_qty(item.qty, item.unit)}, expires {item.expires}).")
    return 0


def cmd_remove(args: argparse.Namespace, path: Path, today: Optional[date] = None) -> int:
    """Remove an item from the pantry."""
    items = load_items(path)
    target = args.name.strip().lower()
    remaining = [i for i in items if i.name.strip().lower() != target]
    if len(remaining) == len(items):
        print(f"Item '{args.name}' not found.", file=sys.stderr)
        return 1

    save_items(path, remaining)
    print(f"Removed '{args.name}'.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="pantry",
        description="Track pantry item expiry dates locally and print a shopping remainder list.",
    )
    parser.add_argument(
        "--file",
        dest="pantry_file",
        help="Path to the pantry JSON file (default: ~/.pantry_tracker.json or $PANTRY_FILE).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_add = subparsers.add_parser("add", help="Add or update a pantry item.")
    p_add.add_argument("name", help="Item name (e.g. 'Greek Yogurt').")
    p_add.add_argument("--expires", required=True, help="Expiry date in YYYY-MM-DD format.")
    p_add.add_argument("--qty", type=float, default=1.0, help="Quantity (default: 1).")
    p_add.add_argument("--unit", default="item", help="Unit label (default: item).")
    p_add.add_argument("--category", default="general", help="Category (default: general).")
    p_add.add_argument("--low", action="store_true", help="Mark item as running low.")
    p_add.set_defaults(func=cmd_add)

    p_list = subparsers.add_parser("list", help="List all pantry items.")
    p_list.add_argument("--category", help="Filter by category.")
    p_list.add_argument("--sort", choices=["expiry", "name"], default="expiry", help="Sort order.")
    p_list.set_defaults(func=cmd_list)

    p_warn = subparsers.add_parser("warn", help="Warn about items expiring within N days.")
    p_warn.add_argument("--days", type=int, default=7, help="Lookahead window in days (default: 7).")
    p_warn.set_defaults(func=cmd_warn)

    p_shop = subparsers.add_parser("shop", help="Print a shopping remainder list.")
    p_shop.add_argument("--days", type=int, default=7, help="Include items expiring within N days (default: 7).")
    p_shop.set_defaults(func=cmd_shop)

    p_use = subparsers.add_parser("use", help="Subtract quantity when you use an item.")
    p_use.add_argument("name", help="Item name.")
    p_use.add_argument("--qty", type=float, default=1.0, help="Quantity used (default: 1).")
    p_use.set_defaults(func=cmd_use)

    p_restock = subparsers.add_parser("restock", help="Restock an existing item with a new expiry date.")
    p_restock.add_argument("name", help="Item name.")
    p_restock.add_argument("--expires", required=True, help="New expiry date in YYYY-MM-DD format.")
    p_restock.add_argument("--qty", type=float, default=1.0, help="New quantity (default: 1).")
    p_restock.set_defaults(func=cmd_restock)

    p_remove = subparsers.add_parser("remove", help="Remove an item from the pantry.")
    p_remove.add_argument("name", help="Item name.")
    p_remove.set_defaults(func=cmd_remove)

    return parser


def main(argv: Optional[list[str]] = None, today: Optional[date] = None) -> int:
    """Entry point for the pantry CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    path = resolve_pantry_path(args.pantry_file)
    try:
        return args.func(args, path, today=today)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
