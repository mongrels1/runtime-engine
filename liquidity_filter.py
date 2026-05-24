from option_data_provider import OptionDataProvider


MIN_LIQUIDITY_SCORE = 50


def score_option_row(row, ticker="SPY"):
    provider = OptionDataProvider(ticker)

    metrics = provider.extract_option_metrics(row)

    if metrics is None:
        return {
            "liquidity_score": 0,
            "liquidity_status": "UNKNOWN",
            "liquidity_reason": "Unable to extract option metrics."
        }

    score = metrics.get("liquidity_score", 0)

    if score >= MIN_LIQUIDITY_SCORE:
        status = "PASS"
        reason = "Liquidity score acceptable."
    else:
        status = "FAIL"
        reason = "Liquidity score below threshold."

    return {
        "liquidity_score": score,
        "liquidity_status": status,
        "liquidity_reason": reason,
        "volume": metrics.get("volume"),
        "open_interest": metrics.get("open_interest"),
        "mid_price": metrics.get("mid_price"),
        "implied_volatility": metrics.get("implied_volatility")
    }


def liquidity_is_acceptable(row, ticker="SPY"):
    result = score_option_row(row, ticker)

    return result["liquidity_status"] == "PASS"