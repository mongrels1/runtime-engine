import yfinance as yf


class MarketDataProvider:

    def get_price_data(self, ticker, period="1y", interval="1d"):
        stock = yf.Ticker(ticker)

        data = stock.history(
            period=period,
            interval=interval,
            auto_adjust=True
        )

        if data.empty:
            return None

        return data


    def get_current_price(self, ticker):
        data = self.get_price_data(
            ticker,
            period="5d",
            interval="1d"
        )

        if data is None or data.empty:
            return None

        return float(data["Close"].iloc[-1])


    def get_options_expirations(self, ticker):
        stock = yf.Ticker(ticker)

        try:
            return list(stock.options)
        except:
            return []


    def get_option_chain(self, ticker, expiration):
        stock = yf.Ticker(ticker)

        try:
            return stock.option_chain(expiration)
        except:
            return None


    def get_vix_data(self, period="1y", interval="1d"):
        vix = yf.Ticker("^VIX")

        data = vix.history(
            period=period,
            interval=interval,
            auto_adjust=True
        )

        if data.empty:
            return None

        return data