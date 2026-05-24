import csv


PAPER_TRADES_FILE = "paper_trades.csv"


def load_paper_trades():
    rows = []

    try:
        with open(PAPER_TRADES_FILE, "r", newline="") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
    except FileNotFoundError:
        return []

    return rows


def summarize_paper_trades():
    rows = load_paper_trades()

    active = [
        row for row in rows
        if row.get("paper_state") == "ACTIVE"
    ]

    closed = [
        row for row in rows
        if row.get("paper_state") == "CLOSED"
    ]

    skipped = [
        row for row in rows
        if row.get("paper_state") == "SKIPPED"
    ]

    return {
        "total_paper_trades": len(rows),
        "active_paper_trades": len(active),
        "closed_paper_trades": len(closed),
        "skipped_paper_trades": len(skipped)
    }


def print_paper_summary():
    stats = summarize_paper_trades()

    print("\n==============================")
    print("PAPER TRADE SUMMARY")
    print("==============================\n")

    print(f"Total Paper Trades: {stats['total_paper_trades']}")
    print(f"Active Paper Trades: {stats['active_paper_trades']}")
    print(f"Closed Paper Trades: {stats['closed_paper_trades']}")
    print(f"Skipped Paper Trades: {stats['skipped_paper_trades']}")

    print("\n==============================\n")