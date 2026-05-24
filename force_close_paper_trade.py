import csv
from datetime import datetime


PAPER_TRADES_FILE = "paper_trades.csv"


def load_paper_trades():
    try:
        with open(PAPER_TRADES_FILE, "r", newline="") as file:
            return list(csv.DictReader(file))
    except FileNotFoundError:
        return []


def save_paper_trades(rows, fieldnames):
    with open(PAPER_TRADES_FILE, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def force_close_first_active_trade(realized_pnl=25):
    rows = load_paper_trades()

    if not rows:
        print("No paper trades found.")
        return

    fieldnames = rows[0].keys()

    for row in rows:
        if row.get("paper_state") == "ACTIVE":
            row["paper_state"] = "CLOSED"
            row["status"] = "CLOSED"
            row["exit_reason"] = "FORCED TEST CLOSE"
            row["realized_pnl"] = realized_pnl
            row["closed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            save_paper_trades(rows, fieldnames)

            print("Paper trade force-closed.")
            print(f"Realized P/L: {realized_pnl}")
            return

    print("No active paper trades found.")


if __name__ == "__main__":
    force_close_first_active_trade(25)