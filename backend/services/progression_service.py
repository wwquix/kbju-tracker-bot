def recommend_next_for_exercise(exercise_settings, recent_sets):
    if not recent_sets:
        return {
            "recommended_weight": None,
            "target_reps_text": "Start with comfortable working sets.",
            "reason": "No recent sets are available yet.",
        }

    target_sets = exercise_settings.get("target_sets", 3)
    max_reps = exercise_settings.get("max_reps", 12)
    weight_step = exercise_settings.get("weight_step", 2.5)

    sets_to_check = recent_sets[:target_sets]
    current_weight = sets_to_check[0].get("weight")
    all_sets_reached_max = (
        len(sets_to_check) >= target_sets
        and all(item.get("reps", 0) >= max_reps for item in sets_to_check)
    )

    if all_sets_reached_max and current_weight is not None:
        return {
            "recommended_weight": current_weight + weight_step,
            "target_reps_text": f"Try {target_sets} sets near the lower rep range.",
            "reason": "All target sets reached the maximum reps.",
        }

    return {
        "recommended_weight": current_weight,
        "target_reps_text": f"Keep the weight and work toward {max_reps} reps.",
        "reason": "Not all target sets reached the maximum reps yet.",
    }

