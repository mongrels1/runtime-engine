from datetime import datetime

def generate_trade(strategy, trend, max_risk):

    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ticker": "SPY",
        "strategy": strategy,
        "trend": trend,
        "target_delta": "0.15–0.25",
        "target_dte": "30–45",
        "spread_width": 5,
        "max_risk": round(max_risk, 2),
        "instruction": "Build manually in Schwab. Do not auto-execute."
    }