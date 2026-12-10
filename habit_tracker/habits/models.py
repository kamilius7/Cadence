from django.db import models
from django.utils import timezone


class Habit(models.Model):
    """A recurring ritual the user wants to keep in rhythm."""

    class Category(models.TextChoices):
        HEALTH = "health", "Health"
        MIND = "mind", "Mind"
        BODY = "body", "Body"
        SELFCARE = "selfcare", "Selfcare"
        HOME = "home", "Home"
        WORK = "work", "Work"
        PERSONAL = "personal", "Personal"

    class TimeOfDay(models.TextChoices):
        MORNING = "morning", "Morning"
        AFTERNOON = "afternoon", "Afternoon"
        EVENING = "evening", "Evening"
        ANYTIME = "anytime", "Anytime"

    class Frequency(models.TextChoices):
        DAILY = "daily", "Every day"
        WEEKDAYS = "weekdays", "Weekdays"
        CUSTOM = "custom", "Custom days"

    name = models.CharField(max_length=100)
    description = models.CharField(max_length=240, blank=True)
    emoji = models.CharField(max_length=8, default="✨")
    category = models.CharField(
        max_length=12, choices=Category.choices, default=Category.PERSONAL
    )
    time_of_day = models.CharField(
        max_length=12, choices=TimeOfDay.choices, default=TimeOfDay.ANYTIME
    )
    frequency = models.CharField(
        max_length=10, choices=Frequency.choices, default=Frequency.DAILY
    )
    # Weekdays this habit is due on, Monday=0 … Sunday=6, stored as "0,2,4".
    weekdays = models.CharField(max_length=20, blank=True)
    reminder = models.TimeField(null=True, blank=True)
    position = models.PositiveIntegerField(default=0)
    archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "created_at"]

    def __str__(self):
        return self.name

    # -- scheduling -------------------------------------------------
    @property
    def weekday_set(self):
        if self.frequency == self.Frequency.DAILY:
            return set(range(7))
        if self.frequency == self.Frequency.WEEKDAYS:
            return set(range(5))
        days = {int(d) for d in self.weekdays.split(",") if d.strip().isdigit()}
        return days or set(range(7))

    def is_due(self, day=None):
        day = day or timezone.localdate()
        return day.weekday() in self.weekday_set

    # -- streaks (schedule-aware: non-due days never break a streak) --
    def streak(self, today=None):
        from . import services

        return services.current_streak(self, today)

    def best_streak(self):
        from . import services

        return services.best_streak(self)


class CheckIn(models.Model):
    """One completion record per habit per day."""

    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="checkins")
    date = models.DateField()
    completed = models.BooleanField(default=True)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["habit", "date"], name="unique_habit_day")
        ]

    def __str__(self):
        mark = "✓" if self.completed else "·"
        return f"{mark} {self.habit.name} — {self.date.isoformat()}"
