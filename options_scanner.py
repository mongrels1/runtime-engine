import yfinance as yf
from datetime import datetime
from config import SPREAD_WIDTHS_TO_TEST


MIN_DISTANCE_FROM_PRICE = 10
MAX_BID_ASK_SPREAD = 0.10
MIN_CREDIT = 0.50

TARGET_DELTA_MIN = 0.15
TARGET_DELTA_MAX = 0.25

last_search_summary = {}


def reset_search_summary():
    global last_search_summary
    last_search_summary = {
        "candidates_checked": 0,
        "rejected_for_delta": 0,
        "rejected_for_liquidity": 0,
        "rejected_for_credit": 0,
        "rejected_for_risk": 0,
        "best_rejected_candidate": None,
    }


def get_search_summary():
    return last_search_summary


def update_best_rejected_candidate(candidate):
    best = last_search_summary["best_rejected_candidate"]

    if best is None or candidate["estimated_max_loss"] < best["estimated_max_loss"]:
        last_search_summary["best_rejected_candidate"] = candidate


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


def build_credit_spread_candidate(
    strategy,
    expiration,
    dte,
    current_price,
    short_strike,
    long_strike,
    delta,
    credit,
    max_loss,
    spread_width,
    bid_ask_spread,
    side,
):
    candidate = {
        "expiration": expiration,
        "dte": dte,
        "strategy": strategy,
        "current_price": round(current_price, 2),
        "estimated_credit": credit,
        "estimated_max_loss": max_loss,
        "spread_width": spread_width,
        "distance_filter": MIN_DISTANCE_FROM_PRICE,
        "instruction": "Review manually in Schwab before placing.",
    }

    if side == "put":
        candidate["short_put"] = short_strike
        candidate["long_put"] = long_strike
        candidate["estimated_put_delta"] = delta
        candidate["put_bid_ask_spread"] = bid_ask_spread
        candidate["search_mode"] = "MULTI-WIDTH PUT CREDIT SEARCH"

    if side == "call":
        candidate["short_call"] = short_strike
        candidate["long_call"] = long_strike
        candidate["estimated_call_delta"] = delta
        candidate["call_bid_ask_spread"] = bid_ask_spread
        candidate["search_mode"] = "MULTI-WIDTH CALL CREDIT SEARCH"

    return candidate


def validate_candidate(candidate, max_risk_allowed):
    if candidate["estimated_credit"] < MIN_CREDIT:
        last_search_summary["rejected_for_credit"] += 1
        return False

    if candidate["estimated_max_loss"] <= 0:
        return False

    if max_risk_allowed is not None and candidate["estimated_max_loss"] > max_risk_allowed:
        last_search_summary["rejected_for_risk"] += 1
        candidate["rejection_reason"] = (
            f"RISK TOO HIGH: {candidate['estimated_max_loss']} > {max_risk_allowed}"
        )
        update_best_rejected_candidate(candidate)
        return False

    return True


def find_put_credit_spread(ticker="SPY", spread_width=None, max_risk_allowed=None):
    reset_search_summary()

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

    for width in widths:
        for _, short_put in puts.iterrows():
            last_search_summary["candidates_checked"] += 1

            short_strike = float(short_put["strike"])
            long_strike = short_strike - width

            estimated_delta = approximate_delta(current_price, short_strike)

            if not delta_is_valid(estimated_delta):
                last_search_summary["rejected_for_delta"] += 1
                continue

            long_puts = puts[puts["strike"] == long_strike]

            if long_puts.empty:
                continue

            long_put = long_puts.iloc[0]

            short_mid = get_mid_price(short_put)
            long_mid = get_mid_price(long_put)

            if short_mid is None or long_mid is None:
                continue

            bid_ask_spread = round(float(short_put["ask"]) - float(short_put["bid"]), 2)

            if bid_ask_spread > MAX_BID_ASK_SPREAD:
                last_search_summary["rejected_for_liquidity"] += 1
                continue

            credit = round(short_mid - long_mid, 2)
            max_loss = round((width - credit) * 100, 2)

            candidate = build_credit_spread_candidate(
                strategy="PUT CREDIT SPREAD",
                expiration=expiration,
                dte=dte,
                current_price=current_price,
                short_strike=short_strike,
                long_strike=long_strike,
                delta=estimated_delta,
                credit=credit,
                max_loss=max_loss,
                spread_width=width,
                bid_ask_spread=bid_ask_spread,
                side="put",
            )

            if validate_candidate(candidate, max_risk_allowed):
                return candidate

    return None


def find_call_credit_spread(ticker="SPY", spread_width=None, max_risk_allowed=None):
    reset_search_summary()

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

    for width in widths:
        for _, short_call in calls.iterrows():
            last_search_summary["candidates_checked"] += 1

            short_strike = float(short_call["strike"])
            long_strike = short_strike + width

            estimated_delta = approximate_delta(current_price, short_strike)

            if not delta_is_valid(estimated_delta):
                last_search_summary["rejected_for_delta"] += 1
                continue

            long_calls = calls[calls["strike"] == long_strike]

            if long_calls.empty:
                continue

            long_call = long_calls.iloc[0]

            short_mid = get_mid_price(short_call)
            long_mid = get_mid_price(long_call)

            if short_mid is None or long_mid is None:
                continue

            bid_ask_spread = round(float(short_call["ask"]) - float(short_call["bid"]), 2)

            if bid_ask_spread > MAX_BID_ASK_SPREAD:
                last_search_summary["rejected_for_liquidity"] += 1
                continue

            credit = round(short_mid - long_mid, 2)
            max_loss = round((width - credit) * 100, 2)

            candidate = build_credit_spread_candidate(
                strategy="CALL CREDIT SPREAD",
                expiration=expiration,
                dte=dte,
                current_price=current_price,
                short_strike=short_strike,
                long_strike=long_strike,
                delta=estimated_delta,
                credit=credit,
                max_loss=max_loss,
                spread_width=width,
                bid_ask_spread=bid_ask_spread,
                side="call",
            )

            if validate_candidate(candidate, max_risk_allowed):
                return candidate

    return None


def find_iron_condor(ticker="SPY", spread_width=None, max_risk_allowed=None):
    reset_search_summary()

    stock = yf.Ticker(ticker)
    expiration, dte = get_target_expiration(ticker)

    if expiration is None:
        return None

    current_price = get_current_price(stock)

    if current_price is None:
        return None

    chain = stock.option_chain(expiration)
    puts = chain.puts.copy()
    calls = chain.calls.copy()

    puts = puts[puts["strike"] <= current_price - MIN_DISTANCE_FROM_PRICE]
    calls = calls[calls["strike"] >= current_price + MIN_DISTANCE_FROM_PRICE]

    puts = puts.sort_values("strike", ascending=False)
    calls = calls.sort_values("strike", ascending=True)

    widths = SPREAD_WIDTHS_TO_TEST if spread_width is None else [spread_width]

    for width in widths:
        for _, short_put in puts.iterrows():
            short_put_strike = float(short_put["strike"])
            long_put_strike = short_put_strike - width

            estimated_put_delta = approximate_delta(current_price, short_put_strike)

            if not delta_is_valid(estimated_put_delta):
                last_search_summary["rejected_for_delta"] += 1
                continue

            long_puts = puts[puts["strike"] == long_put_strike]

            if long_puts.empty:
                continue

            long_put = long_puts.iloc[0]

            put_short_mid = get_mid_price(short_put)
            put_long_mid = get_mid_price(long_put)

            if put_short_mid is None or put_long_mid is None:
                continue

            put_bid_ask_spread = round(float(short_put["ask"]) - float(short_put["bid"]), 2)

            if put_bid_ask_spread > MAX_BID_ASK_SPREAD:
                last_search_summary["rejected_for_liquidity"] += 1
                continue

            put_credit = round(put_short_mid - put_long_mid, 2)

            for _, short_call in calls.iterrows():
                last_search_summary["candidates_checked"] += 1

                short_call_strike = float(short_call["strike"])
                long_call_strike = short_call_strike + width

                estimated_call_delta = approximate_delta(current_price, short_call_strike)

                if not delta_is_valid(estimated_call_delta):
                    last_search_summary["rejected_for_delta"] += 1
                    continue

                long_calls = calls[calls["strike"] == long_call_strike]

                if long_calls.empty:
                    continue

                long_call = long_calls.iloc[0]

                call_short_mid = get_mid_price(short_call)
                call_long_mid = get_mid_price(long_call)

                if call_short_mid is None or call_long_mid is None:
                    continue

                call_bid_ask_spread = round(float(short_call["ask"]) - float(short_call["bid"]), 2)

                if call_bid_ask_spread > MAX_BID_ASK_SPREAD:
                    last_search_summary["rejected_for_liquidity"] += 1
                    continue

                call_credit = round(call_short_mid - call_long_mid, 2)
                total_credit = round(put_credit + call_credit, 2)
                max_loss = round((width - total_credit) * 100, 2)

                candidate = {
                    "expiration": expiration,
                    "dte": dte,
                    "strategy": "IRON CONDOR",
                    "current_price": round(current_price, 2),
                    "short_put": short_put_strike,
                    "long_put": long_put_strike,
                    "short_call": short_call_strike,
                    "long_call": long_call_strike,
                    "estimated_put_delta": estimated_put_delta,
                    "estimated_call_delta": estimated_call_delta,
                    "estimated_credit": total_credit,
                    "estimated_max_loss": max_loss,
                    "spread_width": width,
                    "put_bid_ask_spread": put_bid_ask_spread,
                    "call_bid_ask_spread": call_bid_ask_spread,
                    "distance_filter": MIN_DISTANCE_FROM_PRICE,
                    "search_mode": "MULTI-WIDTH IRON CONDOR SEARCH",
                    "instruction": "Review manually in Schwab before placing.",
                }

                if validate_candidate(candidate, max_risk_allowed):
                    return candidate

    return None