import csv
from collections import Counter


JOURNAL_FILE = "trade_journal.csv"
LIFECYCLE_FILE = "trade_lifecycle.csv"


def load_csv_file(filename):
    rows = []

    try:
        with open(filename, "r", newline="") as file:
            reader = csv.DictReader(file)

            for row in reader:
                rows.append(row)

    except FileNotFoundError:
        return []

    return rows


def load_journal():
    return load_csv_file(JOURNAL_FILE)


def load_lifecycle():
    return load_csv_file(LIFECYCLE_FILE)


def calculate_drawdown(realized_pnls):
    equity = 0
    peak = 0
    max_drawdown = 0
    equity_curve = []

    for pnl in realized_pnls:
        equity += pnl
        equity_curve.append(round(equity, 2))

        if equity > peak:
            peak = equity

        drawdown = peak - equity

        if drawdown > max_drawdown:
            max_drawdown = drawdown

    return {
        "ending_equity": round(equity, 2),
        "peak_equity": round(peak, 2),
        "max_drawdown": round(max_drawdown, 2),
        "equity_curve": equity_curve
    }


def calculate_realized_metrics():
    lifecycle = load_lifecycle()

    closed_trades = [
        row for row in lifecycle
        if row.get("trade_state") == "CLOSED"
    ]

    wins = 0
    losses = 0
    realized_pnls = []
    winning_pnls = []
    losing_pnls = []

    for trade in closed_trades:
        pnl = trade.get("realized_pnl")

        if pnl in [None, ""]:
            continue

        try:
            pnl = float(pnl)
            realized_pnls.append(pnl)

            if pnl > 0:
                wins += 1
                winning_pnls.append(pnl)
            else:
                losses += 1
                losing_pnls.append(abs(pnl))

        except:
            pass

    total_realized = round(sum(realized_pnls), 2) if realized_pnls else 0

    average_realized = (
        round(total_realized / len(realized_pnls), 2)
        if realized_pnls else 0
    )

    win_rate = (
        round((wins / len(realized_pnls)) * 100, 2)
        if realized_pnls else 0
    )

    average_win = (
        round(sum(winning_pnls) / len(winning_pnls), 2)
        if winning_pnls else 0
    )

    average_loss = (
        round(sum(losing_pnls) / len(losing_pnls), 2)
        if losing_pnls else 0
    )

    expectancy = (
        round(
            ((win_rate / 100) * average_win)
            - ((1 - (win_rate / 100)) * average_loss),
            2
        )
        if realized_pnls else 0
    )

    gross_profit = sum(winning_pnls)
    gross_loss = sum(losing_pnls)

    profit_factor = (
        round(gross_profit / gross_loss, 2)
        if gross_loss > 0
        else float("inf") if gross_profit > 0 else 0
    )

    drawdown = calculate_drawdown(realized_pnls)

    return {
        "closed_trades": len(closed_trades),
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "total_realized_pnl": total_realized,
        "average_realized_pnl": average_realized,
        "average_win": average_win,
        "average_loss": average_loss,
        "expectancy": expectancy,
        "profit_factor": profit_factor,
        "ending_equity": drawdown["ending_equity"],
        "peak_equity": drawdown["peak_equity"],
        "max_drawdown": drawdown["max_drawdown"],
        "equity_curve": drawdown["equity_curve"]
    }


def summarize_performance():
    journal = load_journal()

    if not journal:
        return {
            "total_trades": 0,
            "approved_trades": 0,
            "blocked_trades": 0,
            "strategy_breakdown": {},
            "average_max_loss": 0,
            "realized_metrics": calculate_realized_metrics()
        }

    approved = [
        row for row in journal
        if row["status"] == "APPROVED"
    ]

    blocked = [
        row for row in journal
        if row["status"] == "BLOCKED"
    ]

    strategy_counts = Counter(
        row["strategy"]
        for row in journal
        if row["strategy"]
    )

    losses = []

    for row in approved:
        value = row.get("estimated_max_loss")

        if value not in [None, ""]:
            try:
                losses.append(float(value))
            except:
                pass

    average_max_loss = (
        round(sum(losses) / len(losses), 2)
        if losses else 0
    )

    return {
        "total_trades": len(journal),
        "approved_trades": len(approved),
        "blocked_trades": len(blocked),
        "strategy_breakdown": dict(strategy_counts),
        "average_max_loss": average_max_loss,
        "realized_metrics": calculate_realized_metrics()
    }


def print_performance_summary():
    stats = summarize_performance()

    print("\n==============================")
    print("PERFORMANCE SUMMARY")
    print("==============================\n")

    print(f"Total Trades: {stats['total_trades']}")
    print(f"Approved Trades: {stats['approved_trades']}")
    print(f"Blocked Trades: {stats['blocked_trades']}")
    print(f"Average Max Loss: {stats['average_max_loss']}")

    print("\n--- Strategy Breakdown ---")

    for strategy, count in stats["strategy_breakdown"].items():
        print(f"{strategy}: {count}")

    realized = stats["realized_metrics"]

    print("\n--- Realized Performance ---")
    print(f"Closed Trades: {realized['closed_trades']}")
    print(f"Wins: {realized['wins']}")
    print(f"Losses: {realized['losses']}")
    print(f"Win Rate: {realized['win_rate']}%")
    print(f"Total Realized P/L: {realized['total_realized_pnl']}")
    print(f"Average Realized P/L: {realized['average_realized_pnl']}")
    print(f"Average Win: {realized['average_win']}")
    print(f"Average Loss: {realized['average_loss']}")
    print(f"Expectancy: {realized['expectancy']}")
    print(f"Profit Factor: {realized['profit_factor']}")

    print("\n--- Drawdown ---")
    print(f"Ending Equity: {realized['ending_equity']}")
    print(f"Peak Equity: {realized['peak_equity']}")
    print(f"Max Drawdown: {realized['max_drawdown']}")
    print(f"Equity Curve: {realized['equity_curve']}")

    print("\n==============================\n")