"""
ui.py
-----
The entire visual layer of FocusFlow, built with CustomTkinter. This module
only knows how to render state and forward user actions — all business
logic lives in `timer.py`, all persistence lives in `database.py`.

Design language: dark, calm, generously spaced, minimal chrome. Inspired by
Notion / Linear / Raycast — big legible type, few colors, no clutter.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

import customtkinter as ctk

from database import Database
from models import Category, FocusSession
from timer import FocusTimer, TimerState
from utils import (
    export_sessions_to_csv,
    format_minutes,
    play_notification_sound,
    show_desktop_notification,
)

# ---------------------------------------------------------------------------
# Design tokens — one place to tune the entire look of the app.
# ---------------------------------------------------------------------------

BG = "#0d0d10"          # window background
SURFACE = "#17171c"     # cards / panels
SURFACE_ALT = "#1e1e24"  # hovered / secondary surfaces
BORDER = "#26262e"
TEXT_PRIMARY = "#f2f2f5"
TEXT_SECONDARY = "#8b8b96"
TEXT_MUTED = "#5a5a66"

ACCENT = {
    Category.PYTHON.value: "#5b8def",
    Category.BLENDER.value: "#f2994a",
    Category.SCHOOL.value: "#3ecf8e",
}

FONT_FAMILY = "Segoe UI" if ctk.get_appearance_mode else "Helvetica"

DURATION_PRESETS = {"25 min": 25, "45 min": 45, "60 min": 60}


class FocusFlowApp(ctk.CTk):
    """Root application window."""

    def __init__(self, db: Optional[Database] = None) -> None:
        super().__init__()
        self.db = db or Database()
        self.timer = FocusTimer(on_finish=self._handle_session_finished)

        self.selected_category = ctk.StringVar(value=Category.PYTHON.value)
        self.selected_duration_label = ctk.StringVar(value="25 min")
        self.custom_minutes: Optional[int] = None
        self.focus_mode = False

        self._configure_window()
        self._build_layout()
        self._bind_shortcuts()

        self.timer.configure(self.selected_category.get(), 25)
        self._refresh_timer_display()
        self._refresh_stats()

        self._tick_clock()
        self._tick_timer()

    # ------------------------------------------------------------------
    # Window / theme setup
    # ------------------------------------------------------------------

    def _configure_window(self) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("FocusFlow")
        self.geometry("980x760")
        self.minsize(760, 640)
        self.configure(fg_color=BG)

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_topbar()

        self.main_area = ctk.CTkFrame(self, fg_color="transparent")
        self.main_area.grid(row=1, column=0, sticky="nsew", padx=40, pady=(10, 30))
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(0, weight=0)  # clock/focus/timer
        self.main_area.grid_rowconfigure(1, weight=0)  # controls
        self.main_area.grid_rowconfigure(2, weight=1)  # stats

        self._build_timer_section(self.main_area)
        self._build_controls_section(self.main_area)
        self.stats_section = self._build_stats_section(self.main_area)

    def _build_topbar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent", height=56)
        bar.grid(row=0, column=0, sticky="ew", padx=40, pady=(24, 0))
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar, text="FocusFlow", font=(FONT_FAMILY, 20, "bold"), text_color=TEXT_PRIMARY
        ).grid(row=0, column=0, sticky="w")

        actions = ctk.CTkFrame(bar, fg_color="transparent")
        actions.grid(row=0, column=2, sticky="e")

        ctk.CTkButton(
            actions, text="Export CSV", width=110, height=32,
            fg_color=SURFACE, hover_color=SURFACE_ALT, text_color=TEXT_SECONDARY,
            border_width=1, border_color=BORDER, corner_radius=8,
            font=(FONT_FAMILY, 12), command=self._export_csv,
        ).pack(side="left", padx=(0, 8))

        self.focus_mode_btn = ctk.CTkButton(
            actions, text="Focus Mode  (F)", width=140, height=32,
            fg_color=SURFACE, hover_color=SURFACE_ALT, text_color=TEXT_SECONDARY,
            border_width=1, border_color=BORDER, corner_radius=8,
            font=(FONT_FAMILY, 12), command=self.toggle_focus_mode,
        )
        self.focus_mode_btn.pack(side="left")

    # ------------------------------------------------------------------
    # Clock / focus / countdown
    # ------------------------------------------------------------------

    def _build_timer_section(self, parent: ctk.CTkFrame) -> None:
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.grid(row=0, column=0, sticky="ew", pady=(20, 10))
        section.grid_columnconfigure(0, weight=1)

        self.clock_label = ctk.CTkLabel(
            section, text="00:00:00", font=(FONT_FAMILY, 30, "normal"),
            text_color=TEXT_MUTED,
        )
        self.clock_label.grid(row=0, column=0, pady=(0, 4))

        self.focus_label = ctk.CTkLabel(
            section, text=Category.PYTHON.value, font=(FONT_FAMILY, 16, "bold"),
            text_color=ACCENT[Category.PYTHON.value],
        )
        self.focus_label.grid(row=1, column=0, pady=(0, 18))

        self.timer_label = ctk.CTkLabel(
            section, text="25:00", font=(FONT_FAMILY, 96, "bold"), text_color=TEXT_PRIMARY,
        )
        self.timer_label.grid(row=2, column=0)

        self.timer_progress = ctk.CTkProgressBar(
            section, width=360, height=6, corner_radius=3,
            fg_color=SURFACE, progress_color=ACCENT[Category.PYTHON.value],
        )
        self.timer_progress.set(0)
        self.timer_progress.grid(row=3, column=0, pady=(22, 0))

    # ------------------------------------------------------------------
    # Controls: category, duration, start/pause/reset
    # ------------------------------------------------------------------

    def _build_controls_section(self, parent: ctk.CTkFrame) -> None:
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.grid(row=1, column=0, sticky="ew", pady=(10, 30))
        section.grid_columnconfigure(0, weight=1)

        # Category selector
        cat_row = ctk.CTkFrame(section, fg_color="transparent")
        cat_row.grid(row=0, column=0, pady=(0, 14))
        self.category_buttons: dict[str, ctk.CTkButton] = {}
        for cat in Category.list():
            btn = ctk.CTkButton(
                cat_row, text=cat, width=110, height=36, corner_radius=8,
                font=(FONT_FAMILY, 13, "bold"),
                fg_color=ACCENT[cat] if cat == self.selected_category.get() else SURFACE,
                text_color=TEXT_PRIMARY if cat == self.selected_category.get() else TEXT_SECONDARY,
                hover_color=ACCENT[cat],
                command=lambda c=cat: self._select_category(c),
            )
            btn.pack(side="left", padx=6)
            self.category_buttons[cat] = btn

        # Duration selector
        dur_row = ctk.CTkFrame(section, fg_color="transparent")
        dur_row.grid(row=1, column=0, pady=(0, 20))
        self.duration_buttons: dict[str, ctk.CTkButton] = {}
        for label in DURATION_PRESETS:
            btn = ctk.CTkButton(
                dur_row, text=label, width=90, height=30, corner_radius=8,
                font=(FONT_FAMILY, 12),
                fg_color=SURFACE_ALT if label == self.selected_duration_label.get() else "transparent",
                text_color=TEXT_PRIMARY if label == self.selected_duration_label.get() else TEXT_SECONDARY,
                border_width=1, border_color=BORDER, hover_color=SURFACE_ALT,
                command=lambda l=label: self._select_duration_preset(l),
            )
            btn.pack(side="left", padx=4)
            self.duration_buttons[label] = btn

        self.custom_entry = ctk.CTkEntry(
            dur_row, width=70, height=30, corner_radius=8,
            placeholder_text="Custom", fg_color="transparent",
            border_width=1, border_color=BORDER, text_color=TEXT_PRIMARY,
            font=(FONT_FAMILY, 12), justify="center",
        )
        self.custom_entry.pack(side="left", padx=(10, 0))
        self.custom_entry.bind("<Return>", lambda _e: self._select_duration_custom())

        # Start / Pause / Reset
        btn_row = ctk.CTkFrame(section, fg_color="transparent")
        btn_row.grid(row=2, column=0)

        self.start_pause_btn = ctk.CTkButton(
            btn_row, text="Start", width=140, height=44, corner_radius=10,
            font=(FONT_FAMILY, 14, "bold"),
            fg_color=ACCENT[self.selected_category.get()], hover_color=SURFACE_ALT,
            command=self.toggle_start_pause,
        )
        self.start_pause_btn.pack(side="left", padx=8)

        ctk.CTkButton(
            btn_row, text="Reset", width=110, height=44, corner_radius=10,
            font=(FONT_FAMILY, 14), fg_color=SURFACE, hover_color=SURFACE_ALT,
            text_color=TEXT_SECONDARY, border_width=1, border_color=BORDER,
            command=self.reset_timer,
        ).pack(side="left", padx=8)

    # ------------------------------------------------------------------
    # Stats dashboard
    # ------------------------------------------------------------------

    def _build_stats_section(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=SURFACE, corner_radius=16)
        card.grid(row=2, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(22, 8))
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            header, text="Statistics", font=(FONT_FAMILY, 16, "bold"), text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, sticky="w")

        self.range_selector = ctk.CTkSegmentedButton(
            header, values=["Today", "This Week", "This Month"],
            font=(FONT_FAMILY, 12), fg_color=SURFACE_ALT,
            selected_color=BORDER, selected_hover_color=BORDER,
            unselected_color=SURFACE_ALT, text_color=TEXT_PRIMARY,
            command=lambda _v: self._refresh_stats(),
        )
        self.range_selector.set("Today")
        self.range_selector.grid(row=0, column=2, sticky="e")

        self.stats_rows_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.stats_rows_frame.grid(row=1, column=0, sticky="ew", padx=28, pady=(8, 4))
        self.stats_rows_frame.grid_columnconfigure(0, weight=1)

        self.stat_widgets: dict[str, dict] = {}
        for cat in Category.list():
            self.stat_widgets[cat] = self._build_stat_row(self.stats_rows_frame, cat)

        divider = ctk.CTkFrame(card, fg_color=BORDER, height=1)
        divider.grid(row=2, column=0, sticky="ew", padx=28, pady=(14, 14))

        total_row = ctk.CTkFrame(card, fg_color="transparent")
        total_row.grid(row=3, column=0, sticky="ew", padx=28, pady=(0, 24))
        total_row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            total_row, text="Today's Total", font=(FONT_FAMILY, 13),
            text_color=TEXT_SECONDARY,
        ).grid(row=0, column=0, sticky="w")
        self.total_label = ctk.CTkLabel(
            total_row, text="0h", font=(FONT_FAMILY, 20, "bold"), text_color=TEXT_PRIMARY,
        )
        self.total_label.grid(row=0, column=2, sticky="e")

        return card

    def _build_stat_row(self, parent: ctk.CTkFrame, category: str) -> dict:
        row_index = Category.list().index(category)
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.grid(row=row_index, column=0, sticky="ew", pady=6)
        row.grid_columnconfigure(1, weight=1)

        dot = ctk.CTkLabel(
            row, text="●", font=(FONT_FAMILY, 12), text_color=ACCENT[category], width=16,
        )
        dot.grid(row=0, column=0, sticky="w")

        name = ctk.CTkLabel(
            row, text=category, font=(FONT_FAMILY, 13), text_color=TEXT_PRIMARY, width=80,
            anchor="w",
        )
        name.grid(row=0, column=0, sticky="w", padx=(20, 0))

        bar = ctk.CTkProgressBar(
            row, height=6, corner_radius=3, fg_color=SURFACE_ALT,
            progress_color=ACCENT[category],
        )
        bar.set(0)
        bar.grid(row=0, column=1, sticky="ew", padx=16)

        value = ctk.CTkLabel(
            row, text="0m", font=(FONT_FAMILY, 13), text_color=TEXT_SECONDARY, width=70,
            anchor="e",
        )
        value.grid(row=0, column=2, sticky="e")

        return {"bar": bar, "value": value}

    def _refresh_stats(self) -> None:
        range_choice = self.range_selector.get()
        if range_choice == "This Week":
            totals = self.db.week_totals()
        elif range_choice == "This Month":
            totals = self.db.month_totals()
        else:
            totals = self.db.today_totals()

        goals = self.db.get_goals()
        for cat in Category.list():
            minutes = totals.get(cat, 0)
            widgets = self.stat_widgets[cat]
            widgets["value"].configure(text=format_minutes(minutes))
            goal = max(goals.get(cat, 1), 1)
            widgets["bar"].set(min(minutes / goal, 1.0))

        label = "Today's Total" if range_choice == "Today" else f"{range_choice} Total"
        total_minutes = sum(totals.values())
        # Update the label text next to the total (first child of total_row's parent)
        total_row = self.total_label.master
        total_row.grid_slaves(row=0, column=0)[0].configure(text=label)
        self.total_label.configure(text=format_minutes(total_minutes))

    # ------------------------------------------------------------------
    # Category / duration selection
    # ------------------------------------------------------------------

    def _select_category(self, category: str) -> None:
        self.selected_category.set(category)
        for cat, btn in self.category_buttons.items():
            active = cat == category
            btn.configure(
                fg_color=ACCENT[cat] if active else SURFACE,
                text_color=TEXT_PRIMARY if active else TEXT_SECONDARY,
            )
        self.focus_label.configure(text=category, text_color=ACCENT[category])
        self.start_pause_btn.configure(fg_color=ACCENT[category])
        self.timer_progress.configure(progress_color=ACCENT[category])
        if self.timer.is_idle:
            self.timer.configure(category, self._current_duration_minutes())
            self._refresh_timer_display()

    def _select_duration_preset(self, label: str) -> None:
        self.selected_duration_label.set(label)
        self.custom_minutes = None
        self.custom_entry.delete(0, "end")
        for lbl, btn in self.duration_buttons.items():
            active = lbl == label
            btn.configure(
                fg_color=SURFACE_ALT if active else "transparent",
                text_color=TEXT_PRIMARY if active else TEXT_SECONDARY,
            )
        if self.timer.is_idle:
            self.timer.configure(self.selected_category.get(), self._current_duration_minutes())
            self._refresh_timer_display()

    def _select_duration_custom(self) -> None:
        raw = self.custom_entry.get().strip()
        if not raw.isdigit() or int(raw) <= 0:
            return
        self.custom_minutes = int(raw)
        self.selected_duration_label.set("")
        for btn in self.duration_buttons.values():
            btn.configure(fg_color="transparent", text_color=TEXT_SECONDARY)
        if self.timer.is_idle:
            self.timer.configure(self.selected_category.get(), self._current_duration_minutes())
            self._refresh_timer_display()

    def _current_duration_minutes(self) -> int:
        if self.custom_minutes:
            return self.custom_minutes
        return DURATION_PRESETS.get(self.selected_duration_label.get(), 25)

    # ------------------------------------------------------------------
    # Timer control
    # ------------------------------------------------------------------

    def toggle_start_pause(self) -> None:
        if self.timer.state == TimerState.FINISHED or self.timer.is_idle:
            self.timer.configure(self.selected_category.get(), self._current_duration_minutes())
        self.timer.toggle()
        self._sync_start_pause_button()

    def reset_timer(self) -> None:
        self.timer.stop_early()
        self.timer.configure(self.selected_category.get(), self._current_duration_minutes())
        self._sync_start_pause_button()
        self._refresh_timer_display()
        self._refresh_stats()

    def _sync_start_pause_button(self) -> None:
        self.start_pause_btn.configure(text="Pause" if self.timer.is_running else "Start")

    def _handle_session_finished(self, session: FocusSession) -> None:
        self.db.save_session(session)
        if session.completed:
            play_notification_sound()
            show_desktop_notification(
                "Focus session complete",
                f"{session.category}: {format_minutes(session.duration_minutes)} logged.",
            )
        self.timer.configure(self.selected_category.get(), self._current_duration_minutes())
        self._sync_start_pause_button()
        self._refresh_stats()

    def _tick_timer(self) -> None:
        self.timer.tick()
        self._refresh_timer_display()
        self.after(1000, self._tick_timer)

    def _refresh_timer_display(self) -> None:
        self.timer_label.configure(text=self.timer.display_time)
        self.timer_progress.set(self.timer.progress)

    def _tick_clock(self) -> None:
        self.clock_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self._tick_clock)

    # ------------------------------------------------------------------
    # Focus mode (fullscreen, distraction-free)
    # ------------------------------------------------------------------

    def toggle_focus_mode(self) -> None:
        self.focus_mode = not self.focus_mode
        if self.focus_mode:
            self.attributes("-fullscreen", True)
            self.stats_section.grid_remove()
        else:
            self.attributes("-fullscreen", False)
            self.stats_section.grid()

    def exit_focus_mode(self) -> None:
        if self.focus_mode:
            self.toggle_focus_mode()

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _export_csv(self) -> None:
        sessions = self.db.all_sessions()
        export_path = Path.home() / "Downloads" / "focusflow_export.csv"
        try:
            path = export_sessions_to_csv(sessions, export_path)
        except Exception:
            export_path = Path(__file__).parent / "data" / "focusflow_export.csv"
            path = export_sessions_to_csv(sessions, export_path)
        show_desktop_notification("Export complete", f"Saved to {path}")

    # ------------------------------------------------------------------
    # Keyboard shortcuts
    # ------------------------------------------------------------------

    def _bind_shortcuts(self) -> None:
        self.bind("<space>", lambda _e: self.toggle_start_pause())
        self.bind("r", lambda _e: self.reset_timer())
        self.bind("R", lambda _e: self.reset_timer())
        self.bind("f", lambda _e: self.toggle_focus_mode())
        self.bind("F", lambda _e: self.toggle_focus_mode())
        self.bind("<Escape>", lambda _e: self.exit_focus_mode())
