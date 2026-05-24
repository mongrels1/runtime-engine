import csv
from datetime import datetime


LIFECYCLE_FILE = "trade_lifecycle.csv"


def create_lifecycle_record(trade):
    return {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ticker": trade.get("ticker"),
        "strategy": trade.get("strategy"),
        "trade_state": "OPEN_CANDIDATE" if trade.get("status") == "APPROVED" else "BLOCKED",
        "status": trade.get("status"),
        "recommendation": trade.get("recommendation"),
        "expiration": trade.get("expiration"),
        "dte": trade.get("dte"),
        "estimated_credit": trade.get("estimated_credit"),
        "estimated_debit": trade.get("estimated_debit"),
        "estimated_max_loss": trade.get("estimated_max_loss"),
        "estimated_max_profit": trade.get("estimated_max_profit"),
        "contracts_allowed": trade.get("contracts_allowed"),
        "entry_price": None,
        "exit_price": None,
        "closed_at": None,
        "realized_pnl": None,
        "outcome": None,
        "management_rule": "50% profit target / 2x stop / exit before 21 DTE"
    }


def log_lifecycle_record(trade):
    record = create_lifecycle_record(trade)

    with open(LIFECYCLE_FILE, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=record.keys())

        if file.tell() == 0:
            writer.writeheader()

        writer.writerow(record)

    return record