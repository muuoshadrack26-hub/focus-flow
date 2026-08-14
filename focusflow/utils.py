"""
utils.py
--------
Small, self-contained helpers that don't belong to any one layer:
time formatting, notification sound, desktop notifications, and CSV export.
Everything here is best-effort — a missing OS backend should never crash
the app, it should just degrade quietly.
"""

from __future__ import annotations

import csv
import sqlite3
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Iterable


def format_minutes(total_minutes: int) -> str:
    """Format minutes as '2h 15m', '3h', or '45m'."""
    hours, minutes = divmod(int(total_minutes), 60)
    if hours and minutes:
        return f"{hours}h {minutes:02d}m"
    if hours:
        return f"{hours}h"
    return f"{minutes}m"


def format_clock(dt: datetime) -> str:
    """HH:MM:SS for the big clock display."""
    return dt.strftime("%H:%M:%S")


def format_date_heading(dt: datetime) -> str:
    """e.g. 'Monday, 20 July'."""
    return dt.strftime("%A, %-d %B") if sys.platform != "win32" else dt.strftime("%A, %d %B")


def play_notification_sound() -> None:
    """Play a short, unobtrusive sound when a session finishes.
    Runs on a background thread so it never blocks the UI loop."""

    def _play() -> None:
        try:
            if sys.platform == "win32":
                import winsound
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            elif sys.platform == "darwin":
                import os
                os.system("afplay /System/Library/Sounds/Glass.aiff")
            else:
                import os
                os.system(
                    "paplay /usr/share/sounds/freedesktop/stereo/complete.oga "
                    "2>/dev/null || printf '\\a'"
                )
        except Exception:
            print("\a", end="")  # terminal bell as a last resort

    threading.Thread(target=_play, daemon=True).start()


def show_desktop_notification(title: str, message: str) -> None:
    """Show a native desktop notification if `plyer` + a platform backend
    are available; otherwise print to the console."""
    try:
        from plyer import notification
        notification.notify(title=title, message=message, app_name="FocusFlow", timeout=6)
    except Exception:
        print(f"[FocusFlow] {title}: {message}")


def export_sessions_to_csv(sessions: Iterable[sqlite3.Row], export_path: Path) -> Path:
    """Write every session row to a CSV file and return its path."""
    export_path.parent.mkdir(parents=True, exist_ok=True)
    with open(export_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["id", "category", "duration_minutes", "start_time", "end_time", "completed"]
        )
        for row in sessions:
            writer.writerow(
                [
                    row["id"],
                    row["category"],
                    row["duration_minutes"],
                    row["start_time"],
                    row["end_time"],
                    row["completed"],
                ]
            )
    return export_path
