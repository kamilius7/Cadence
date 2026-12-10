# Cadence — *small steps, steady rhythm*

A habit tracker built with Django and a **neumorphic (Soft-UI) design system**, finished
with taste: bento-grid widgets, a flame-red accent on soft grey, schedule-aware streaks,
and one-tap check-ins that feel physical.

![status](https://img.shields.io/badge/UI-neumorphism%20%2B%20bento-ebebee) ![stack](https://img.shields.io/badge/stack-Django%20%2B%20vanilla%20JS-17171c)

## Why it looks and feels this way

The interface mixes two reference families:

**1. Habit-tracker product patterns** (Loop Habit Tracker, StreakGrid, Habitify/HabitNow,
Grid, Streakly-style "Bento Momentum" concepts):
- one-tap check-in with a satisfying pop, optimistic updates, undo with a second tap
- **schedule-aware streaks** — non-due days never break a streak, and an unfinished
  *today* is neutral rather than fatal
- a GitHub-style **month heatmap** with done / partial / missed / today states
- week strip per habit for deliberate backfilling, `🔥` streak badges, "streak at risk"
  nudges, weekly recap with delta, 30-day consistency, category breakdowns
- add-habit form with emoji picker, category tints, time-of-day, and
  daily / weekdays / custom-day scheduling

**2. Neumorphism design systems on GitHub & Soft-UI references**
([TraDeThuong/Neumorphism-Design-System](https://github.com/TraDeThuong/Neumorphism-Design-System),
[jasontsemf/Neumorphism](https://github.com/jasontsemf/Neumorphism),
the neumorphism.io / color-mix shadow-recipe literature):
- **one surface token feeds every shadow pair** — dark shadow bottom-right, light
  highlight top-left, single light direction across the page
- **pressed = inset pair + `scale(0.98)`**, but state is never signalled by shadow
  direction alone (WCAG 1.4.1): colour + fill carry state too
- interactive edges get real rings/borders at 3:1 (WCAG 1.4.11) and genuine
  `:focus-visible` outlines
- **dark mode is asymmetric**, not a palette swap: highlights get dimmer and tighter,
  shadows deeper (the classic inverted-highlight mistake is deliberately avoided)
- tokens live in one place (`dashboard.css` §1) — `--neo-raised`, `--neo-inset`,
  `--neo-raised-sm` … and everything derives from the surface colour

**3. Icons & motion — pulled from the ecosystem**
- **[Lucide](https://lucide.dev)** — the shadcn/ui icon set (ISC). Individual icons
  are compiled into a single `icons.svg` sprite and used via `<use>`; the flask is
  a tiny Node script against `lucide-static`
- **[GSAP](https://gsap.com) + ScrollTrigger** (vendored, no CDN): intro choreography,
  rings that draw themselves in, count-up numerals, scroll-reveals per section,
  heatmap cell pops, and elastic micro-pops on every check-in — all gated behind
  the “Gentle motion” setting and `prefers-reduced-motion`
- Fonts are self-hosted (`@fontsource` woff2) — zero external requests

## Design decisions

| Axis | Choice |
| --- | --- |
| Palette | soft-grey canvas `#ebebee`, white & near-black cards, flame red `#ee4a2c` accent |
| Typography | Plus Jakarta Sans 700/800 display (tight `-0.05em`), DM Sans body, tabular figures |
| Layout | 12-col bento grid — hero, up-next, today rhythm, weekly recap, streak-at-risk, heatmap |
| Motion | `cubic-bezier(.34,1.45,.64,1)` pops, 0.98 press, reduced-motion respected |
| Depth | neumorphic controls on white panels, ambient card elevation over the canvas |

## Features

- ✅ Sticky nav bar with section links (Today / Habits / Momentum / New ritual) —
  scrollspy highlighting on desktop, burger + sheet menu on mobile
- ✅ Add / edit / archive habits (emoji, category, schedule, note)
- ✅ Check in per-day — click any past day to backfill, second tap undoes
- ✅ Live streaks (current + best), schedule-aware
- ✅ Daily progress rings, week bars, weekly recap with week-over-week delta
- ✅ Month momentum heatmap, category breakdown, lifetime stats
- ✅ “Up next” and “Streak at risk” smart widgets with countdown to midnight
- ✅ Filters (category × time-of-day), keyboard shortcuts (`g a`, `t`)
- ✅ Light / dark / auto theme (neumorphic both ways), soft sound, motion toggle
- ✅ Lucide icon set + GSAP motion layer (intros, scroll reveals, elastic pops)
- ✅ JSON export + one-click demo reseed, admin at `/admin/`
- ✅ Fully server-rendered — works without JavaScript, enhanced with it

## Run it

```bash
pip install -r requirements.txt
cd habit_tracker
python manage.py migrate
python manage.py seed_demo     # optional demo rhythm (~9 weeks of history)
python manage.py runserver
```

The dashboard seeds itself with demo habits on first visit.

## Project layout

```
habit_tracker/
├── habit_tracker/          # project settings & urls
└── habits/
    ├── models.py           # Habit (schedule, category, emoji) + CheckIn
    ├── services.py         # streaks, week/month grids, stats, demo seeding
    ├── views.py            # dashboard + JSON API (checkin/add/update/archive/export)
    ├── management/commands/seed_demo.py
    ├── templates/habits/   # dashboard.html + habit-card partial
    └── static/habits/
        ├── dashboard.css   # neumorphic design system (tokens → components)
        └── dashboard.js    # progressive enhancement layer
```
