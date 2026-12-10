from django.contrib import admin

from .models import CheckIn, Habit


class CheckInInline(admin.TabularInline):
    model = CheckIn
    extra = 0
    list_display = ("date", "completed")


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = ("name", "emoji", "category", "time_of_day", "frequency", "archived", "position")
    list_filter = ("category", "time_of_day", "frequency", "archived")
    search_fields = ("name", "description")
    inlines = [CheckInInline]


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ("habit", "date", "completed", "created_at")
    list_filter = ("completed", "date")
    date_hierarchy = "date"
