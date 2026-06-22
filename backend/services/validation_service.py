def warn_suspicious_daily_log(data):
    warnings = []

    calories = data.get("calories")
    protein = data.get("protein")
    fat = data.get("fat")
    carbs = data.get("carbs")
    body_weight = data.get("body_weight")
    sleep_hours = data.get("sleep_hours")

    if calories is not None and (calories < 500 or calories > 8000):
        warnings.append("Calories look suspicious.")
    if protein is not None and protein > 400:
        warnings.append("Protein looks suspicious.")
    if fat is not None and fat > 300:
        warnings.append("Fat looks suspicious.")
    if carbs is not None and carbs > 1000:
        warnings.append("Carbs look suspicious.")
    if body_weight is not None and (body_weight < 30 or body_weight > 250):
        warnings.append("Body weight looks suspicious.")
    if sleep_hours is not None and (sleep_hours < 0 or sleep_hours > 24):
        warnings.append("Sleep hours look suspicious.")

    return warnings


def validate_daily_log(data):
    return {
        "is_valid": True,
        "warnings": warn_suspicious_daily_log(data),
    }
