"""Domain logic: streaks, schedules, and the numbers behind the dashboard.

Streak semantics (borrowed from Loop / StreakGrid):
- non-due days are skipped entirely — they never break or extend a streak,
- if today is still due and not yet done, the streak counts through yesterday
  so checking the app early never costs you the chain.
"""
from datetime import date, timedelta

from django.utils import timezone

from .icons import normalize_icon


# --------------------------------------------------------------------------
# streaks
# --------------------------------------------------------------------------
def _completed_dates(habit):
    return set(
        habit.checkins.filter(completed=True).values_list("date", flat=True)
    )


def current_streak(habit, today=None):
    today = today or timezone.localdate()
    done = _completed_dates(habit)
    cursor = today

    # A due-but-unfinished today is neutral: start counting from yesterday.
    if habit.is_due(cursor) and cursor not in done:
        cursor -= timedelta(days=1)

    streak = 0
    # Walk back over due days only; skip up to 1 year of non-due days.
    for _ in range(366):
        if habit.is_due(cursor):
            if cursor in done:
                streak += 1
                cursor -= timedelta(days=1)
            else:
                break
        else:
            cursor -= timedelta(days=1)
    return streak


def best_streak(habit):
    done = sorted(_completed_dates(habit))
    if not done:
        return 0
    best = run = 1
    for prev, cur in zip(done, done[1:]):
        expected = prev
        # advance expected to the next due day after prev
        while True:
            expected += timedelta(days=1)
            if habit.is_due(expected):
                break
        if cur == expected:
            run += 1
            best = max(best, run)
        else:
            run = 1
    return best


# --------------------------------------------------------------------------
# calendar helpers
# --------------------------------------------------------------------------
def week_dates(today=None, first_weekday=0):
    """Return the 7 dates of the week containing ``today`` (Mon-first)."""
    today = today or timezone.localdate()
    start = today - timedelta(days=(today.weekday() - first_weekday) % 7)
    return [start + timedelta(days=i) for i in range(7)]


def month_dates(today=None):
    """Return every date of ``today``'s month, padded to full Mon-first weeks."""
    today = today or timezone.localdate()
    first = today.replace(day=1)
    after = (first.replace(day=28) + timedelta(days=4)).replace(day=1)  # next month
    last = after - timedelta(days=1)
    grid_start = first - timedelta(days=first.weekday())
    grid_end = last + timedelta(days=(6 - last.weekday()))
    days = []
    cursor = grid_start
    while cursor <= grid_end:
        days.append(cursor)
        cursor += timedelta(days=1)
    return days, first, last


def day_state(habit, day, done_dates, today=None):
    """done / missed / open / future / non-due for one day pill."""
    today = today or timezone.localdate()
    if not habit.is_due(day):
        return "rest"
    if day in done_dates:
        return "today-done" if day == today else "done"
    if day > today:
        return "future"
    return "today-open" if day == today else "missed"


# --------------------------------------------------------------------------
# aggregates
# --------------------------------------------------------------------------
def habit_view(habit, today=None):
    """Everything the habit card partial needs."""
    today = today or timezone.localdate()
    done_dates = _completed_dates(habit)
    week = []
    for day in week_dates(today):
        state = day_state(habit, day, done_dates, today)
        week.append(
            {
                "date": day.isoformat(),
                "label": day.strftime("%a"),
                "day_num": day.day,
                "state": state,
                "due": state != "rest",
            }
        )
    due_today = habit.is_due(today)
    return {
        "habit": habit,
        "id": habit.id,
        "name": habit.name,
        "icon": normalize_icon(habit.emoji),
        "category": habit.category,
        "category_label": habit.get_category_display(),
        "time_label": habit.get_time_of_day_display(),
        "frequency_label": _frequency_label(habit),
        "meta": f"{habit.get_time_of_day_display()} · {_frequency_label(habit)}",
        "streak": current_streak(habit, today),
        "best": best_streak(habit),
        "week": week,
        "done_today": today in done_dates,
        "due_today": due_today,
    }


def _frequency_label(habit):
    if habit.frequency == habit.Frequency.CUSTOM:
        names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        days = ", ".join(names[d] for d in sorted(habit.weekday_set))
        return days or "Every day"
    return habit.get_frequency_display()


def week_completion(habits, today=None):
    """(done, due, percent) for the week containing today."""
    today = today or timezone.localdate()
    done = due = 0
    for habit in habits:
        done_dates = _completed_dates(habit)
        for day in week_dates(today):
            if habit.is_due(day):
                due += 1
                if day in done_dates:
                    done += 1
    return done, due, round(done / due * 100) if due else 0


def previous_week_completion(habits, today=None):
    today = today or timezone.localdate()
    last = [d - timedelta(days=7) for d in week_dates(today)]
    done = due = 0
    for habit in habits:
        done_dates = _completed_dates(habit)
        for day in last:
            if habit.is_due(day):
                due += 1
                if day in done_dates:
                    done += 1
    return round(done / due * 100) if due else 0


def day_completion(habits, day):
    """(done, due) for one specific day."""
    done = due = 0
    for habit in habits:
        if habit.is_due(day):
            due += 1
            if habit.checkins.filter(date=day, completed=True).exists():
                done += 1
    return done, due


def today_progress(habits, today=None):
    today = today or timezone.localdate()
    done, due = day_completion(habits, today)
    return {
        "done": done,
        "due": due,
        "percent": round(done / due * 100) if due else 0,
    }


def month_grid(habits, today=None):
    """Aggregate month heatmap: every day with its completion ratio."""
    today = today or timezone.localdate()
    days, first, last = month_dates(today)
    due_by_day = {}
    done_by_day = {}
    for habit in habits:
        for d in habit.checkins.filter(
            completed=True, date__gte=days[0], date__lte=days[-1]
        ).values_list("date", flat=True):
            done_by_day[d] = done_by_day.get(d, 0) + 1
        for d in days:
            if habit.is_due(d):
                due_by_day[d] = due_by_day.get(d, 0) + 1

    cells = []
    for day in days:
        if day > today:
            state = "future"
        elif day > last or day < first:
            state = "outside"
        else:
            done = done_by_day.get(day, 0)
            due = due_by_day.get(day, 0)
            if due == 0:
                state = "rest"
            elif done == 0:
                state = "missed"
            elif done == due:
                state = "done"
            else:
                state = "partial"
        cells.append(
            {
                "date": day.isoformat(),
                "num": day.day,
                "state": "today" if day == today else state,
                "in_month": first <= day <= last,
            }
        )
    return {
        "cells": cells,
        "month_label": first.strftime("%B %Y"),
        "month_name": first.strftime("%B"),
    }


def streak_at_risk(habits, today=None):
    """Longest live streak that still owes today's check-in."""
    today = today or timezone.localdate()
    candidates = []
    for habit in habits:
        if not habit.is_due(today):
            continue
        if habit.checkins.filter(date=today, completed=True).exists():
            continue
        streak = current_streak(habit, today)
        if streak > 0:
            candidates.append((streak, habit))
    if not candidates:
        return None
    streak, habit = max(candidates, key=lambda item: item[0])
    return habit_view(habit, today)


def up_next(habits, today=None):
    """The first due-and-unfinished habit for the current part of the day."""
    today = today or timezone.localdate()
    hour = timezone.localtime().hour
    if hour < 12:
        order = ["morning", "anytime", "afternoon", "evening"]
    elif hour < 17:
        order = ["afternoon", "anytime", "evening", "morning"]
    else:
        order = ["evening", "anytime", "afternoon", "morning"]

    pending = [
        h
        for h in habits
        if h.is_due(today) and not h.checkins.filter(date=today, completed=True).exists()
    ]
    pending.sort(key=lambda h: order.index(h.time_of_day) if h.time_of_day in order else 9)
    return habit_view(pending[0], today) if pending else None


def focus_habit(habits):
    """Habit with the longest live streak — owns the month heatmap."""
    best, best_streak_value = None, -1
    for habit in habits:
        value = current_streak(habit)
        if value > best_streak_value:
            best, best_streak_value = habit, value
    return best


def weekly_bars(habits, today=None):
    """Per-day completion percentage for the current week (chart data)."""
    today = today or timezone.localdate()
    bars = []
    for day in week_dates(today):
        done, due = day_completion(habits, day)
        bars.append(
            {
                "label": day.strftime("%a"),
                "date": day.isoformat(),
                "percent": round(done / due * 100) if due else 0,
                "done": done,
                "due": due,
                "is_today": day == today,
                "is_future": day > today,
            }
        )
    return bars


def lifetime_stats(habits):
    total_checkins = sum(h.checkins.filter(completed=True).count() for h in habits)
    best = 0
    best_name = ""
    for habit in habits:
        value = best_streak(habit)
        if value > best:
            best, best_name = value, habit.name
    done30 = due30 = 0
    today = timezone.localdate()
    for habit in habits:
        done_dates = _completed_dates(habit)
        for i in range(30):
            day = today - timedelta(days=i)
            if habit.is_due(day):
                due30 += 1
                if day in done_dates:
                    done30 += 1
    return {
        "total_checkins": total_checkins,
        "best_streak": best,
        "best_streak_name": best_name,
        "rate30": round(done30 / due30 * 100) if due30 else 0,
    }


def category_breakdown(habits, today=None):
    today = today or timezone.localdate()
    groups = {}
    for habit in habits:
        done, due = day_completion([habit], today) if habit.is_due(today) else (0, 0)
        bucket = groups.setdefault(
            habit.category,
            {"label": habit.get_category_display(), "key": habit.category, "done": 0, "due": 0},
        )
        bucket["done"] += done
        bucket["due"] += due
    rows = sorted(groups.values(), key=lambda r: r["label"])
    for row in rows:
        row["percent"] = round(row["done"] / row["due"] * 100) if row["due"] else 0
    return rows


# --------------------------------------------------------------------------
# demo content
# --------------------------------------------------------------------------
DEMO_HABITS = [
    {
        "name": "Morning walk",
        "icon": "sunrise",
        "category": "health",
        "time_of_day": "morning",
        "frequency": "daily",
        "description": "45 minutes outside before the day begins",
    },
    {
        "name": "Read 20 min",
        "icon": "book-open",
        "category": "mind",
        "time_of_day": "evening",
        "frequency": "daily",
        "description": "Paper pages only — no screens",
    },
    {
        "name": "Gym",
        "icon": "dumbbell",
        "category": "body",
        "time_of_day": "afternoon",
        "frequency": "custom",
        "weekdays": "0,2,4",
        "description": "Strength session with Marco",
    },
    {
        "name": "Piano",
        "icon": "piano",
        "category": "mind",
        "time_of_day": "afternoon",
        "frequency": "daily",
        "description": "Scales, then one piece for pleasure",
    },
    {
        "name": "Night routine",
        "icon": "moon",
        "category": "selfcare",
        "time_of_day": "evening",
        "frequency": "daily",
        "reminder": "21:30",
        "description": "Stretch, journal, lights low",
    },
    {
        "name": "Water 8 glasses",
        "icon": "droplet",
        "category": "health",
        "time_of_day": "anytime",
        "frequency": "daily",
        "description": "Keep the bottle in sight",
    },
    {
        "name": "Tidy up",
        "icon": "spray-can",
        "category": "home",
        "time_of_day": "evening",
        "frequency": "weekdays",
        "description": "Ten minutes, one room at a time",
    },
    {
        "name": "Deep work block",
        "icon": "target",
        "category": "work",
        "time_of_day": "morning",
        "frequency": "weekdays",
        "description": "90 minutes, phone in the drawer",
    },
]


def seed_demo(today=None):
    """Fill an empty account with ~9 weeks of believable history."""
    from datetime import time
    import random

    from .models import CheckIn, Habit

    if Habit.objects.exists():
        return 0

    today = today or timezone.localdate()
    rng = random.Random(20261210)
    created = 0
    for position, spec in enumerate(DEMO_HABITS):
        reminder = None
        if spec.get("reminder"):
            hour, minute = spec["reminder"].split(":")
            reminder = time(int(hour), int(minute))
        habit = Habit.objects.create(
            name=spec["name"],
            emoji=spec["icon"],
            category=spec["category"],
            time_of_day=spec["time_of_day"],
            frequency=spec["frequency"],
            weekdays=spec.get("weekdays", ""),
            description=spec.get("description", ""),
            reminder=reminder,
            position=position,
        )
        created += 1

        # Believable history: high compliance, occasional misses, recent runs.
        miss_rate = {
            "health": 0.12,
            "mind": 0.18,
            "body": 0.22,
            "selfcare": 0.15,
            "home": 0.25,
            "work": 0.2,
        }.get(spec["category"], 0.2)
        run = 0  # current forced-completed run toward today
        if spec["name"] == "Morning walk":
            run = 34
        elif spec["name"] == "Read 20 min":
            run = 6
        elif spec["name"] == "Water 8 glasses":
            run = 12
        elif spec["name"] == "Night routine":
            run = 3

        for back in range(63):
            day = today - timedelta(days=back)
            if not habit.is_due(day):
                continue
            if back < run:
                completed = True
            elif back == run:
                completed = False  # the day that ended the old run
            else:
                completed = rng.random() > miss_rate
            if completed:
                CheckIn.objects.create(habit=habit, date=day, completed=True)
    return created
