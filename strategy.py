def scalar(value):
    if hasattr(value, "iloc"):
        return float(value.iloc[0])
    return float(value)


def get_trend(latest):
    price = scalar(latest["Close"])
    sma50 = scalar(latest["SMA50"])
    sma200 = scalar(latest["SMA200"])

    if price > sma50 and price > sma200:
        return "BULLISH"

    if price < sma50 and price < sma200:
        return "BEARISH"

    return "NEUTRAL"


def choose_strategy(trend, iv_rank, volatility_regime=None):
    high_iv = iv_rank >= 40
    low_iv = iv_rank < 20

    if trend == "BULLISH" and high_iv:
        return "PUT CREDIT SPREAD"

    if trend == "BEARISH" and high_iv:
        return "CALL CREDIT SPREAD"

    if trend == "NEUTRAL" and high_iv:
        return "IRON CONDOR"

    if trend == "BULLISH" and low_iv:
        return "CALL DEBIT SPREAD"

    if trend == "BEARISH" and low_iv:
        return "PUT DEBIT SPREAD"

    return "NO TRADE"