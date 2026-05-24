from option_data_provider import OptionDataProvider


MIN_LIQUIDITY_SCORE = 35


def score_option_row(row, ticker="SPY"):

    provider = OptionDataProvider(ticker)

    metrics = provider.extract_option_metrics(row)

    if metrics is None:
        return {
            "liquidity_score": 0,
            "liquidity_status": "UNKNOWN",
            "liquidity_reason":
                "Unable to extract option metrics."
        }

    score = metrics.get("liquidity_score", 0)

    bid = row.get("bid", 0)
    ask = row.get("ask", 0)

    try:
        spread_width = abs(float(ask) - float(bid))
    except:
        spread_width = 999

    if spread_width > 0.25:
        status = "FAIL"

        reason = (
            "Bid/ask spread too wide."
        )

    elif score >= MIN_LIQUIDITY_SCORE:

        status = "PASS"

        reason = (
            "Liquidity score acceptable."
        )

    else:

        status = "FAIL"

        reason = (
            "Liquidity score below threshold."
        )

    return {

        "liquidity_score": score,

        "liquidity_status": status,

        "liquidity_reason": reason,

        "volume": metrics.get("volume"),

        "open_interest":
            metrics.get("open_interest"),

        "mid_price":
            metrics.get("mid_price"),

        "implied_volatility":
            metrics.get("implied_volatility"),

        "spread_width":
            spread_width
    }


def liquidity_is_acceptable(
    row,
    ticker="SPY"
):

    result = score_option_row(
        row,
        ticker
    )

    return (
        result["liquidity_status"] == "PASS"
    )