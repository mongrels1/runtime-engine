import csv
from datetime import datetime


PAPER_TRADES_FILE = "paper_trades.csv"
LIFECYCLE_FILE = "trade_lifecycle.csv"


def load_csv(filename):
    try:
        with open(filename, "r", newline="") as file:
            return list(csv.DictReader(file))
    except FileNotFoundError:
        return []


def save_csv(filename, rows, fieldnames):
    with open(filename, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def sync_closed_paper_trades_to_lifecycle():
    paper_rows = load_csv(PAPER_TRADES_FILE)
    lifecycle_rows = load_csv(LIFECYCLE_FILE)

    if not paper_rows:
        print("No paper trades found.")
        return

    if not lifecycle_rows:
        print("No lifecycle records found.")
        return

    lifecycle_fieldnames = list(lifecycle_rows[0].keys())
    synced_count = 0

    closed_paper_trades = [
        row for row in paper_rows
        if row.get("paper_state") == "CLOSED"
        and row.get("realized_pnl") not in [None, ""]
    ]

    for paper_trade in closed_paper_trades:
        for lifecycle_trade in lifecycle_rows:
            if lifecycle_trade.get("trade_state") == "OPEN_CANDIDATE":
                lifecycle_trade["trade_state"] = "CLOSED"
                lifecycle_trade["closed_at"] = (
                    paper_trade.get("closed_at")
                    or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
                lifecycle_trade["realized_pnl"] = paper_trade.get("realized_pnl")

                pnl = float(paper_trade.get("realized_pnl", 0))

                if pnl > 0:
                    lifecycle_trade["outcome"] = "WIN"
                elif pnl < 0:
                    lifecycle_trade["outcome"] = "LOSS"
                else:
                    lifecycle_trade["outcome"] = "BREAKEVEN"

                synced_count += 1
                break

    save_csv(
        LIFECYCLE_FILE,
        lifecycle_rows,
        lifecycle_fieldnames
    )

    print(f"Closed paper trades synced to lifecycle: {synced_count}")


if __name__ == "__main__":
    sync_closed_paper_trades_to_lifecycle()