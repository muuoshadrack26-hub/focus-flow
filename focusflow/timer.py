"""
timer.py
--------
A pausable/resumable countdown timer, deliberately kept free of any UI code.
The UI drives it by calling `tick()` roughly once a second (via
CustomTkinter's `after`), and reads its properties to render the display.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum, auto
from typing import Callable, Optional

from models import FocusSession


class TimerState(Enum):
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()
    FINISHED = auto()


class FocusTimer:
    """Counts down a single focus session and reports the result."""

    def __init__(self, on_finish: Callable[[FocusSession], None]) -> None:
        """`on_finish` is called with the resulting FocusSession whenever
        the timer completes naturally or is stopped early."""
        self.on_finish = on_finish
        self.state: TimerState = TimerState.IDLE
        self.category: str = ""
        self.total_seconds: int = 0
        self.remaining_seconds: int = 0
        self.start_time: Optional[datetime] = None

    def configure(self, category: str, minutes: int) -> None:
        """Prepare a fresh session without starting the countdown."""
        self.category = category
        self.total_seconds = max(minutes, 1) * 60
        self.remaining_seconds = self.total_seconds
        self.state = TimerState.IDLE
        self.start_time = None

    def start(self) -> None:
        if self.state in (TimerState.IDLE, TimerState.PAUSED):
            if self.start_time is None:
                self.start_time = datetime.now()
            self.state = TimerState.RUNNING

    def pause(self) -> None:
        if self.state == TimerState.RUNNING:
            self.state = TimerState.PAUSED

    def toggle(self) -> None:
        """Convenience for a single Start/Pause keyboard shortcut."""
        self.pause() if self.state == TimerState.RUNNING else self.start()

    def reset(self) -> None:
        """Return to the current category/duration without logging anything."""
        self.remaining_seconds = self.total_seconds
        self.state = TimerState.IDLE
        self.start_time = None

    def tick(self) -> None:
        """Advance by one second. Safe to call even when not running."""
        if self.state != TimerState.RUNNING:
            return
        self.remaining_seconds = max(0, self.remaining_seconds - 1)
        if self.remaining_seconds == 0:
            self._finish(completed=True)

    def stop_early(self) -> Optional[FocusSession]:
        """User-initiated stop before the countdown reaches zero. Logs
        whatever elapsed as an incomplete session (only if time actually
        passed)."""
        if self.state in (TimerState.RUNNING, TimerState.PAUSED) and self.start_time:
            elapsed_minutes = round((self.total_seconds - self.remaining_seconds) / 60)
            if elapsed_minutes > 0:
                return self._finish(completed=False)
        self.reset()
        return None

    def _finish(self, completed: bool) -> FocusSession:
        self.state = TimerState.FINISHED
        elapsed_seconds = self.total_seconds - self.remaining_seconds
        duration = self.total_seconds // 60 if completed else round(elapsed_seconds / 60)
        session = FocusSession(
            category=self.category,
            duration_minutes=max(duration, 1),
            start_time=self.start_time or datetime.now(),
            end_time=datetime.now(),
            completed=completed,
        )
        self.on_finish(session)
        return session

    @property
    def is_running(self) -> bool:
        return self.state == TimerState.RUNNING

    @property
    def is_idle(self) -> bool:
        return self.state == TimerState.IDLE

    @property
    def progress(self) -> float:
        """0.0 -> just started, 1.0 -> finished. Used for progress rings/bars."""
        if self.total_seconds == 0:
            return 0.0
        return 1 - (self.remaining_seconds / self.total_seconds)

    @property
    def display_time(self) -> str:
        minutes, seconds = divmod(max(self.remaining_seconds, 0), 60)
        return f"{minutes:02d}:{seconds:02d}"
