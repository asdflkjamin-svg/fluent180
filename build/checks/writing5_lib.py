"""Helpers for writing5_*.py (wr-139 to wr-180). add() is that of writing2_lib; mock() makes a 60-minute paper with both tasks."""
from writing2_lib import ITEMS, T1, T2, REPORT, REASONS, lines, add  # noqa: F401


def mock(title, one, two, plan, phrases, model1, model2, checklist, traps, general=False):
    ask = "" if general else REPORT
    prompt = (f"A full IELTS {'General Training' if general else 'Academic'} Writing paper. Set a timer for 60 minutes and do both tasks without a break, "
              "a dictionary or a phone. Task 2 carries twice as many marks as Task 1.\n\nWRITING TASK 1\n\n" + T1 + one.strip() + ask
              + "\n\nWRITING TASK 2\n\n" + T2 + two.strip() + REASONS)
    model = "TASK 1\n\n" + model1.strip() + "\n\nTASK 2\n\n" + model2.strip()
    a, b = len(model1.split()), len(model2.split())
    assert 150 <= a <= 235 and 250 <= b <= 375, (title, a, b)
    ITEMS.append(dict(day=None, kind="ielts-2", title=title, prompt=prompt, mins=60, min_words=400, plan=lines(plan), phrases=lines(phrases),
                      model=model, checklist=lines(checklist), traps=lines(traps)))
