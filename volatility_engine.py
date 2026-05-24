import yfinance as yf


def get_vix_history(period="1y"):
    data = yf.download(
        "^VIX",
        period=period,
        interval="1d",
        auto_adjust=True
    )

    if data.empty:
        return None

    return data


def get_vix_value():
    data = get_vix_history(period="5d")

    if data is None or data.empty:
        return None

    latest_close = data["Close"].iloc[-1]

    if hasattr(latest_close, "iloc"):
        latest_close = latest_close.iloc[0]

    return round(float(latest_close), 2)


def calculate_vix_rank():
    data = get_vix_history(period="1y")

    if data is None or data.empty:
        return None

    closes = data["Close"].dropna()

    current_vix = closes.iloc[-1]
    lowest_vix = closes.min()
    highest_vix = closes.max()

    if hasattr(current_vix, "iloc"):
        current_vix = current_vix.iloc[0]
    if hasattr(lowest_vix, "iloc"):
        lowest_vix = lowest_vix.iloc[0]
    if hasattr(highest_vix, "iloc"):
        highest_vix = highest_vix.iloc[0]

    if highest_vix == lowest_vix:
        return None

    vix_rank = (
        (float(current_vix) - float(lowest_vix))
        /
        (float(highest_vix) - float(lowest_vix))
    ) * 100

    return round(vix_rank, 2)


def classify_volatility(vix_value):
    if vix_value is None:
        return "UNKNOWN VOL"

    if vix_value < 15:
        return "LOW VOL"

    if vix_value < 25:
        return "NORMAL VOL"

    if vix_value < 35:
        return "HIGH VOL"

    return "EXTREME VOL"


def classify_iv_environment(vix_rank):
    if vix_rank is None:
        return "UNKNOWN IV"

    if vix_rank < 20:
        return "LOW IV"

    if vix_rank < 40:
        return "NEUTRAL IV"

    return "HIGH IV"