from django.core.management.base import BaseCommand

from habits import services
from habits.models import CheckIn, Habit


class Command(BaseCommand):
    help = "Wipe and reseed the dashboard with demo habits and ~9 weeks of history."

    def handle(self, *args, **options):
        CheckIn.objects.all().delete()
        Habit.objects.all().delete()
        created = services.seed_demo()
        self.stdout.write(self.style.SUCCESS(f"Seeded {created} demo habits."))
