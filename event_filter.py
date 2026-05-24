from datetime import datetime, timedelta


HIGH_RISK_EVENTS = [
    # Add real CPI/FOMC dates here manually
    # Format: "YYYY-MM-DD"
    "2026-06-10",
    "2026-06-17",
]


def get_today():
    return datetime.now().date()


def event_risk_check(buffer_days=2):
    today = get_today()

    for event_date_text in HIGH_RISK_EVENTS:
        event_date = datetime.strptime(
            event_date_text,
            "%Y-%m-%d"
        ).date()

        start_window = event_date - timedelta(days=buffer_days)
        end_window = event_date + timedelta(days=buffer_days)

        if start_window <= today <= end_window:
            return {
                "event_risk": "HIGH",
                "event_date": event_date_text,
                "event_block": True,
                "event_reason": (
                    f"Blocked within {buffer_days} days "
                    f"of major macro event."
                )
            }

    return {
        "event_risk": "NORMAL",
        "event_date": None,
        "event_block": False,
        "event_reason": "No major event risk detected."
    }