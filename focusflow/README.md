# FocusFlow

A calm, minimal desktop timer for balancing **Python**, **Blender**, and
**School** — built with Python 3.13 and CustomTkinter.

## Features

- Live digital clock, current focus indicator, and a large countdown timer
- Category switcher (Python / Blender / School) with per-category accent colors
- Duration presets (25 / 45 / 60 min) or a custom duration
- Start / Pause / Reset, with completed sessions auto-logged to SQLite
- Sound + desktop notification when a session finishes
- Dashboard with Today / This Week / This Month totals and progress bars
  against daily goals
- Fullscreen Focus Mode that hides everything but the timer
- Keyboard shortcuts: `Space` start/pause, `R` reset, `F` focus mode, `Esc` exit focus mode
- One-click CSV export of your full session history

## Project structure

```
focusflow/
├── main.py        # entry point
├── database.py     # SQLite persistence (sessions, goals)
├── timer.py        # UI-agnostic countdown state machine
├── ui.py           # CustomTkinter interface
├── models.py       # Category enum + FocusSession dataclass
├── utils.py        # formatting, sound, notifications, CSV export
├── assets/
├── data/
│   └── focusflow.db   # created automatically on first run
└── README.md
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

`plyer` is optional — if it or its platform backend isn't available,
notifications simply print to the console instead of crashing the app.

## Notes on design

- All business logic (`timer.py`, `database.py`) is fully decoupled from
  the UI, so it can be unit-tested or reused with a different frontend.
- Colors, fonts, and spacing are defined as tokens at the top of `ui.py`
  so the whole look can be re-themed from one place.
- Daily goals default to 2 hours per category; adjust them via
  `Database.set_goal()` (a settings panel is a natural next addition).
