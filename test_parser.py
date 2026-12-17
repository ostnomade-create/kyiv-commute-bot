import sys
from datetime import datetime
import pytz
from reminder_parser import parse_reminder

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

KYIV = pytz.timezone("Europe/Kyiv")
now = KYIV.localize(datetime(2026, 12, 17, 12, 0, 0))
print("Reference Kyiv time:", now.strftime("%Y-%m-%d %H:%M:%S (%A)"))

cases = [
    ("Нагадай поміняти гуму в п'ятницю о 14:00", "поміняти гуму", "2026-12-18 14:00"),
    ("Нагадай випити ліки через 40 хв", "випити ліки", "2026-12-17 12:40"),
    ("Нагадай завтра о 10 подзвонити лікарю", "подзвонити лікарю", "2026-12-18 10:00"),
    ("через півгодини вимкнути духовку", "вимкнути духовку", "2026-12-17 12:30"),
    ("Нагадай о 20:00 забрати посилку", "забрати посилку", "2026-12-17 20:00"),
    ("Нагадай через 15 секунд перевірити таймер", "перевірити таймер", "2026-12-17 12:00"),
    # Розмовні фрази з голосових повідомлень:
    ("Нагадай через годину вимкнути пральну машину", "вимкнути пральну машину", "2026-12-17 13:00"),
    ("Нагадай через дві години забрати машину", "забрати машину", "2026-12-17 14:00"),
    ("Нагадай через сорок п'ять хвилин перевірити духовку", "перевірити духовку", "2026-12-17 12:45"),
    ("Нагадай завтра о десятій ранку купити каву", "купити каву", "2026-12-18 10:00"),
    ("Нагадай сьогодні о сьомій вечора випити вітаміни", "випити вітаміни", "2026-12-17 19:00"),
    ("Нагадай на 15 00 зустріч з клієнтом", "зустріч з клієнтом", "2026-12-17 15:00"),
    ("Нагадай завтра пів на десяту ранку заїхати на мийку", "заїхати на мийку", "2026-12-18 09:30"),
    ("Нагадай завтра о десятій три яблука купити", "три яблука купити", "2026-12-18 10:00"),
]

failed = 0
for text, expected_action, expected_prefix in cases:
    action, dt = parse_reminder(text, now)
    dt_str = dt.strftime("%Y-%m-%d %H:%M") if dt else "FAILED"
    ok = action == expected_action and dt_str == expected_prefix
    status = "PASS" if ok else "FAIL"
    if not ok:
        failed += 1
    print(f"[{status}] \"{text}\" -> action={action!r}, time={dt_str}")
    if not ok:
        print(f"       expected action={expected_action!r}, time={expected_prefix}")

assert failed == 0, f"{failed} test(s) failed!"
print("\nAll parser tests passed!")
