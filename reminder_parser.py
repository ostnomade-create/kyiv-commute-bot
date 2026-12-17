import re
from datetime import datetime, timedelta
from typing import Optional, Tuple
import pytz

KYIV = pytz.timezone("Europe/Kyiv")

WEEKDAYS = {
    "понеділок": 0,
    "вівторок": 1,
    "середу": 2,
    "середа": 2,
    "четвер": 3,
    "п'ятницю": 4,
    "п’ятницю": 4,
    "пʼятницю": 4,
    "пятницю": 4,
    "п'ятниця": 4,
    "п’ятниця": 4,
    "пʼятниця": 4,
    "пятниця": 4,
    "суботу": 5,
    "субота": 5,
    "неділю": 6,
    "неділя": 6,
}

MONTHS = {
    "січня": 1,
    "лютого": 2,
    "березня": 3,
    "квітня": 4,
    "травня": 5,
    "червня": 6,
    "липня": 7,
    "серпня": 8,
    "вересня": 9,
    "жовтня": 10,
    "листопада": 11,
    "грудня": 12,
}

SPOKEN_CARDINALS = {
    "один": 1,
    "одна": 1,
    "одну": 1,
    "два": 2,
    "дві": 2,
    "три": 3,
    "чотири": 4,
    "п'ять": 5,
    "пять": 5,
    "шість": 6,
    "сім": 7,
    "вісім": 8,
    "дев'ять": 9,
    "девять": 9,
    "десять": 10,
    "одинадцять": 11,
    "дванадцять": 12,
    "тринадцять": 13,
    "чотирнадцять": 14,
    "п'ятнадцять": 15,
    "пятнадцять": 15,
    "шістнадцять": 16,
    "сімнадцять": 17,
    "вісімнадцять": 18,
    "дев'ятнадцять": 19,
    "девятнадцять": 19,
    "двадцять": 20,
    "тридцять": 30,
    "сорок": 40,
    "п'ятдесят": 50,
    "пятдесят": 50,
}

SPOKEN_ORDINALS_HOUR = {
    "першій": 1, "першу": 1, "перша": 1,
    "другій": 2, "другу": 2, "друга": 2,
    "третій": 3, "третю": 3, "третя": 3,
    "четвертій": 4, "четверту": 4, "четверта": 4,
    "п'ятій": 5, "п'яту": 5, "п'ята": 5, "пятій": 5, "пяту": 5,
    "шостій": 6, "шосту": 6, "шоста": 6,
    "сьомій": 7, "сьому": 7, "сьома": 7,
    "восьмій": 8, "восьму": 8, "восьма": 8,
    "дев'ятій": 9, "дев'яту": 9, "дев'ята": 9, "девятій": 9, "девяту": 9,
    "десятій": 10, "десяту": 10, "десята": 10,
    "одинадцятій": 11, "одинадцяту": 11, "одинадцята": 11,
    "дванадцятій": 12, "дванадцяту": 12, "дванадцята": 12,
    "тринадцятій": 13, "тринадцяту": 13,
    "чотирнадцятій": 14, "чотирнадцяту": 14,
    "п'ятнадцятій": 15, "п'ятнадцяту": 15, "пятнадцятій": 15, "пятнадцяту": 15,
    "шістнадцятій": 16, "шістнадцяту": 16,
    "сімнадцятій": 17, "сімнадцяту": 17,
    "вісімнадцятій": 18, "вісімнадцяту": 18,
    "дев'ятнадцятій": 19, "дев'ятнадцяту": 19, "девятнадцятій": 19, "девятнадцяту": 19,
    "двадцятій": 20, "двадцяту": 20,
    "двадцять першій": 21, "двадцять першу": 21,
    "двадцять другій": 22, "двадцять другу": 22,
    "двадцять третій": 23, "двадцять третю": 23,
}


def _normalize_apostrophes(s: str) -> str:
    return s.replace("’", "'").replace("ʼ", "'").replace("`", "'")


def _parse_spoken_number(phrase: str) -> Optional[int]:
    """Перетворює прописом число (від 1 до 59) у int."""
    clean = _normalize_apostrophes(phrase.lower().strip())
    if not clean:
        return None
    if clean.isdigit():
        return int(clean)
    if clean in SPOKEN_CARDINALS:
        return SPOKEN_CARDINALS[clean]
    parts = clean.split()
    if len(parts) == 2 and parts[0] in SPOKEN_CARDINALS and parts[1] in SPOKEN_CARDINALS:
        tens = SPOKEN_CARDINALS[parts[0]]
        ones = SPOKEN_CARDINALS[parts[1]]
        if tens in (20, 30, 40, 50) and 1 <= ones <= 9:
            return tens + ones
    return None


def _clean_action_text(action_text: str) -> str:
    action_text = re.sub(r"^[,;:\-\.\s]+", "", action_text)
    action_text = re.sub(r"^(що|щоб|про|про те,? що)\s+", "", action_text, flags=re.I).strip()
    action_text = re.sub(r"^[,;:\-\.\s]+", "", action_text)
    action_text = re.sub(r"[,;:\s]+$", "", action_text).strip()
    return action_text


def _apply_daypart_modifier(hours: int, mod: Optional[str]) -> int:
    if not mod:
        return hours
    m_str = mod.lower()
    if ("веч" in m_str or "дня" in m_str) and hours < 12:
        return hours + 12
    if ("ран" in m_str or "ноч" in m_str) and hours == 12:
        return 0
    return hours


def remove_spans(text: str, spans: list) -> str:
    sorted_spans = sorted(spans, key=lambda s: s[0], reverse=True)
    res = text
    for start, end in sorted_spans:
        res = res[:start] + " " + res[end:]
    res = re.sub(r"\s+", " ", res).strip()
    return res


def parse_reminder(text: str, base_dt: Optional[datetime] = None) -> Tuple[Optional[str], Optional[datetime]]:
    if base_dt is None:
        base_dt = datetime.now(KYIV)

    t = _normalize_apostrophes(text.strip())

    # Прибираємо вступні слова: "Нагадай", "Постав нагадування", "Напомни" тощо
    t = re.sub(
        r"^(будь ласка,?\s*)?(постав|створи|зроби|додай)?\s*(нагадування|напоминание)?\s*(нагадай|нагадати|напомни|напомнить|remind)?\s*(мені\s+)?[,:\s]*",
        "",
        t,
        flags=re.I,
    ).strip()

    spans_to_remove = []

    # 1. Відносний час ("через X хвилин / годин / днів / секунд", а також прописом або без числа: "через годину")
    units_re = r"(хв|хвилин[а-яіїє']*|(?:год|годин[а-яіїє']*)|дн[іе]в|дня|день|доб[ауи]|сек|секунд[а-яіїє']*)"
    cardinal_word = "|".join(sorted((re.escape(k) for k in SPOKEN_CARDINALS.keys()), key=len, reverse=True))
    num_expr_re = rf"(?:(\d+|(?:{cardinal_word})(?:\s+(?:{cardinal_word}))?)\s+)?"

    rel_m = re.search(
        rf"\bчерез\s+{num_expr_re}{units_re}\b",
        t,
        re.I,
    )
    if rel_m:
        raw_num = rel_m.group(1)
        unit = rel_m.group(2).lower()
        num = _parse_spoken_number(raw_num) if raw_num else 1
        if num is None:
            num = 1
        if unit.startswith("хв"):
            delta = timedelta(minutes=num)
        elif unit.startswith("год"):
            delta = timedelta(hours=num)
        elif unit.startswith("сек"):
            delta = timedelta(seconds=num)
        elif unit.startswith("дн") or unit.startswith("ден") or unit.startswith("доб"):
            delta = timedelta(days=num)
        else:
            delta = timedelta(minutes=num)

        target_dt = base_dt + delta
        spans_to_remove.append(rel_m.span())
        action_text = _clean_action_text(remove_spans(t, spans_to_remove))
        return action_text or "Нагадування", target_dt

    # 1b. Через півгодини / півтори години
    half_m = re.search(r"\bчерез\s+(півгодини|пів години|півтора? години)\b", t, re.I)
    if half_m:
        phr = half_m.group(1).lower()
        delta = timedelta(minutes=90 if "півтор" in phr else 30)
        target_dt = base_dt + delta
        spans_to_remove.append(half_m.span())
        action_text = _clean_action_text(remove_spans(t, spans_to_remove))
        return action_text or "Нагадування", target_dt

    # 2. Шукаємо час:
    has_explicit_time = False
    hours, minutes = 9, 0

    ordinals_re = "|".join(sorted((re.escape(k) for k in SPOKEN_ORDINALS_HOUR.keys()), key=len, reverse=True))

    # 2a-half: "пів на десяту", "о пів на сьому вечора"
    half_hour_m = re.search(
        rf"\b(?:(?:о|об|в|у|на)\s+)?пів\s+на\s+({ordinals_re})(?:\s+(ранку|вечора|дня|ночі))?\b",
        t,
        re.I,
    )
    if half_hour_m:
        ord_word = half_hour_m.group(1).lower()
        next_h = SPOKEN_ORDINALS_HOUR[ord_word]
        hours = _apply_daypart_modifier(12 if next_h == 1 else next_h - 1, half_hour_m.group(2))
        minutes = 30
        has_explicit_time = True
        spans_to_remove.append(half_hour_m.span())

    # 2a: з прийменником та цифрами: "на 15:00", "о 17-45", "на 15 00", "в 14", "о 9 ранку", "о 10 годин 30 хвилин"
    if not has_explicit_time:
        time_m = re.search(
            r"\b(?:о|об|в|у|на)\s+(\d{1,2})(?:(?:(?:\s*(?:годин[аиі]?|год\.?)\s*)|[:.-]|\s+(?=\d{2}\b))(\d{2})?(?:\s*(?:хвилин[аи]?|хв\.?))?)?(?:\s*(ранку|вечора|дня|ночі))?\b",
            t,
            re.I,
        )
        if time_m:
            cand_h = int(time_m.group(1))
            cand_m = int(time_m.group(2)) if time_m.group(2) else 0
            if 0 <= cand_h <= 23 and 0 <= cand_m <= 59:
                hours = _apply_daypart_modifier(cand_h, time_m.group(3))
                minutes = cand_m
                has_explicit_time = True
                spans_to_remove.append(time_m.span())

    # 2b: порядкові числівники: "о десятій ранку", "на п'ятнадцяту годину", "о сьомій тридцять", "о восьмій 15 вечора"
    if not has_explicit_time:
        min_word_re = rf"(?:\d{{2}}|(?:{cardinal_word})(?:\s+(?:{cardinal_word}))?)"
        ord_m = re.search(
            rf"\b(?:о|об|в|у|на)\s+({ordinals_re})(?:\s+(?:годин[іуа]?|год\.?))?(?:\s+({min_word_re})(\s*(?:хвилин[аи]?|хв\.?))?)?\s*(ранку|вечора|дня|ночі)?\b",
            t,
            re.I,
        )
        if ord_m:
            ord_word = ord_m.group(1).lower()
            raw_min = ord_m.group(2)
            has_min_unit = bool(ord_m.group(3))
            mod = ord_m.group(4)
            cand_m = 0
            consume_min = False
            if raw_min:
                parsed_m = _parse_spoken_number(raw_min)
                if parsed_m is not None and 0 <= parsed_m <= 59 and (
                    raw_min.isdigit() or parsed_m >= 10 or has_min_unit
                ):
                    cand_m = parsed_m
                    consume_min = True
            hours = _apply_daypart_modifier(SPOKEN_ORDINALS_HOUR[ord_word], mod)
            minutes = cand_m
            has_explicit_time = True
            if consume_min or not raw_min:
                spans_to_remove.append(ord_m.span())
            else:
                # Не забираємо число, якщо це частина справи (напр. "о десятій три яблука")
                span_end = ord_m.start(2)
                spans_to_remove.append((ord_m.start(), span_end))

    # 2c: прямий час без прийменника: "15:00", "17-45", "14.30"
    if not has_explicit_time:
        direct_time_m = re.search(r"\b(\d{1,2})[:.-](\d{2})(?:\s*(ранку|вечора|дня|ночі))?\b", t, re.I)
        if direct_time_m:
            cand_h = int(direct_time_m.group(1))
            cand_m = int(direct_time_m.group(2))
            if 0 <= cand_h <= 23 and 0 <= cand_m <= 59:
                hours = _apply_daypart_modifier(cand_h, direct_time_m.group(3))
                minutes = cand_m
                has_explicit_time = True
                spans_to_remove.append(direct_time_m.span())

    # 3. Шукаємо дату:
    target_date = None

    # а) Специфічні слова: сьогодні, завтра, післязавтра
    day_rel_m = re.search(r"\b(?:на\s+)?(сьогодні|завтра|післязавтра)\b", t, re.I)
    if day_rel_m:
        word = day_rel_m.group(1).lower()
        offset = 0 if word == "сьогодні" else (1 if word == "завтра" else 2)
        target_date = base_dt.date() + timedelta(days=offset)
        spans_to_remove.append(day_rel_m.span())

    # б) День тижня: "в п'ятницю", "на п'ятницю", "у середу"
    if not target_date:
        weekdays_regex = r"(?:понеділок|вівторок|середу|середа|четвер|п['’ʼ`]?ятницю|п['’ʼ`]?ятниця|пятницю|пятниця|суботу|субота|неділю|неділя)"
        w_m = re.search(
            rf"\b(?:в|у|на|у наступн[уий]|в наступн[уий])?\s*({weekdays_regex})\b",
            t,
            re.I,
        )
        if w_m:
            w_raw = w_m.group(1).lower().replace("’", "'").replace("ʼ", "'").replace("`", "'")
            target_weekday = None
            for k, val in WEEKDAYS.items():
                if k == w_raw or k.replace("'", "") == w_raw.replace("'", ""):
                    target_weekday = val
                    break
            if target_weekday is not None:
                days_ahead = target_weekday - base_dt.weekday()
                cand_date = base_dt.date() + timedelta(days=days_ahead)
                if cand_date < base_dt.date() or (
                    cand_date == base_dt.date()
                    and base_dt.replace(hour=hours, minute=minutes, second=0, microsecond=0) <= base_dt
                ):
                    cand_date += timedelta(days=7)
                target_date = cand_date
                spans_to_remove.append(w_m.span())

    # в) Число місяця: "25 жовтня", "1 січня"
    if not target_date:
        months_pattern = "|".join(re.escape(k) for k in MONTHS.keys())
        cal_m = re.search(rf"\b(\d{1,2})\s*({months_pattern})\b", t, re.I)
        if cal_m:
            day = int(cal_m.group(1))
            month = MONTHS[cal_m.group(2).lower()]
            year = base_dt.year
            cand_dt = base_dt.replace(year=year, month=month, day=day)
            if cand_dt.date() < base_dt.date():
                cand_dt = cand_dt.replace(year=year + 1)
            target_date = cand_dt.date()
            spans_to_remove.append(cal_m.span())

    if target_date and not has_explicit_time:
        hours, minutes = 9, 0

    if not target_date and has_explicit_time:
        cand_dt = base_dt.replace(hour=hours, minute=minutes, second=0, microsecond=0)
        if cand_dt <= base_dt:
            cand_dt += timedelta(days=1)
        target_date = cand_dt.date()

    if not target_date:
        return None, None

    final_dt = base_dt.replace(
        year=target_date.year,
        month=target_date.month,
        day=target_date.day,
        hour=hours,
        minute=minutes,
        second=0,
        microsecond=0,
    )

    action_text = _clean_action_text(remove_spans(t, spans_to_remove))

    return action_text or "Нагадування", final_dt
