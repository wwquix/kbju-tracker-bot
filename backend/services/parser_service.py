import re


LETTER_PATTERN = r"A-Za-zА-Яа-яЁё"
NUMBER_PATTERN = r"(?P<number>\d+(?:[\.,]\d+)?)"
SERVICE_WORDS = {
    "замени",
    "обнови",
    "исправь",
    "сегодня",
    "кбжу",
    "kbju",
    "на",
}
STOP_WORDS = {
    "час",
    "часа",
    "часов",
    "кг",
    "kg",
    "г",
    "гр",
    "g",
    "и",
    "а",
    *SERVICE_WORDS,
}

FIELD_ALIASES = {
    "calories": ["калории", "калорий", "калораж", "ккал", "kcal"],
    "protein": ["протеин", "белок", "белка", "белки", "protein", "б", "p"],
    "fat": ["жиров", "жиры", "жира", "жир", "fat", "ж", "f"],
    "carbs": ["углеводов", "углеводы", "углей", "угли", "carbs", "у", "c"],
    "body_weight": ["weight", "вес"],
    "sleep_hours": ["sleep", "спал", "сон"],
}
MOOD_ALIASES = ["настроение", "mood"]
KBJU_FIELDS = ("calories", "protein", "fat", "carbs")
GRAM_UNIT_PATTERN = r"(?:г|гр|грамм|граммов|g)\.?"


def _empty_data(raw_text):
    return {
        "calories": None,
        "protein": None,
        "fat": None,
        "carbs": None,
        "body_weight": None,
        "sleep_hours": None,
        "mood": None,
        "notes": None,
        "raw_text": raw_text,
    }


def _empty_result(raw_text):
    return {
        "data": _empty_data(raw_text),
        "found_fields": [],
        "is_full_kbju": False,
        "is_update_intent": False,
        "errors": [],
    }


def _to_number(value):
    number = float(value.replace(",", "."))
    return int(number) if number.is_integer() else number


def _alias_pattern(aliases):
    escaped_aliases = [re.escape(alias) for alias in sorted(aliases, key=len, reverse=True)]
    return r"(?:%s)" % "|".join(escaped_aliases)


def _with_boundaries(alias_pattern):
    return rf"(?<![{LETTER_PATTERN}]){alias_pattern}(?![{LETTER_PATTERN}])"


def _label_with_boundaries(alias_pattern):
    return rf"(?<![{LETTER_PATTERN}0-9]){alias_pattern}(?![{LETTER_PATTERN}])"


def _set_field(result, field, value, match, spans):
    data = result["data"]
    if data.get(field) is None:
        data[field] = value
        result["found_fields"].append(field)
    spans.append(match.span())


def _span_overlaps(spans, candidate_span):
    candidate_start, candidate_end = candidate_span
    return any(
        candidate_start < existing_end and candidate_end > existing_start
        for existing_start, existing_end in spans
    )


def _span_is_covered(spans, candidate_span):
    candidate_start, candidate_end = candidate_span
    return any(
        candidate_start >= existing_start and candidate_end <= existing_end
        for existing_start, existing_end in spans
    )


def _previous_number_span(text, start):
    prefix = text[:start]
    match = re.search(r"(\d+(?:[\.,]\d+)?)\s*$", prefix)
    if not match:
        return None
    return match.span(1)


def _should_skip_label_before(text, match, spans):
    if _span_overlaps(spans, match.span()):
        return True

    previous_number = _previous_number_span(text, match.start())
    return previous_number is not None and not _span_is_covered(spans, previous_number)


def _normalize_value(field, raw_value):
    value = _to_number(raw_value)
    if field == "calories":
        return int(value)
    return float(value)


def _parse_slash_kbju(text, result, spans):
    pattern = re.compile(
        r"(?<![" + LETTER_PATTERN + r"])(?:кбжу|kbju)(?![" + LETTER_PATTERN + r"])\s*"
        r"(?P<calories>\d+(?:[\.,]\d+)?)\s*/\s*"
        r"(?P<protein>\d+(?:[\.,]\d+)?)\s*/\s*"
        r"(?P<fat>\d+(?:[\.,]\d+)?)\s*/\s*"
        r"(?P<carbs>\d+(?:[\.,]\d+)?)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        return

    for field in KBJU_FIELDS:
        _set_field(result, field, _normalize_value(field, match.group(field)), match, spans)


def _parse_label_before_number(text, result, spans):
    for field, aliases in FIELD_ALIASES.items():
        alias = _label_with_boundaries(_alias_pattern(aliases))
        pattern = re.compile(
            rf"{alias}\s*[:=-]?\s*{NUMBER_PATTERN}",
            re.IGNORECASE,
        )
        for match in pattern.finditer(text):
            if _should_skip_label_before(text, match, spans):
                continue
            _set_field(result, field, _normalize_value(field, match.group("number")), match, spans)


def _parse_number_before_label(text, result, spans):
    for field, aliases in FIELD_ALIASES.items():
        alias = _with_boundaries(_alias_pattern(aliases))
        unit = rf"(?:\s*{GRAM_UNIT_PATTERN})?" if field in {"protein", "fat", "carbs"} else ""
        pattern = re.compile(
            rf"{NUMBER_PATTERN}{unit}\s*{alias}",
            re.IGNORECASE,
        )
        for match in pattern.finditer(text):
            if _span_overlaps(spans, match.span()):
                continue
            _set_field(result, field, _normalize_value(field, match.group("number")), match, spans)


def _parse_mood(text, result, spans):
    alias = _label_with_boundaries(_alias_pattern(MOOD_ALIASES))
    pattern = re.compile(
        rf"{alias}\s*[:=-]?\s*(?P<mood>[a-zа-яё]+)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        return
    if _span_overlaps(spans, match.span()):
        return

    _set_field(result, "mood", match.group("mood").strip(), match, spans)


def _build_notes(raw_text, spans):
    chars = list(raw_text)
    for start, end in spans:
        for index in range(start, end):
            chars[index] = " "

    notes = "".join(chars)
    notes = re.sub(r"[,;:()\[\]]", " ", notes)
    notes = re.sub(r"\s+", " ", notes).strip()
    if not notes:
        return None

    words = [
        word
        for word in notes.split()
        if word.lower().replace("ё", "е") not in STOP_WORDS
    ]
    return " ".join(words) if words else None


def _has_word(text, word):
    return re.search(
        rf"(?<![{LETTER_PATTERN}]){re.escape(word)}(?![{LETTER_PATTERN}])",
        text,
        re.IGNORECASE,
    ) is not None


def _has_update_intent(text):
    has_action = any(_has_word(text, word) for word in ("замени", "обнови", "исправь"))
    has_kbju = _has_word(text, "кбжу") or _has_word(text, "kbju")
    return has_action and has_kbju


def _mentions_kbju(text):
    return _has_word(text, "кбжу") or _has_word(text, "kbju")


def parse_daily_text(text: str) -> dict:
    raw_text = (text or "").strip()
    result = _empty_result(raw_text)
    if not raw_text:
        return result

    spans = []
    normalized_text = raw_text.lower().replace("ё", "е")

    _parse_slash_kbju(normalized_text, result, spans)
    _parse_label_before_number(normalized_text, result, spans)
    _parse_number_before_label(normalized_text, result, spans)
    _parse_mood(normalized_text, result, spans)

    found_fields = set(result["found_fields"])
    found_kbju_fields = found_fields.intersection(KBJU_FIELDS)
    result["is_update_intent"] = _has_update_intent(normalized_text)
    result["is_full_kbju"] = len(found_kbju_fields) == 4

    if (result["is_update_intent"] or _mentions_kbju(normalized_text)) and found_kbju_fields:
        missing_fields = [field for field in KBJU_FIELDS if field not in found_fields]
        if missing_fields:
            result["errors"].append("incomplete_kbju")

    result["data"]["notes"] = _build_notes(raw_text, spans)
    result["found_fields"] = list(dict.fromkeys(result["found_fields"]))
    return result
