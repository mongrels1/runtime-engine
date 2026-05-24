from datetime import datetime, time


MARKET_OPEN = time(9, 30)
AVOID_BEFORE = time(10, 30)
PREFERRED_START = time(11, 0)
PREFERRED_END = time(14, 0)
MARKET_CLOSE = time(16, 0)


def get_current_market_time():
    return datetime.now().time()


def time_filter_check():
    current_time = get_current_market_time()

    if current_time < MARKET_OPEN:
        return {
            "time_risk": "MARKET_CLOSED",
            "time_block": True,
            "time_reason": "Market has not opened yet."
        }

    if MARKET_OPEN <= current_time < AVOID_BEFORE:
        return {
            "time_risk": "OPENING_VOLATILITY",
            "time_block": True,
            "time_reason": "Blocked during first 60 minutes of trading."
        }

    if PREFERRED_START <= current_time <= PREFERRED_END:
        return {
            "time_risk": "PREFERRED_ENTRY_WINDOW",
            "time_block": False,
            "time_reason": "Preferred entry window."
        }

    if current_time > MARKET_CLOSE:
        return {
            "time_risk": "MARKET_CLOSED",
            "time_block": True,
            "time_reason": "Market is closed."
        }

    return {
        "time_risk": "NORMAL_ENTRY_WINDOW",
        "time_block": False,
        "time_reason": "Normal entry window."
    }