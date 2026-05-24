import yfinance as yf


class OptionDataProvider:

    def __init__(self, ticker="SPY"):
        self.ticker = ticker
        self.stock = yf.Ticker(ticker)

    def get_expirations(self):

        try:
            return list(self.stock.options)
        except:
            return []

    def get_option_chain(self, expiration):

        try:
            return self.stock.option_chain(expiration)
        except:
            return None

    def get_calls(self, expiration):

        chain = self.get_option_chain(expiration)

        if chain is None:
            return None

        return chain.calls

    def get_puts(self, expiration):

        chain = self.get_option_chain(expiration)

        if chain is None:
            return None

        return chain.puts

    def get_mid_price(self, bid, ask):

        try:
            if bid is None or ask is None:
                return None

            return round((float(bid) + float(ask)) / 2, 2)

        except:
            return None

    def estimate_liquidity_score(
        self,
        volume,
        open_interest,
        bid,
        ask
    ):

        try:

            spread_width = abs(float(ask) - float(bid))

            score = 0

            score += min(float(volume) / 1000, 1) * 40
            score += min(float(open_interest) / 5000, 1) * 40

            if spread_width <= 0.05:
                score += 20
            elif spread_width <= 0.15:
                score += 10

            return round(score, 2)

        except:
            return 0

    def extract_option_metrics(self, row):

        try:

            bid = row.get("bid")
            ask = row.get("ask")

            return {

                "strike": row.get("strike"),
                "bid": bid,
                "ask": ask,

                "mid_price": self.get_mid_price(
                    bid,
                    ask
                ),

                "volume": row.get("volume"),

                "open_interest": row.get(
                    "openInterest"
                ),

                "implied_volatility": row.get(
                    "impliedVolatility"
                ),

                "liquidity_score": (
                    self.estimate_liquidity_score(
                        row.get("volume", 0),
                        row.get("openInterest", 0),
                        bid,
                        ask
                    )
                )
            }

        except:
            return None