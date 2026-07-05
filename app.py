#!/usr/bin/env python3
"""
Runtime Engine — Web app (Streamlit)
------------------------------------
Thin web wrapper around the existing SPY options engine. It REUSES the project's
modules (data, strategy, scanners, greeks, risk) exactly as-is and mirrors the
orchestration in main.py — but it RETURNS a result dict for the web UI instead of
printing, and it SKIPS the CSV logging / paper-trade writes (those can't run on a
read-only cloud filesystem, and this is a read-only research view).

Data source: Yahoo Finance (yfinance) — free, no credentials. Schwab is only a
manual-review note in the output, never an API dependency.
"""

import datetime
import streamlit as st

from config import ACCOUNT_SIZE, RISK_PER_TRADE
from data_provider import get_spy_data
from strategy import get_trend, choose_strategy
from risk_manager import (
    calculate_max_risk,
    approve_trade,
    approve_spread_risk,
    calculate_contract_quantity,
)
from trade_generator import generate_trade
from trade_manager import generate_trade_management
from event_filter import event_risk_check
from time_filter import time_filter_check
from greeks_engine import estimate_option_greeks
from options_scanner import (
    find_iron_condor,
    find_put_credit_spread,
    find_call_credit_spread,
    get_search_summary,
)
from debit_scanner import (
    find_call_debit_spread,
    find_put_debit_spread,
    get_debit_search_summary,
)
from volatility_engine import (
    get_vix_value,
    classify_volatility,
    calculate_vix_rank,
    classify_iv_environment,
)

st.set_page_config(page_title="Runtime Engine — SPY Options Scanner", page_icon="⚙️", layout="wide")


# ─────────────────────────────────────────────────────────
# Optional password gate (set APP_PASSWORD in Streamlit secrets to enable)
# ─────────────────────────────────────────────────────────
def check_password() -> bool:
    try:
        expected = st.secrets["APP_PASSWORD"]
    except Exception:
        return True
    if st.session_state.get("authed"):
        return True
    pw = st.text_input("Password", type="password")
    if pw:
        if pw == expected:
            st.session_state["authed"] = True
            return True
        st.error("Incorrect password.")
    return False


if not check_password():
    st.stop()


# ─────────────────────────────────────────────────────────
# Greeks (copied from main.py.attach_greeks — same logic)
# ─────────────────────────────────────────────────────────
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
            "call", float(spot), float(trade["long_call"]), int(dte), implied_volatility)
    if "short_call" in trade:
        greeks["short_call_greeks"] = estimate_option_greeks(
            "call", float(spot), float(trade["short_call"]), int(dte), implied_volatility)
    if "long_put" in trade:
        greeks["long_put_greeks"] = estimate_option_greeks(
            "put", float(spot), float(trade["long_put"]), int(dte), implied_volatility)
    if "short_put" in trade:
        greeks["short_put_greeks"] = estimate_option_greeks(
            "put", float(spot), float(trade["short_put"]), int(dte), implied_volatility)
    trade["estimated_greeks"] = greeks
    return trade


# ─────────────────────────────────────────────────────────
# Engine run (mirrors main.main(), minus CSV/paper logging)
# ─────────────────────────────────────────────────────────
def _base(status, recommendation, reason, **extra):
    d = {
        "status": status, "recommendation": recommendation, "reason": reason,
        "ticker": "SPY", "trend": None, "strategy": None, "vix": None,
        "vix_rank": None, "iv_environment": None, "volatility_regime": None,
        "event_risk": None, "time_risk": None, "max_risk_allowed": None,
    }
    d.update(extra)
    return d


def run_engine():
    event_status = event_risk_check()
    time_status = time_filter_check()

    if event_status["event_block"]:
        return _base("BLOCKED", "SKIP TRADE — macro event risk", event_status["event_reason"],
                     event_risk=event_status["event_risk"], time_risk=time_status["time_risk"])
    if time_status["time_block"]:
        return _base("BLOCKED", "SKIP TRADE — time filter", time_status["time_reason"],
                     event_risk=event_status["event_risk"], time_risk=time_status["time_risk"])

    data = get_spy_data()
    if data is None or data.empty:
        return _base("NO DATA", "NO ACTION", "SPY market data unavailable")

    latest = data.iloc[-1]
    vix_value = get_vix_value()
    vix_rank = calculate_vix_rank()
    iv_environment = classify_iv_environment(vix_rank)
    volatility_regime = classify_volatility(vix_value)

    trend = get_trend(latest)
    strategy = choose_strategy(trend, vix_rank, volatility_regime)
    max_risk = calculate_max_risk(ACCOUNT_SIZE, RISK_PER_TRADE)

    meta = dict(trend=trend, strategy=strategy, vix=vix_value, vix_rank=vix_rank,
                iv_environment=iv_environment, volatility_regime=volatility_regime,
                event_risk=event_status["event_risk"], time_risk=time_status["time_risk"],
                max_risk_allowed=max_risk)

    if not approve_trade(strategy, max_risk):
        return _base("BLOCKED", "NO ACTION", "strategy or base risk blocked", **meta)

    trade = generate_trade(strategy, trend, max_risk)
    trade.update(meta)

    scanners = {
        "IRON CONDOR": (find_iron_condor, get_search_summary),
        "PUT CREDIT SPREAD": (find_put_credit_spread, get_search_summary),
        "CALL CREDIT SPREAD": (find_call_credit_spread, get_search_summary),
        "CALL DEBIT SPREAD": (find_call_debit_spread, get_debit_search_summary),
        "PUT DEBIT SPREAD": (find_put_debit_spread, get_debit_search_summary),
    }
    if strategy not in scanners:
        return _base("BLOCKED", "NO ACTION", f"{strategy} scanner not implemented yet", **meta)

    finder, summarizer = scanners[strategy]
    spread = finder(max_risk_allowed=max_risk)
    search_summary = summarizer()

    if spread is None:
        d = _base("BLOCKED", "NO VALID SETUP", f"no risk-approved {strategy.lower()} found", **meta)
        d["search_summary"] = search_summary
        return d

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
    return trade


# ─────────────────────────────────────────────────────────
# UI
# ─────────────────────────────────────────────────────────
st.title("⚙️ Runtime Engine — SPY Options Scanner")
st.caption("Reads SPY trend + VIX/IV, auto-selects a strategy, scans Yahoo option chains, and "
           "surfaces a risk-checked candidate. Free public data; no broker connection.")

with st.expander("Engine settings", expanded=False):
    st.write(
        f"- **Account size:** ${ACCOUNT_SIZE:,}\n"
        f"- **Risk per trade:** {RISK_PER_TRADE*100:.0f}%  → max risk ${calculate_max_risk(ACCOUNT_SIZE, RISK_PER_TRADE):,.0f}\n"
        f"- **Underlying:** SPY  ·  strategy is chosen automatically from trend + IV\n"
        f"- Settings live in `config.py` in the repo."
    )

_STATUS_STYLE = {"APPROVED": ("🟢", "success"), "BLOCKED": ("🔴", "error"),
                 "NO DATA": ("⚪", "warning"), "NO VALID SETUP": ("🟡", "warning")}


def render(trade):
    status = trade.get("status", "")
    emoji, _ = _STATUS_STYLE.get(status, ("⚪", "info"))
    st.markdown(f"### {emoji} {status} — {trade.get('recommendation', '')}")
    if trade.get("reason"):
        st.caption(str(trade["reason"]))

    c = st.columns(4)
    c[0].metric("Trend", trade.get("trend") or "—")
    c[1].metric("Strategy", trade.get("strategy") or "—")
    c[2].metric("VIX", f"{trade.get('vix')}" if trade.get("vix") is not None else "—")
    c[3].metric("Max risk", f"${trade.get('max_risk_allowed'):,.0f}" if trade.get("max_risk_allowed") else "—")

    if status == "APPROVED":
        st.subheader("Trade structure")
        rows = [("Expiration", "expiration"), ("DTE", "dte"), ("Spot", "current_price"),
                ("Short put", "short_put"), ("Long put", "long_put"),
                ("Short call", "short_call"), ("Long call", "long_call"),
                ("Credit", "estimated_credit"), ("Debit", "estimated_debit"),
                ("Max loss", "estimated_max_loss"), ("Max profit", "estimated_max_profit"),
                ("Spread width", "spread_width"), ("Contracts allowed", "contracts_allowed")]
        st.table({"Field": [lbl for lbl, k in rows if k in trade],
                  "Value": [trade[k] for lbl, k in rows if k in trade]})

        if trade.get("estimated_greeks"):
            st.subheader("Estimated greeks")
            for leg, values in trade["estimated_greeks"].items():
                st.write(f"**{leg}:** {values}")

        mp = trade.get("management_plan")
        if mp:
            st.subheader("Trade management")
            st.write(f"- Take profit: {mp.get('profit_target_percent')}%")
            st.write(f"- Stop loss: {mp.get('stop_loss_multiple')}x credit")
            st.write(f"- Exit before DTE: {mp.get('exit_before_dte')}")
        st.info("Review manually in Schwab before placing. This tool never executes trades.")

    if trade.get("search_summary"):
        with st.expander("Search summary"):
            st.json(trade["search_summary"])


if st.button("Run engine", type="primary"):
    with st.status("Reading market, scanning option chains…", expanded=True) as status_box:
        try:
            result = run_engine()
            status_box.update(label="Scan complete", state="complete", expanded=False)
        except Exception as e:
            status_box.update(label="Scan failed", state="error")
            st.error(f"Something went wrong: {e}")
            result = None
    if result:
        render(result)

st.divider()
st.caption(
    "Runtime Engine is a personal research / process-validation tool. It does not provide "
    "financial advice, predictions, or trade recommendations, and never executes trades. "
    f"© {datetime.datetime.now().year} DoughM8."
)
