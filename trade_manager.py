def generate_trade_management(trade):

    estimated_credit = float(
        trade.get("estimated_credit", 0)
    )

    dte = int(
        trade.get("dte", 0)
    )

    take_profit_value = round(
        estimated_credit * 0.50,
        2
    )

    stop_loss_value = round(
        estimated_credit * 2,
        2
    )

    management_plan = {
        "profit_target_percent": 50,
        "take_profit_credit": take_profit_value,
        "stop_loss_multiple": 2,
        "stop_loss_credit": stop_loss_value,
        "exit_before_dte": 21,
        "current_dte": dte,
        "management_style": (
            "MECHANICAL_OPTIONS_MANAGEMENT"
        )
    }

    return management_plan