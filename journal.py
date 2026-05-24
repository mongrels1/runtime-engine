import csv
from datetime import datetime


JOURNAL_FILE = "trade_journal.csv"


def create_journal_entry(trade):
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ticker": trade.get("ticker"),
        "strategy": trade.get("strategy"),
        "status": trade.get("status"),
        "recommendation": trade.get("recommendation"),
        "trend": trade.get("trend"),
        "vix": trade.get("vix"),
        "vix_rank": trade.get("vix_rank"),
        "iv_environment": trade.get("iv_environment"),
        "expiration": trade.get("expiration"),
        "dte": trade.get("dte"),
        "estimated_credit": trade.get("estimated_credit"),
        "estimated_debit": trade.get("estimated_debit"),
        "estimated_max_loss": trade.get("estimated_max_loss"),
        "estimated_max_profit": trade.get("estimated_max_profit"),
        "contracts_allowed": trade.get("contracts_allowed"),
        "event_risk": trade.get("event_risk"),
        "reason": trade.get("reason"),
        "trade_state": "OPEN_CANDIDATE" if trade.get("status") == "APPROVED" else "BLOCKED",
        "realized_pnl": None,
        "outcome": None
    }


def log_journal_entry(trade):
    entry = create_journal_entry(trade)

    with open(JOURNAL_FILE, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=entry.keys())

        if file.tell() == 0:
            writer.writeheader()

        writer.writerow(entry)

    return entry