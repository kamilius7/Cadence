import json

from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from . import services
from .icons import HABIT_ICONS, normalize_icon
from .models import CheckIn, Habit


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _habit_or_404_json(habit_id):
    try:
        return Habit.objects.get(pk=habit_id, archived=False)
    except Habit.DoesNotExist:
        return None


def _build_context():
    from datetime import datetime

    from django.utils import timezone

    habits = list(Habit.objects.filter(archived=False))
    habit_views = [services.habit_view(h) for h in habits]
    today = timezone.localdate()
    week_done = services.week_completion(habits, today)
    prev_percent = services.previous_week_completion(habits, today)
    bars = services.weekly_bars(habits, today)

    def _fmt(iso):
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%-d %b")

    return {
        "habit_views": habit_views,
        "today_progress": services.today_progress(habits, today),
        "week_bars": bars,
        "week_done": week_done,
        "prev_week_percent": prev_percent,
        "week_delta": week_done[2] - prev_percent,
        "week_delta_abs": abs(week_done[2] - prev_percent),
        "week_range_label": f"{_fmt(bars[0]['date'])} – {_fmt(bars[6]['date'])}",
        "month": services.month_grid(habits, today),
        "focus_habit": services.focus_habit(habits),
        "at_risk": services.streak_at_risk(habits, today),
        "next_up": services.up_next(habits, today),
        "stats": services.lifetime_stats(habits),
        "categories": services.category_breakdown(habits, today),
        "today": today,
        "icon_choices": HABIT_ICONS,
        "category_choices": Habit.Category.choices,
        "time_choices": Habit.TimeOfDay.choices,
        "freq_choices": Habit.Frequency.choices,
        "weekday_choices": list(enumerate(["M", "T", "W", "T", "F", "S", "S"])),
    }


# --------------------------------------------------------------------------
# pages
# --------------------------------------------------------------------------
def dashboard(request):
    if request.method == "POST":
        # No-JS fallback for the add-habit form.
        name = request.POST.get("name", "").strip()
        if name:
            weekdays = request.POST.get("weekdays", "") or ",".join(
                request.POST.getlist("weekday")
            )
            habit = Habit(
                name=name,
                emoji=normalize_icon(
                    request.POST.get("icon") or request.POST.get("emoji")
                ),
                category=request.POST.get("category", "personal"),
                time_of_day=request.POST.get("time_of_day", "anytime"),
                frequency=request.POST.get("frequency", "daily"),
                weekdays=weekdays,
                description=request.POST.get("description", "").strip(),
            )
            habit.save()
        return redirect("dashboard")

    if not Habit.objects.exists():
        services.seed_demo()

    return render(request, "habits/dashboard.html", _build_context())


# --------------------------------------------------------------------------
# JSON API (progressive enhancement on top of the server-rendered page)
# --------------------------------------------------------------------------
@require_POST
def api_checkin(request, habit_id):
    habit = _habit_or_404_json(habit_id)
    if habit is None:
        return JsonResponse({"ok": False, "error": "Unknown habit."}, status=404)

    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        payload = {}
    from django.utils import timezone

    today = timezone.localdate()
    day = today
    if payload.get("date"):
        try:
            from datetime import date as _date

            day = _date.fromisoformat(str(payload["date"]))
        except ValueError:
            pass

    if not habit.is_due(day):
        return JsonResponse(
            {"ok": False, "error": "This habit is not scheduled on that day."}, status=400
        )

    wants_done = payload.get("done")
    checkin, created = CheckIn.objects.get_or_create(habit=habit, date=day)
    if wants_done is None:
        # Tap semantics: an existing completed check-in toggles off.
        wants_done = created or not checkin.completed
    checkin.completed = bool(wants_done)
    if not checkin.completed:
        checkin.delete()
        done_state = False
    else:
        checkin.save()
        done_state = True

    from . import services as svc

    view = svc.habit_view(habit, today)
    progress = svc.today_progress(
        list(Habit.objects.filter(archived=False)), today
    )
    return JsonResponse(
        {
            "ok": True,
            "habit_id": habit.id,
            "date": day.isoformat(),
            "done": done_state,
            "streak": view["streak"],
            "week": view["week"],
            "done_today": view["done_today"],
            "progress": progress,
            "bars": svc.weekly_bars(list(Habit.objects.filter(archived=False)), today),
        }
    )


@require_POST
def api_habit_add(request):
    name = request.POST.get("name", "").strip()
    if not name:
        return JsonResponse({"ok": False, "error": "Give the habit a name."}, status=400)
    weekdays = request.POST.get("weekdays", "") or ",".join(request.POST.getlist("weekday"))
    habit = Habit(
        name=name,
        emoji=normalize_icon(request.POST.get("icon") or request.POST.get("emoji")),
        category=request.POST.get("category", "personal"),
        time_of_day=request.POST.get("time_of_day", "anytime"),
        frequency=request.POST.get("frequency", "daily"),
        weekdays=weekdays,
        description=request.POST.get("description", "").strip(),
        position=Habit.objects.filter(archived=False).count(),
    )
    habit.save()
    from . import services as svc

    view = svc.habit_view(habit)
    return JsonResponse(
        {
            "ok": True,
            "habit_id": habit.id,
            "card_html": _render_card(view),
            "progress": svc.today_progress(list(Habit.objects.filter(archived=False))),
        }
    )


@require_POST
def api_habit_update(request, habit_id):
    habit = _habit_or_404_json(habit_id)
    if habit is None:
        return JsonResponse({"ok": False, "error": "Unknown habit."}, status=404)
    name = request.POST.get("name", "").strip()
    if name:
        habit.name = name
    habit.emoji = normalize_icon(
        request.POST.get("icon") or request.POST.get("emoji") or habit.emoji
    )
    habit.category = request.POST.get("category", habit.category)
    habit.time_of_day = request.POST.get("time_of_day", habit.time_of_day)
    habit.frequency = request.POST.get("frequency", habit.frequency)
    habit.weekdays = (
        request.POST.get("weekdays")
        or ",".join(request.POST.getlist("weekday"))
        or habit.weekdays
    )
    habit.description = request.POST.get("description", habit.description).strip()
    habit.save()
    from . import services as svc

    view = svc.habit_view(habit)
    return JsonResponse({"ok": True, "habit_id": habit.id, "card_html": _render_card(view)})


@require_POST
def api_habit_archive(request, habit_id):
    habit = _habit_or_404_json(habit_id)
    if habit is None:
        return JsonResponse({"ok": False, "error": "Unknown habit."}, status=404)
    habit.archived = True
    habit.save()
    from . import services as svc

    return JsonResponse(
        {
            "ok": True,
            "habit_id": habit.id,
            "progress": svc.today_progress(list(Habit.objects.filter(archived=False))),
        }
    )


@require_POST
def api_reseed(request):
    CheckIn.objects.all().delete()
    Habit.objects.all().delete()
    services.seed_demo()
    return JsonResponse({"ok": True, "url": reverse("dashboard")})


@require_GET
def api_export(request):
    habits = []
    for habit in Habit.objects.all():
        habits.append(
            {
                "name": habit.name,
                "emoji": habit.emoji,
                "category": habit.category,
                "time_of_day": habit.time_of_day,
                "frequency": habit.frequency,
                "weekdays": habit.weekdays,
                "description": habit.description,
                "archived": habit.archived,
                "checkins": [
                    {"date": c.date.isoformat(), "completed": c.completed}
                    for c in habit.checkins.all()
                ],
            }
        )
    response = JsonResponse({"exported_from": "Cadence", "habits": habits})
    response["Content-Disposition"] = 'attachment; filename="cadence-export.json"'
    return response


def _render_card(view):
    from django.template.loader import render_to_string

    return render_to_string("habits/partials/habit_card.html", {"hv": view})
