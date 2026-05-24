import math


RISK_FREE_RATE = 0.05


def normal_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def normal_pdf(x):
    return (1 / math.sqrt(2 * math.pi)) * math.exp(-0.5 * x * x)


def calculate_d1(spot, strike, dte, volatility):
    time_to_expiration = dte / 365

    if spot <= 0 or strike <= 0 or time_to_expiration <= 0 or volatility <= 0:
        return None

    return (
        math.log(spot / strike)
        + (RISK_FREE_RATE + 0.5 * volatility ** 2) * time_to_expiration
    ) / (volatility * math.sqrt(time_to_expiration))


def calculate_d2(d1, dte, volatility):
    time_to_expiration = dte / 365

    if d1 is None or time_to_expiration <= 0 or volatility <= 0:
        return None

    return d1 - volatility * math.sqrt(time_to_expiration)


def estimate_option_greeks(
    option_type,
    spot,
    strike,
    dte,
    implied_volatility
):
    d1 = calculate_d1(
        spot,
        strike,
        dte,
        implied_volatility
    )

    d2 = calculate_d2(
        d1,
        dte,
        implied_volatility
    )

    if d1 is None or d2 is None:
        return {
            "delta": None,
            "gamma": None,
            "theta": None,
            "vega": None
        }

    time_to_expiration = dte / 365

    if option_type == "call":
        delta = normal_cdf(d1)
        theta = (
            -spot
            * normal_pdf(d1)
            * implied_volatility
            / (2 * math.sqrt(time_to_expiration))
            - RISK_FREE_RATE
            * strike
            * math.exp(-RISK_FREE_RATE * time_to_expiration)
            * normal_cdf(d2)
        ) / 365

    else:
        delta = normal_cdf(d1) - 1
        theta = (
            -spot
            * normal_pdf(d1)
            * implied_volatility
            / (2 * math.sqrt(time_to_expiration))
            + RISK_FREE_RATE
            * strike
            * math.exp(-RISK_FREE_RATE * time_to_expiration)
            * normal_cdf(-d2)
        ) / 365

    gamma = normal_pdf(d1) / (
        spot
        * implied_volatility
        * math.sqrt(time_to_expiration)
    )

    vega = (
        spot
        * normal_pdf(d1)
        * math.sqrt(time_to_expiration)
    ) / 100

    return {
        "delta": round(delta, 4),
        "gamma": round(gamma, 6),
        "theta": round(theta, 4),
        "vega": round(vega, 4)
    }