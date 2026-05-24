import csv
from datetime import datetime


PAPER_TRADES_FILE = "paper_trades.csv"


def create_paper_trade(trade):
    return {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ticker": trade.get("ticker"),
        "strategy": trade.get("strategy"),
        "status": "OPEN" if trade.get("status") == "APPROVED" else "NOT_OPENED",
        "entry_dte": trade.get("dte"),
        "current_dte": trade.get("dte"),
        "estimated_credit": trade.get("estimated_credit"),
        "estimated_debit": trade.get("estimated_debit"),
        "estimated_max_loss": trade.get("estimated_max_loss"),
        "estimated_max_profit": trade.get("estimated_max_profit"),
        "contracts_allowed": trade.get("contracts_allowed"),
        "entry_value": trade.get("estimated_credit") or trade.get("estimated_debit"),
        "current_value": trade.get("estimated_credit") or trade.get("estimated_debit"),
        "profit_target_percent": 50,
        "stop_loss_multiple": 2,
        "exit_before_dte": 21,
        "paper_state": "ACTIVE" if trade.get("status") == "APPROVED" else "SKIPPED",
        "exit_reason": None,
        "realized_pnl": None,
        "closed_at": None
    }


def log_paper_trade(trade):
    paper_trade = create_paper_trade(trade)

    with open(PAPER_TRADES_FILE, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=paper_trade.keys())

        if file.tell() == 0:
            writer.writeheader()

        writer.writerow(paper_trade)

    return paper_trade