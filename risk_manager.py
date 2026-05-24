def calculate_max_risk(account_size, risk_per_trade):
    return round(account_size * risk_per_trade, 2)


def approve_trade(strategy, max_risk):
    if strategy == "NO TRADE":
        return False

    if max_risk <= 0:
        return False

    return True


def calculate_contract_quantity(spread, max_risk):
    if spread is None:
        return 0

    estimated_max_loss = float(spread.get("estimated_max_loss", 0))

    if estimated_max_loss <= 0:
        return 0

    return int(max_risk // estimated_max_loss)


def approve_spread_risk(spread, max_risk):
    if spread is None:
        return False, "NO SPREAD FOUND"

    estimated_max_loss = float(spread.get("estimated_max_loss", 0))

    if estimated_max_loss <= 0:
        return False, "INVALID MAX LOSS"

    contracts_allowed = calculate_contract_quantity(spread, max_risk)

    if contracts_allowed < 1:
        return False, f"RISK TOO HIGH: {estimated_max_loss} > {max_risk}"

    return True, "RISK APPROVED"