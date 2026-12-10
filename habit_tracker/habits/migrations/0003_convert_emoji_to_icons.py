# Convert stored emoji characters to Lucide icon keys.
from django.db import migrations

# Keep in sync with habits/icons.py (copied so the migration stays self-contained).
EMOJI_TO_ICON = {
    "✨": "sparkles",
    "🌅": "sunrise",
    "📖": "book-open",
    "🏋️": "dumbbell",
    "🏋": "dumbbell",
    "🎹": "piano",
    "🌙": "moon",
    "💧": "droplet",
    "🧺": "spray-can",
    "🎯": "target",
    "🚶": "footprints",
    "🧘": "person-standing",
    "🍳": "cooking-pot",
    "🎨": "palette",
    "✍️": "pencil",
    "✍": "pencil",
    "🛁": "bath",
    "🌿": "leaf",
    "🔥": "flame",
    "❤️": "heart",
    "❤": "heart",
}
DEFAULT_ICON = "sparkles"


def emoji_to_icons(apps, schema_editor):
    Habit = apps.get_model("habits", "Habit")
    for habit in Habit.objects.all().iterator():
        value = (habit.emoji or "").strip()
        # already an icon key
        if value and value.isascii() and " " not in value and len(value) <= 24:
            continue
        habit.emoji = EMOJI_TO_ICON.get(value, DEFAULT_ICON)
        habit.save(update_fields=["emoji"])


def icons_to_emoji(apps, schema_editor):
    """Best-effort reverse (icon keys back to a display glyph)."""
    inverse = {v: k for k, v in EMOJI_TO_ICON.items() if len(k) == 1 or k.endswith("️")}
    Habit = apps.get_model("habits", "Habit")
    for habit in Habit.objects.all().iterator():
        habit.emoji = inverse.get((habit.emoji or "").strip(), "✨")
        habit.save(update_fields=["emoji"])


class Migration(migrations.Migration):

    dependencies = [
        ("habits", "0002_alter_habit_options_habit_archived_habit_category_and_more"),
    ]

    operations = [
        migrations.RunPython(emoji_to_icons, icons_to_emoji),
    ]
