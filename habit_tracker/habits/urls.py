from django.urls import path

from . import views

app_name = "habits"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("habits/add", views.api_habit_add, name="habit_add"),
    path("habits/reseed", views.api_reseed, name="reseed"),
    path("habits/export", views.api_export, name="export"),
    path("habits/<int:habit_id>/checkin", views.api_checkin, name="checkin"),
    path("habits/<int:habit_id>/update", views.api_habit_update, name="habit_update"),
    path("habits/<int:habit_id>/archive", views.api_habit_archive, name="habit_archive"),
]
