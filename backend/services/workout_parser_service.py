import re


NUMBER_PATTERN = r"\d+(?:[\.,]\d+)?"
LETTER_PATTERN = r"A-Za-zА-Яа-яЁё"
WORKOUT_MARKERS = ("треня", "тренировка", "workout", "gym")

EXERCISE_ALIASES = [
    ("lat_pulldown", "Тяга верхнего блока", ["тяга верхнего", "верхний блок", "lat pulldown"]),
    ("bench_press", "Жим лёжа", ["жим лежа", "жим лёжа", "bench press", "жим"]),
    ("deadlift", "Становая тяга", ["становая тяга", "становая", "deadlift"]),
    ("barbell_row", "Тяга штанги", ["тяга штанги", "barbell row"]),
    ("dumbbell_press", "Жим гантелей", ["жим гантелей", "dumbbell press"]),
    ("biceps_curl", "Подъём на бицепс", ["подъем на бицепс", "подъём на бицепс", "biceps curl", "бицепс", "curl"]),
    ("pull_ups", "Подтягивания", ["подтягивания", "подтяг", "pull ups", "pullups"]),
    ("squat", "Присед", ["приседания", "присед", "squat"]),
]


def _to_number(value):
    number = float(value.replace(",", "."))
    return int(number) if number.is_integer() else number


def _normalize_text(text):
    return text.lower().replace("ё", "е").replace("х", "x")


def _alias_pattern(alias):
    escaped = re.escape(_normalize_text(alias))
    return rf"(?<![{LETTER_PATTERN}]){escaped}(?![{LETTER_PATTERN}])"


def _find_exercise_matches(normalized_text):
    matches = []
    for normalized_name, display_name, aliases in EXERCISE_ALIASES:
        for alias in sorted(aliases, key=len, reverse=True):
            for match in re.finditer(_alias_pattern(alias), normalized_text, re.IGNORECASE):
                matches.append(
                    {
                        "start": match.start(),
                        "end": match.end(),
                        "alias": match.group(0),
                        "name": display_name,
                        "normalized_name": normalized_name,
                    }
                )

    matches.sort(key=lambda item: (item["start"], -(item["end"] - item["start"])))
    filtered = []
    occupied_until = -1
    for item in matches:
        if item["start"] < occupied_until:
            continue
        filtered.append(item)
        occupied_until = item["end"]
    return filtered


def _set_item(set_number, weight, reps):
    return {
        "set_number": set_number,
        "weight": float(weight),
        "reps": int(reps),
    }


def _parse_weight_reps_sets(segment):
    sets = []
    pattern = re.compile(
        rf"(?P<weight>{NUMBER_PATTERN})\s*(?:kg|кг)?\s*x\s*(?P<reps>\d+)(?:\s*x\s*(?P<count>\d+))?",
        re.IGNORECASE,
    )
    for match in pattern.finditer(segment):
        weight = _to_number(match.group("weight"))
        reps = int(match.group("reps"))
        count = int(match.group("count") or 1)
        for _ in range(count):
            sets.append(_set_item(len(sets) + 1, weight, reps))
    return sets


def _parse_same_weight_reps(segment):
    match = re.search(
        rf"(?P<weight>{NUMBER_PATTERN})\s*(?:kg|кг)?\s+на\s+(?P<reps>(?:\d+\s*)+)",
        segment,
        re.IGNORECASE,
    )
    if not match:
        return []

    weight = _to_number(match.group("weight"))
    reps_values = [int(value) for value in re.findall(r"\d+", match.group("reps"))]
    return [
        _set_item(index, weight, reps)
        for index, reps in enumerate(reps_values, start=1)
    ]


def _parse_bodyweight_reps(segment):
    if re.search(rf"{NUMBER_PATTERN}\s*(?:kg|кг)?\s*x\s*\d+", segment, re.IGNORECASE):
        return []

    values = [int(value) for value in re.findall(r"(?<![\d\.,])\d+(?![\d\.,])", segment)]
    if not values:
        return []
    return [
        _set_item(index, 0, reps)
        for index, reps in enumerate(values, start=1)
    ]


def _parse_sets(segment, normalized_name):
    sets = _parse_weight_reps_sets(segment)
    if sets:
        return sets

    sets = _parse_same_weight_reps(segment)
    if sets:
        return sets

    if normalized_name == "pull_ups":
        return _parse_bodyweight_reps(segment)

    return []


def _has_workout_marker(normalized_text):
    return any(
        re.search(_alias_pattern(marker), normalized_text, re.IGNORECASE)
        for marker in WORKOUT_MARKERS
    )


def _normalize_unknown_name(name):
    normalized = name.lower().replace("ё", "е")
    normalized = re.sub(r"[^a-zа-я0-9\s_-]", "", normalized)
    normalized = re.sub(r"\s+", "_", normalized.strip())
    return normalized or "unknown_exercise"


def parse_workout_text(text: str) -> dict:
    raw_text = (text or "").strip()
    result = {
        "raw_text": raw_text,
        "has_workout": False,
        "notes": None,
        "exercises": [],
        "errors": [],
    }
    if not raw_text:
        return result

    normalized_text = _normalize_text(raw_text)
    exercise_matches = _find_exercise_matches(normalized_text)
    if not exercise_matches:
        return result

    for index, match in enumerate(exercise_matches):
        next_start = exercise_matches[index + 1]["start"] if index + 1 < len(exercise_matches) else len(raw_text)
        segment = normalized_text[match["end"]:next_start]
        sets = _parse_sets(segment, match["normalized_name"])
        if not sets:
            continue
        result["exercises"].append(
            {
                "name": match["name"],
                "normalized_name": match["normalized_name"],
                "sets": sets,
            }
        )

    result["has_workout"] = bool(result["exercises"])
    if not result["has_workout"] and _has_workout_marker(normalized_text):
        result["errors"].append("no_valid_sets")
    return result
