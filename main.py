import csv

from config import ACCOUNT_SIZE, RISK_PER_TRADE, IV_RANK
from data_provider import get_spy_data
from strategy import get_trend, choose_strategy
from risk_manager import calculate_max_risk, approve_trade, approve_spread_risk, calculate_contract_quantity
from trade_generator import generate_trade
from trade_manager import generate_trade_management
from event_filter import event_risk_check
from time_filter import time_filter_check
from journal import log_journal_entry
from lifecycle import log_lifecycle_record
from performance import print_performance_summary
from paper_trader import log_paper_trade
from paper_summary import print_paper_summary
from greeks_engine import estimate_option_greeks

from options_scanner import (
    find_iron_condor,
    find_put_credit_spread,
    find_call_credit_spread,
    get_search_summary
)

from debit_scanner import (
    find_call_debit_spread,
    find_put_debit_spread,
    get_debit_search_summary
)

from volatility_engine import (
    get_vix_value,
    classify_volatility,
    calculate_vix_rank,
    classify_iv_environment
)


def log_trade(trade):
    with open("trade_log.csv", "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=trade.keys())
        if file.tell() == 0:
            writer.writeheader()
        writer.writerow(trade)


def save_outputs(trade):
    log_trade(trade)
    log_journal_entry(trade)
    log_lifecycle_record(trade)

    if trade.get("status") == "APPROVED":
        log_paper_trade(trade)


def attach_greeks(trade):
    spot = trade.get("current_price")
    dte = trade.get("dte")
    vix = trade.get("vix")

    if spot is None or dte is None or vix is None:
        return trade

    implied_volatility = float(vix) / 100
    greeks = {}

    if "long_call" in trade:
        greeks["long_call_greeks"] = estimate_option_greeks(
            "call", float(spot), float(trade["long_call"]), int(dte), implied_volatility
        )

    if "short_call" in trade:
        greeks["short_call_greeks"] = estimate_option_greeks(
            "call", float(spot), float(trade["short_call"]), int(dte), implied_volatility
        )

    if "long_put" in trade:
        greeks["long_put_greeks"] = estimate_option_greeks(
            "put", float(spot), float(trade["long_put"]), int(dte), implied_volatility
        )

    if "short_put" in trade:
        greeks["short_put_greeks"] = estimate_option_greeks(
            "put", float(spot), float(trade["short_put"]), int(dte), implied_volatility
        )

    trade["estimated_greeks"] = greeks
    return trade


def print_report(trade):
    print("\n==============================")
    print("SPY TRADE REPORT")
    print("==============================\n")

    for key in [
        "status", "recommendation", "reason", "ticker", "trend",
        "strategy", "vix", "vix_rank", "iv_environment",
        "volatility_regime", "event_risk", "time_risk",
        "max_risk_allowed"
    ]:
        print(f"{key}: {trade.get(key)}")

    if trade.get("status") == "APPROVED":
        print("\n--- Trade Structure ---")
        for key in [
            "expiration", "dte", "current_price",
            "long_call", "short_call", "long_put", "short_put",
            "estimated_debit", "estimated_credit",
            "estimated_max_loss", "estimated_max_profit",
            "spread_width", "contracts_allowed"
        ]:
            if key in trade:
                print(f"{key}: {trade.get(key)}")

    if trade.get("estimated_greeks"):
        print("\n--- Estimated Greeks ---")
        for leg, values in trade["estimated_greeks"].items():
            print(f"{leg}: {values}")

    summary = trade.get("search_summary")

    if summary:
        print("\n--- Search Summary ---")
        for key, value in summary.items():
            print(f"{key}: {value}")

    if trade.get("management_plan"):
        management = trade["management_plan"]
        print("\n--- Trade Management ---")
        print(f"Take Profit: {management.get('profit_target_percent')}%")
        print(f"Stop Loss: {management.get('stop_loss_multiple')}x credit")
        print(f"Exit Before DTE: {management.get('exit_before_dte')}")

    print("\n==============================\n")


def main():
    event_status = event_risk_check()
    time_status = time_filter_check()

    if event_status["event_block"]:
        blocked = {
            "status": "BLOCKED",
            "recommendation": "SKIP TRADE — macro event risk",
            "reason": event_status["event_reason"],
            "ticker": "SPY",
            "trend": None,
            "strategy": None,
            "vix": None,
            "vix_rank": None,
            "iv_environment": None,
            "volatility_regime": None,
            "event_risk": event_status["event_risk"],
            "time_risk": time_status["time_risk"],
            "max_risk_allowed": None
        }

        save_outputs(blocked)
        print_report(blocked)
        print_performance_summary()
        print_paper_summary()
        return

    if time_status["time_block"]:
        blocked = {
            "status": "BLOCKED",
            "recommendation": "SKIP TRADE — time filter",
            "reason": time_status["time_reason"],
            "ticker": "SPY",
            "trend": None,
            "strategy": None,
            "vix": None,
            "vix_rank": None,
            "iv_environment": None,
            "volatility_regime": None,
            "event_risk": event_status["event_risk"],
            "time_risk": time_status["time_risk"],
            "max_risk_allowed": None
        }

        save_outputs(blocked)
        print_report(blocked)
        print_performance_summary()
        print_paper_summary()
        return

    data = get_spy_data()

    if data is None or data.empty:
        print("\nNO DATA — SPY market data unavailable.\n")
        return

    latest = data.iloc[-1]

    vix_value = get_vix_value()
    vix_rank = calculate_vix_rank()
    iv_environment = classify_iv_environment(vix_rank)
    volatility_regime = classify_volatility(vix_value)

    trend = get_trend(latest)
    strategy = choose_strategy(trend, vix_rank, volatility_regime)
    max_risk = calculate_max_risk(ACCOUNT_SIZE, RISK_PER_TRADE)

    if not approve_trade(strategy, max_risk):
        blocked = {
            "status": "BLOCKED",
            "recommendation": "NO ACTION",
            "reason": "strategy or base risk blocked",
            "ticker": "SPY",
            "trend": trend,
            "strategy": strategy,
            "vix": vix_value,
            "vix_rank": vix_rank,
            "iv_environment": iv_environment,
            "volatility_regime": volatility_regime,
            "event_risk": event_status["event_risk"],
            "time_risk": time_status["time_risk"],
            "max_risk_allowed": max_risk
        }

        save_outputs(blocked)
        print_report(blocked)
        print_performance_summary()
        print_paper_summary()
        return

    trade = generate_trade(strategy, trend, max_risk)

    trade["vix"] = vix_value
    trade["vix_rank"] = vix_rank
    trade["iv_environment"] = iv_environment
    trade["volatility_regime"] = volatility_regime
    trade["event_risk"] = event_status["event_risk"]
    trade["time_risk"] = time_status["time_risk"]
    trade["max_risk_allowed"] = max_risk

    spread = None
    search_summary = None

    if strategy == "IRON CONDOR":
        spread = find_iron_condor(max_risk_allowed=max_risk)
        search_summary = get_search_summary()
    elif strategy == "PUT CREDIT SPREAD":
        spread = find_put_credit_spread(max_risk_allowed=max_risk)
        search_summary = get_search_summary()
    elif strategy == "CALL CREDIT SPREAD":
        spread = find_call_credit_spread(max_risk_allowed=max_risk)
        search_summary = get_search_summary()
    elif strategy == "CALL DEBIT SPREAD":
        spread = find_call_debit_spread(max_risk_allowed=max_risk)
        search_summary = get_debit_search_summary()
    elif strategy == "PUT DEBIT SPREAD":
        spread = find_put_debit_spread(max_risk_allowed=max_risk)
        search_summary = get_debit_search_summary()
    else:
        blocked = {
            "status": "BLOCKED",
            "recommendation": "NO ACTION",
            "reason": f"{strategy} scanner not implemented yet",
            "ticker": "SPY",
            "trend": trend,
            "strategy": strategy,
            "vix": vix_value,
            "vix_rank": vix_rank,
            "iv_environment": iv_environment,
            "volatility_regime": volatility_regime,
            "event_risk": event_status["event_risk"],
            "time_risk": time_status["time_risk"],
            "max_risk_allowed": max_risk
        }

        save_outputs(blocked)
        print_report(blocked)
        print_performance_summary()
        print_paper_summary()
        return

    if spread is None:
        blocked = {
            "status": "BLOCKED",
            "recommendation": "NO VALID SETUP",
            "reason": f"no risk-approved {strategy.lower()} found",
            "ticker": "SPY",
            "trend": trend,
            "strategy": strategy,
            "vix": vix_value,
            "vix_rank": vix_rank,
            "iv_environment": iv_environment,
            "volatility_regime": volatility_regime,
            "event_risk": event_status["event_risk"],
            "time_risk": time_status["time_risk"],
            "max_risk_allowed": max_risk,
            "search_summary": search_summary
        }

        save_outputs(blocked)
        print_report(blocked)
        print_performance_summary()
        print_paper_summary()
        return

    contracts_allowed = calculate_contract_quantity(spread, max_risk)
    risk_approved, risk_reason = approve_spread_risk(spread, max_risk)

    trade.update(spread)
    trade["max_risk_allowed"] = max_risk
    trade["contracts_allowed"] = contracts_allowed
    trade["risk_status"] = risk_reason
    trade["management_plan"] = generate_trade_management(trade)

    trade = attach_greeks(trade)

    if risk_approved:
        trade["status"] = "APPROVED"
        trade["recommendation"] = "REVIEW FOR MANUAL SCHWAB EXECUTION"
    else:
        trade["status"] = "BLOCKED"
        trade["recommendation"] = "SKIP TRADE — risk too high"

    trade["reason"] = trade.get("risk_status")
    trade["search_summary"] = search_summary

    save_outputs(trade)
    print_report(trade)
    print_performance_summary()
    print_paper_summary()


if __name__ == "__main__":
    main()