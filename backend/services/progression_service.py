def _format_number(value):
    if value is None:
        return None
    value = float(value)
    return int(value) if value.is_integer() else value


def _last_weight(sets):
    for item in sets:
        if item.get("weight") is not None:
            return _format_number(item["weight"])
    return None


def _reps_text(sets):
    return "/".join(str(int(item.get("reps", 0))) for item in sets)


def _has_bad_technique_or_pain(sets):
    bad_technique_values = {"bad", "poor", "плохо", "плохая", "плохой"}
    for item in sets:
        technique = str(item.get("technique") or "").strip().lower()
        pain = item.get("pain")
        if technique in bad_technique_values or pain:
            return True
    return False


def _next_rep_target(reps, max_reps):
    target = list(reps)
    for index in range(len(target) - 1, -1, -1):
        if target[index] < max_reps:
            target[index] += 1
            break
    return "/".join(str(item) for item in target)


def _base_result(exercise_settings, recent_sets):
    sets = recent_sets or []
    return {
        "exercise_name": exercise_settings.get("exercise_name") or exercise_settings.get("name"),
        "normalized_name": exercise_settings.get("normalized_name"),
        "last_weight": _last_weight(sets),
        "last_reps_text": _reps_text(sets),
        "recommended_weight": None,
        "target_reps_text": None,
        "reason": None,
        "status": "ok",
    }


def recommend_next_for_exercise(exercise_settings, recent_sets):
    sets = recent_sets or []
    result = _base_result(exercise_settings, sets)
    if not sets:
        result.update(
            {
                "target_reps_text": "Start with comfortable working sets.",
                "reason": "No recent sets are available yet.",
                "status": "no_data",
            }
        )
        return result

    target_sets = int(exercise_settings.get("target_sets") or 3)
    min_reps = int(exercise_settings.get("min_reps") or 8)
    max_reps = int(exercise_settings.get("max_reps") or 12)
    weight_step = float(exercise_settings.get("weight_step") or 2.5)

    sets_to_check = sets[:target_sets]
    reps = [int(item.get("reps") or 0) for item in sets_to_check]
    current_weight = result["last_weight"]
    is_bodyweight = current_weight is None or float(current_weight) == 0
    result["recommended_weight"] = 0 if is_bodyweight else current_weight

    if _has_bad_technique_or_pain(sets_to_check):
        result.update(
            {
                "target_reps_text": _reps_text(sets_to_check),
                "reason": "Technique or pain was flagged. Repeat the same load or reduce it if needed.",
            }
        )
        return result

    if len(sets_to_check) < target_sets:
        result.update(
            {
                "target_reps_text": f"Complete {target_sets} target sets.",
                "reason": "Not enough target sets were completed.",
            }
        )
        return result

    if is_bodyweight:
        result.update(
            {
                "recommended_weight": 0,
                "target_reps_text": _next_rep_target(reps, max_reps),
                "reason": "Bodyweight exercise: keep bodyweight and progress by adding reps.",
            }
        )
        return result

    if any(rep < min_reps for rep in reps):
        result.update(
            {
                "target_reps_text": "/".join(str(max(rep, min_reps)) for rep in reps),
                "reason": "At least one set is below the minimum target reps.",
            }
        )
        return result

    if all(rep >= max_reps for rep in reps):
        result.update(
            {
                "recommended_weight": _format_number(float(current_weight) + weight_step),
                "target_reps_text": f"{min_reps}-{min(max_reps, min_reps + 2)} reps per set",
                "reason": "All target sets reached the upper rep target.",
            }
        )
        return result

    result.update(
        {
            "target_reps_text": _next_rep_target(reps, max_reps),
            "reason": "Keep the same weight and add reps before increasing load.",
        }
    )
    return result
