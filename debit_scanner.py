import yfinance as yf
from datetime import datetime
from config import SPREAD_WIDTHS_TO_TEST
from liquidity_filter import score_option_row, liquidity_is_acceptable

MIN_DISTANCE_FROM_PRICE = 5
MAX_BID_ASK_SPREAD = 0.15
MAX_DEBIT = 2.00
TARGET_DELTA_MIN = 0.25
TARGET_DELTA_MAX = 0.40

last_debit_search_summary = {
    "candidates_checked": 0,
    "rejected_for_delta": 0,
    "rejected_for_liquidity": 0,
    "rejected_for_debit": 0,
    "rejected_for_risk": 0,
    "best_rejected_candidate": None,
}


def reset_debit_search_summary():
    global last_debit_search_summary
    last_debit_search_summary = {
        "candidates_checked": 0,
        "rejected_for_delta": 0,
        "rejected_for_liquidity": 0,
        "rejected_for_debit": 0,
        "rejected_for_risk": 0,
        "best_rejected_candidate": None,
    }


def get_debit_search_summary():
    return last_debit_search_summary


def save_rejected_candidate(candidate):
    best = last_debit_search_summary["best_rejected_candidate"]

    if best is None:
        last_debit_search_summary["best_rejected_candidate"] = candidate
        return

    if candidate.get("diagnostic_score", 0) > best.get("diagnostic_score", 0):
        last_debit_search_summary["best_rejected_candidate"] = candidate


def get_target_expiration(ticker="SPY", min_dte=30, max_dte=45):
    stock = yf.Ticker(ticker)
    today = datetime.today().date()

    for exp in stock.options:
        exp_date = datetime.strptime(exp, "%Y-%m-%d").date()
        dte = (exp_date - today).days
        if min_dte <= dte <= max_dte:
            return exp, dte

    return None, None


def get_mid_price(row):
    bid = float(row.get("bid", 0))
    ask = float(row.get("ask", 0))

    if bid <= 0 or ask <= 0:
        return None

    return round((bid + ask) / 2, 2)


def approximate_delta(current_price, strike):
    distance_percent = abs(current_price - strike) / current_price

    if distance_percent <= 0.01:
        return 0.50
    if distance_percent <= 0.02:
        return 0.35
    if distance_percent <= 0.03:
        return 0.25
    if distance_percent <= 0.05:
        return 0.15

    return 0.05


def delta_is_valid(delta_value):
    return TARGET_DELTA_MIN <= delta_value <= TARGET_DELTA_MAX


def get_current_price(stock):
    history = stock.history(period="1d")

    if history.empty:
        return None

    return float(history["Close"].iloc[-1])


def calculate_candidate_score(candidate):
    liquidity_score = 0

    for key in [
        "long_call_liquidity",
        "short_call_liquidity",
        "long_put_liquidity",
        "short_put_liquidity",
    ]:
        value = candidate.get(key)
        if value:
            liquidity_score += float(value.get("liquidity_score", 0))

    max_profit = float(candidate.get("estimated_max_profit", 0))
    max_loss = float(candidate.get("estimated_max_loss", 1))
    debit = float(candidate.get("estimated_debit", 0))
    spread_width = float(candidate.get("spread_width", 0))

    reward_risk = max_profit / max_loss if max_loss > 0 else 0

    score = (
        liquidity_score
        + reward_risk * 20
        + spread_width * 5
        - debit * 5
    )

    return round(score, 2)


def build_rejected_candidate(
    strategy,
    expiration,
    dte,
    current_price,
    long_strike,
    short_strike,
    estimated_delta,
    rejection_reason,
    long_liquidity=None,
    short_liquidity=None,
    bid_ask_spread=None,
    debit=None,
    max_risk=None,
    max_profit=None,
    spread_width=None,
):
    score = 0

    if TARGET_DELTA_MIN <= estimated_delta <= TARGET_DELTA_MAX:
        score += 40
    else:
        score += max(0, 30 - abs(estimated_delta - 0.30) * 100)

    if long_liquidity:
        score += min(float(long_liquidity.get("liquidity_score", 0)), 40)

    if short_liquidity:
        score += min(float(short_liquidity.get("liquidity_score", 0)), 40)

    return {
        "strategy": strategy,
        "expiration": expiration,
        "dte": dte,
        "current_price": round(current_price, 2),
        "long_strike": long_strike,
        "short_strike": short_strike,
        "estimated_delta": estimated_delta,
        "estimated_debit": debit,
        "estimated_max_loss": max_risk,
        "estimated_max_profit": max_profit,
        "spread_width": spread_width,
        "bid_ask_spread": bid_ask_spread,
        "long_liquidity": long_liquidity,
        "short_liquidity": short_liquidity,
        "rejection_reason": rejection_reason,
        "diagnostic_score": round(score, 2),
    }


def validate_debit_candidate(candidate, max_risk_allowed):
    debit = candidate["estimated_debit"]
    max_risk = candidate["estimated_max_loss"]
    max_profit = candidate["estimated_max_profit"]

    if debit <= 0 or debit > MAX_DEBIT:
        last_debit_search_summary["rejected_for_debit"] += 1
        candidate["rejection_reason"] = "DEBIT TOO HIGH OR INVALID"
        save_rejected_candidate(candidate)
        return False

    if max_profit <= 0:
        candidate["rejection_reason"] = "NO POSITIVE MAX PROFIT"
        save_rejected_candidate(candidate)
        return False

    if max_risk_allowed is not None and max_risk > max_risk_allowed:
        last_debit_search_summary["rejected_for_risk"] += 1
        candidate["rejection_reason"] = f"RISK TOO HIGH: {max_risk} > {max_risk_allowed}"
        save_rejected_candidate(candidate)
        return False

    return True


def find_call_debit_spread(ticker="SPY", spread_width=None, max_risk_allowed=None):
    reset_debit_search_summary()

    stock = yf.Ticker(ticker)
    expiration, dte = get_target_expiration(ticker)

    if expiration is None:
        return None

    current_price = get_current_price(stock)

    if current_price is None:
        return None

    chain = stock.option_chain(expiration)
    calls = chain.calls.copy()
    calls = calls[calls["strike"] >= current_price + MIN_DISTANCE_FROM_PRICE]
    calls = calls.sort_values("strike", ascending=True)

    widths = SPREAD_WIDTHS_TO_TEST if spread_width is None else [spread_width]
    valid_candidates = []

    for width in widths:
        for _, long_call in calls.iterrows():
            last_debit_search_summary["candidates_checked"] += 1

            long_strike = float(long_call["strike"])
            short_strike = long_strike + width
            estimated_delta = approximate_delta(current_price, long_strike)

            if not delta_is_valid(estimated_delta):
                last_debit_search_summary["rejected_for_delta"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "CALL DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "DELTA OUTSIDE TARGET RANGE",
                        spread_width=width,
                    )
                )
                continue

            long_liquidity = score_option_row(long_call, ticker)

            if not liquidity_is_acceptable(long_call, ticker):
                last_debit_search_summary["rejected_for_liquidity"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "CALL DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "LONG LEG LIQUIDITY FAILED",
                        long_liquidity=long_liquidity,
                        spread_width=width,
                    )
                )
                continue

            short_calls = calls[calls["strike"] == short_strike]

            if short_calls.empty:
                continue

            short_call = short_calls.iloc[0]
            short_liquidity = score_option_row(short_call, ticker)

            if not liquidity_is_acceptable(short_call, ticker):
                last_debit_search_summary["rejected_for_liquidity"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "CALL DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "SHORT LEG LIQUIDITY FAILED",
                        long_liquidity=long_liquidity,
                        short_liquidity=short_liquidity,
                        spread_width=width,
                    )
                )
                continue

            long_mid = get_mid_price(long_call)
            short_mid = get_mid_price(short_call)

            if long_mid is None or short_mid is None:
                continue

            bid_ask_spread = round(float(long_call["ask"]) - float(long_call["bid"]), 2)

            if bid_ask_spread > MAX_BID_ASK_SPREAD:
                last_debit_search_summary["rejected_for_liquidity"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "CALL DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "BID/ASK SPREAD TOO WIDE",
                        long_liquidity=long_liquidity,
                        short_liquidity=short_liquidity,
                        bid_ask_spread=bid_ask_spread,
                        spread_width=width,
                    )
                )
                continue

            debit = round(long_mid - short_mid, 2)
            max_risk = round(debit * 100, 2)
            max_profit = round((width - debit) * 100, 2)

            candidate = {
                "expiration": expiration,
                "dte": dte,
                "strategy": "CALL DEBIT SPREAD",
                "current_price": round(current_price, 2),
                "long_call": long_strike,
                "short_call": short_strike,
                "estimated_call_delta": estimated_delta,
                "estimated_debit": debit,
                "estimated_max_loss": max_risk,
                "estimated_max_profit": max_profit,
                "spread_width": width,
                "call_bid_ask_spread": bid_ask_spread,
                "long_call_liquidity": long_liquidity,
                "short_call_liquidity": short_liquidity,
                "search_mode": "CALL DEBIT BEST-LIQUIDITY SEARCH",
                "instruction": "Review manually in Schwab before placing.",
            }

            candidate["candidate_score"] = calculate_candidate_score(candidate)

            if validate_debit_candidate(candidate, max_risk_allowed):
                valid_candidates.append(candidate)

    if not valid_candidates:
        return None

    valid_candidates.sort(
        key=lambda item: item.get("candidate_score", 0),
        reverse=True,
    )

    return valid_candidates[0]


def find_put_debit_spread(ticker="SPY", spread_width=None, max_risk_allowed=None):
    reset_debit_search_summary()

    stock = yf.Ticker(ticker)
    expiration, dte = get_target_expiration(ticker)

    if expiration is None:
        return None

    current_price = get_current_price(stock)

    if current_price is None:
        return None

    chain = stock.option_chain(expiration)
    puts = chain.puts.copy()
    puts = puts[puts["strike"] <= current_price - MIN_DISTANCE_FROM_PRICE]
    puts = puts.sort_values("strike", ascending=False)

    widths = SPREAD_WIDTHS_TO_TEST if spread_width is None else [spread_width]
    valid_candidates = []

    for width in widths:
        for _, long_put in puts.iterrows():
            last_debit_search_summary["candidates_checked"] += 1

            long_strike = float(long_put["strike"])
            short_strike = long_strike - width
            estimated_delta = approximate_delta(current_price, long_strike)

            if not delta_is_valid(estimated_delta):
                last_debit_search_summary["rejected_for_delta"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "PUT DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "DELTA OUTSIDE TARGET RANGE",
                        spread_width=width,
                    )
                )
                continue

            long_liquidity = score_option_row(long_put, ticker)

            if not liquidity_is_acceptable(long_put, ticker):
                last_debit_search_summary["rejected_for_liquidity"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "PUT DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "LONG LEG LIQUIDITY FAILED",
                        long_liquidity=long_liquidity,
                        spread_width=width,
                    )
                )
                continue

            short_puts = puts[puts["strike"] == short_strike]

            if short_puts.empty:
                continue

            short_put = short_puts.iloc[0]
            short_liquidity = score_option_row(short_put, ticker)

            if not liquidity_is_acceptable(short_put, ticker):
                last_debit_search_summary["rejected_for_liquidity"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "PUT DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "SHORT LEG LIQUIDITY FAILED",
                        long_liquidity=long_liquidity,
                        short_liquidity=short_liquidity,
                        spread_width=width,
                    )
                )
                continue

            long_mid = get_mid_price(long_put)
            short_mid = get_mid_price(short_put)

            if long_mid is None or short_mid is None:
                continue

            bid_ask_spread = round(float(long_put["ask"]) - float(long_put["bid"]), 2)

            if bid_ask_spread > MAX_BID_ASK_SPREAD:
                last_debit_search_summary["rejected_for_liquidity"] += 1
                save_rejected_candidate(
                    build_rejected_candidate(
                        "PUT DEBIT SPREAD",
                        expiration,
                        dte,
                        current_price,
                        long_strike,
                        short_strike,
                        estimated_delta,
                        "BID/ASK SPREAD TOO WIDE",
                        long_liquidity=long_liquidity,
                        short_liquidity=short_liquidity,
                        bid_ask_spread=bid_ask_spread,
                        spread_width=width,
                    )
                )
                continue

            debit = round(long_mid - short_mid, 2)
            max_risk = round(debit * 100, 2)
            max_profit = round((width - debit) * 100, 2)

            candidate = {
                "expiration": expiration,
                "dte": dte,
                "strategy": "PUT DEBIT SPREAD",
                "current_price": round(current_price, 2),
                "long_put": long_strike,
                "short_put": short_strike,
                "estimated_put_delta": estimated_delta,
                "estimated_debit": debit,
                "estimated_max_loss": max_risk,
                "estimated_max_profit": max_profit,
                "spread_width": width,
                "put_bid_ask_spread": bid_ask_spread,
                "long_put_liquidity": long_liquidity,
                "short_put_liquidity": short_liquidity,
                "search_mode": "PUT DEBIT BEST-LIQUIDITY SEARCH",
                "instruction": "Review manually in Schwab before placing.",
            }

            candidate["candidate_score"] = calculate_candidate_score(candidate)

            if validate_debit_candidate(candidate, max_risk_allowed):
                valid_candidates.append(candidate)

    if not valid_candidates:
        return None

    valid_candidates.sort(
        key=lambda item: item.get("candidate_score", 0),
        reverse=True,
    )

    return valid_candidates[0]