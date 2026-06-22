def _average(values):
    clean_values = [value for value in values if value is not None]
    if not clean_values:
        return None
    return sum(clean_values) / len(clean_values)


def calculate_week_summary(daily_logs):
    ordered_logs = sorted(daily_logs, key=lambda item: item["date"])
    weights = [log.get("body_weight") for log in ordered_logs if log.get("body_weight") is not None]

    weight_change = None
    if len(weights) >= 2:
        weight_change = weights[-1] - weights[0]

    return {
        "average_calories": _average([log.get("calories") for log in ordered_logs]),
        "average_protein": _average([log.get("protein") for log in ordered_logs]),
        "average_fat": _average([log.get("fat") for log in ordered_logs]),
        "average_carbs": _average([log.get("carbs") for log in ordered_logs]),
        "average_body_weight": _average([log.get("body_weight") for log in ordered_logs]),
        "body_weight_change": weight_change,
    }

