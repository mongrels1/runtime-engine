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


def safe_float(value, default=0):
    try:
        if value in [None, ""]:
            return default
        return float(value)
    except:
        return default


def safe_int(value, default=0):
    try:
        if value in [None, ""]:
            return default
        return int(float(value))
    except:
        return default


def estimate_new_value(row):
    current_value = safe_float(row.get("current_value"))
    entry_value = safe_float(row.get("entry_value"))
    current_dte = safe_int(row.get("current_dte"))

    if current_dte <= 21:
        return current_value

    if row.get("estimated_credit") not in [None, ""]:
        return round(max(current_value * 0.97, entry_value * 0.35), 2)

    if row.get("estimated_debit") not in [None, ""]:
        return round(current_value * 1.03, 2)

    return current_value


def update_paper_trades_one_day():
    rows = load_paper_trades()

    if not rows:
        print("No paper trades found.")
        return

    fieldnames = rows[0].keys()
    updated_count = 0
    closed_count = 0

    for row in rows:

        if row.get("paper_state") != "ACTIVE":
            continue

        updated_count += 1

        entry_value = safe_float(row.get("entry_value"))
        current_dte = safe_int(row.get("current_dte"))
        contracts = safe_int(row.get("contracts_allowed"), 1)

        new_dte = max(current_dte - 1, 0)
        new_value = estimate_new_value(row)

        row["current_dte"] = new_dte
        row["current_value"] = new_value

        is_credit_trade = row.get("estimated_credit") not in [None, ""]
        is_debit_trade = row.get("estimated_debit") not in [None, ""]

        # CREDIT SPREAD LOGIC
        if is_credit_trade:

            profit_target_value = entry_value * 0.50
            stop_loss_value = entry_value * 2

            if new_value <= profit_target_value:

                realized_pnl = round(
                    (entry_value - new_value) * 100 * contracts,
                    2
                )

                row["paper_state"] = "CLOSED"
                row["status"] = "CLOSED"
                row["exit_reason"] = "PROFIT TARGET HIT"
                row["realized_pnl"] = realized_pnl
                row["closed_at"] = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                closed_count += 1

            elif new_value >= stop_loss_value:

                realized_pnl = round(
                    (entry_value - new_value) * 100 * contracts,
                    2
                )

                row["paper_state"] = "CLOSED"
                row["status"] = "CLOSED"
                row["exit_reason"] = "STOP LOSS HIT"
                row["realized_pnl"] = realized_pnl
                row["closed_at"] = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                closed_count += 1

        # DEBIT SPREAD LOGIC
        if is_debit_trade:

            max_profit = safe_float(
                row.get("estimated_max_profit")
            )

            max_loss = safe_float(
                row.get("estimated_max_loss")
            )

            unrealized_pnl = round(
                (new_value - entry_value) * 100 * contracts,
                2
            )

            if (
                max_profit > 0 and
                unrealized_pnl >= max_profit * 0.50
            ):

                row["paper_state"] = "CLOSED"
                row["status"] = "CLOSED"
                row["exit_reason"] = "PROFIT TARGET HIT"
                row["realized_pnl"] = unrealized_pnl

                row["closed_at"] = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                closed_count += 1

            elif (
                max_loss > 0 and
                abs(unrealized_pnl) >= max_loss
            ):

                row["paper_state"] = "CLOSED"
                row["status"] = "CLOSED"
                row["exit_reason"] = "STOP LOSS HIT"
                row["realized_pnl"] = unrealized_pnl

                row["closed_at"] = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                closed_count += 1

        # EXIT BEFORE 21 DTE
        if (
            row.get("paper_state") == "ACTIVE" and
            new_dte <= 21
        ):

            row["paper_state"] = "CLOSED"
            row["status"] = "CLOSED"
            row["exit_reason"] = "EXIT BEFORE 21 DTE"
            row["realized_pnl"] = 0

            row["closed_at"] = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            closed_count += 1

    save_paper_trades(rows, fieldnames)

    print(f"Paper trades updated: {updated_count}")
    print(f"Paper trades closed: {closed_count}")


if __name__ == "__main__":
    update_paper_trades_one_day()