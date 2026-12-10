"""Habit icon keys (Lucide names) and legacy emoji conversion.

Habits originally stored emoji characters in ``Habit.emoji``; the field now
stores a Lucide icon key (e.g. ``sunrise``). ``normalize_icon`` guarantees a
valid key so no habit ever renders a blank tile.
"""

# Curated picker palette (also used by the add/edit form).
HABIT_ICONS = [
    "sunrise",
    "book-open",
    "dumbbell",
    "piano",
    "moon",
    "droplet",
    "target",
    "sparkles",
    "flame",
    "leaf",
    "brain",
    "heart",
    "footprints",
    "cooking-pot",
    "palette",
    "spray-can",
    "bath",
    "trophy",
]

DEFAULT_ICON = "sparkles"

# Legacy emoji → Lucide key (used by the data migration and as a runtime
# fallback for anything stored before the conversion).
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

# Everything we can render (picker palette + converted legacy + nav-only keys
# that may still end up in the field).
KNOWN_ICONS = set(HABIT_ICONS) | set(EMOJI_TO_ICON.values()) | {
    "house",
    "shirt",
    "brush",
    "package",
    "pencil",
    "person-standing",
    "bike",
    "bell",
    "calendar-days",
    "circle-check",
}


def normalize_icon(value):
    """Return a renderable Lucide key for any stored value."""
    if not value:
        return DEFAULT_ICON
    value = str(value).strip()
    if value in KNOWN_ICONS:
        return value
    return EMOJI_TO_ICON.get(value, DEFAULT_ICON)
