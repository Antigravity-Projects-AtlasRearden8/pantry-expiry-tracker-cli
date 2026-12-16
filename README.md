# Pantry Expiry Tracker CLI

A simple, local-first Python CLI that tracks pantry item expiry dates, warns you about items expiring soon, and prints a clean shopping remainder list. Built with zero external dependencies—everything lives in a plain JSON file on your computer.

Created by **Asdale Dynamics, LLC**.

## Features

- **Local-first storage:** Saves items in `~/.pantry_tracker.json` (or any path via `--file` / `PANTRY_FILE`).
- **Expiry warnings:** Check what is already expired or expiring within a chosen number of days.
- **Shopping remainder list:** Prints a checklist of items that are expired, expiring soon, marked low, or out of stock.
- **Zero dependencies:** Uses only the Python standard library.

## Installation

```bash
pip install -e .
```

Or run directly without installing:

```bash
PYTHONPATH=src python3 -m pantry_tracker.cli --help
```

## Usage

Add items to your pantry:

```bash
pantry add "Greek Yogurt" --expires 2026-12-20 --qty 2 --unit tubs --category dairy
pantry add "Chicken Broth" --expires 2026-12-18 --qty 1 --unit carton --category pantry
pantry add "Coffee Beans" --expires 2027-03-01 --qty 1 --unit bag --category beverages --low
```

List everything in your pantry:

```bash
pantry list
```

Warn about items expiring within 5 days (default is 7):

```bash
pantry warn --days 5
```

Print your shopping remainder list:

```bash
pantry shop --days 5
```

Update quantities as you use items, restock them, or remove them:

```bash
pantry use "Greek Yogurt" --qty 1
pantry restock "Greek Yogurt" --expires 2027-01-15 --qty 2
pantry remove "Chicken Broth"
```

## Running Tests

```bash
pytest -v
```

## License

MIT License — Copyright (c) 2026 Asdale Dynamics, LLC. See [LICENSE](LICENSE) for details.
