from market_data_provider import MarketDataProvider


def get_spy_data():

    provider = MarketDataProvider()

    for period in ["1y", "2y", "5y"]:

        data = provider.get_price_data(
            ticker="SPY",
            period=period,
            interval="1d"
        )

        if data is None or data.empty:
            continue

        data["SMA50"] = (
            data["Close"]
            .rolling(50)
            .mean()
        )

        data["SMA200"] = (
            data["Close"]
            .rolling(200)
            .mean()
        )

        data = data.dropna()

        if not data.empty:
            return data

    return None