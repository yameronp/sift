"""
Sift — Settings View
Theme toggle, scan path configuration, and threshold adjustments.
"""

import customtkinter as ctk

from ui.components import Colors, Fonts, ScrollableCardFrame
from config import (
    LARGE_FILE_THRESHOLD_MB, OLD_FILE_THRESHOLD_DAYS,
    TEMP_DIRECTORIES, DOWNLOADS_FOLDER, CACHE_DIRECTORIES,
    get_available_drives,
)


class SettingsView(ctk.CTkFrame):
    """Settings tab — theme, paths, and thresholds."""

    def __init__(self, master, app_controller=None, **kwargs):
        super().__init__(master, fg_color=Colors.BG_DARK, **kwargs)
        self.app_controller = app_controller

        self._build_ui()

    def _build_ui(self):
        # ─── Header ────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(25, 5))

        title = ctk.CTkLabel(
            header, text="Settings", font=Fonts.HEADING,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        title.pack(side="left")

        subtitle = ctk.CTkLabel(
            self, text="Customize Sift to your preferences",
            font=Fonts.SMALL, text_color=Colors.TEXT_SECONDARY, anchor="w",
        )
        subtitle.pack(fill="x", padx=30, pady=(0, 20))

        # ─── Scrollable Content ────────────────────────────────────
        content = ScrollableCardFrame(self)
        content.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # ─── Appearance Section ────────────────────────────────────
        self._section_header(content, "\U0001F3A8  Appearance")

        appearance_card = self._card(content)

        # Theme toggle
        theme_row = ctk.CTkFrame(appearance_card, fg_color="transparent")
        theme_row.pack(fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            theme_row, text="Theme", font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        ).pack(side="left")

        ctk.CTkLabel(
            theme_row, text="Switch between dark and light mode",
            font=Fonts.SMALL, text_color=Colors.TEXT_MUTED, anchor="w",
        ).pack(side="left", padx=(12, 0))

        self.theme_switch = ctk.CTkSwitch(
            theme_row, text="", width=48,
            fg_color=Colors.BG_INPUT,
            progress_color=Colors.PRIMARY,
            button_color=Colors.TEXT_PRIMARY,
            button_hover_color=Colors.PRIMARY_LIGHT,
            command=self._toggle_theme,
        )
        self.theme_switch.pack(side="right")
        self.theme_switch.select()  # Dark mode on by default

        theme_label = ctk.CTkLabel(
            theme_row, text="Dark Mode", font=Fonts.SMALL_BOLD,
            text_color=Colors.PRIMARY,
        )
        theme_label.pack(side="right", padx=(0, 8))
        self.theme_label = theme_label

        # ─── Scan Thresholds Section ──────────────────────────────
        self._section_header(content, "\u2699\uFE0F  Scan Thresholds")

        thresholds_card = self._card(content)

        # Large file threshold
        self._slider_setting(
            thresholds_card,
            label="Large File Threshold",
            description="Files larger than this will be flagged",
            min_val=50, max_val=2000, default_val=LARGE_FILE_THRESHOLD_MB,
            format_func=lambda v: f"{int(v)} MB",
        )

        # Separator
        ctk.CTkFrame(
            thresholds_card, fg_color=Colors.BORDER, height=1,
        ).pack(fill="x", padx=20, pady=4)

        # Old file threshold
        self._slider_setting(
            thresholds_card,
            label="Old Downloads Threshold",
            description="Downloads older than this will be flagged",
            min_val=7, max_val=365, default_val=OLD_FILE_THRESHOLD_DAYS,
            format_func=lambda v: f"{int(v)} days",
        )

        # ─── Scan Targets Section ─────────────────────────────────
        self._section_header(content, "\U0001F4C1  Scan Targets")

        targets_card = self._card(content)

        # Drive selection
        drives_row = ctk.CTkFrame(targets_card, fg_color="transparent")
        drives_row.pack(fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            drives_row, text="Target Drives", font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            drives_row, text="Select which drives to scan during full scans",
            font=Fonts.SMALL, text_color=Colors.TEXT_MUTED, anchor="w",
        ).pack(fill="x", pady=(2, 8))

        drives_grid = ctk.CTkFrame(drives_row, fg_color="transparent")
        drives_grid.pack(fill="x")

        self.drive_vars = {}
        for drive in get_available_drives():
            var = ctk.BooleanVar(value=True)
            self.drive_vars[drive] = var

            check = ctk.CTkCheckBox(
                drives_grid, text=f"  {drive}", variable=var,
                font=Fonts.BODY,
                fg_color=Colors.PRIMARY,
                hover_color=Colors.PRIMARY_HOVER,
                border_color=Colors.BORDER,
                text_color=Colors.TEXT_PRIMARY,
                corner_radius=6,
            )
            check.pack(side="left", padx=(0, 16), pady=4)

        # Separator
        ctk.CTkFrame(
            targets_card, fg_color=Colors.BORDER, height=1,
        ).pack(fill="x", padx=20, pady=4)

        # Scanned directories info
        dirs_row = ctk.CTkFrame(targets_card, fg_color="transparent")
        dirs_row.pack(fill="x", padx=20, pady=12)

        ctk.CTkLabel(
            dirs_row, text="Default Scan Locations", font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            dirs_row, text="These directories are always scanned:",
            font=Fonts.SMALL, text_color=Colors.TEXT_MUTED, anchor="w",
        ).pack(fill="x", pady=(2, 8))

        locations = TEMP_DIRECTORIES + [DOWNLOADS_FOLDER] + CACHE_DIRECTORIES[:3]
        for loc in locations:
            if loc:
                loc_label = ctk.CTkLabel(
                    dirs_row, text=f"  \u2022  {loc}",
                    font=Fonts.SMALL, text_color=Colors.TEXT_SECONDARY,
                    anchor="w",
                )
                loc_label.pack(fill="x", pady=1)

        # ─── About Section ────────────────────────────────────────
        self._section_header(content, "\u2139\uFE0F  About")

        about_card = self._card(content)

        about_inner = ctk.CTkFrame(about_card, fg_color="transparent")
        about_inner.pack(fill="x", padx=20, pady=16)

        ctk.CTkLabel(
            about_inner, text="Sift", font=("Segoe UI", 28, "bold"),
            text_color=Colors.PRIMARY, anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            about_inner, text="Local Storage Optimization Tool",
            font=Fonts.BODY, text_color=Colors.TEXT_SECONDARY, anchor="w",
        ).pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            about_inner, text="Version 1.0.0",
            font=Fonts.SMALL, text_color=Colors.TEXT_MUTED, anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            about_inner,
            text="A transparent utility to identify and remove\nunnecessary files from your local storage.",
            font=Fonts.SMALL, text_color=Colors.TEXT_MUTED, anchor="w",
            justify="left",
        ).pack(fill="x", pady=(4, 0))

    # ─── Helpers ───────────────────────────────────────────────────────────────

    def _section_header(self, parent, text: str):
        """Create a section header."""
        label = ctk.CTkLabel(
            parent, text=text, font=Fonts.SUBHEADING,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        label.pack(fill="x", padx=10, pady=(16, 8))

    def _card(self, parent):
        """Create a settings card."""
        card = ctk.CTkFrame(
            parent, fg_color=Colors.BG_CARD,
            corner_radius=16, border_width=1, border_color=Colors.BORDER,
        )
        card.pack(fill="x", padx=10, pady=(0, 4))
        return card

    def _slider_setting(self, parent, label: str, description: str,
                        min_val: int, max_val: int, default_val: int,
                        format_func=None):
        """Create a slider setting row."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=12)

        header = ctk.CTkFrame(row, fg_color="transparent")
        header.pack(fill="x")

        ctk.CTkLabel(
            header, text=label, font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        ).pack(side="left")

        value_label = ctk.CTkLabel(
            header, text=format_func(default_val) if format_func else str(default_val),
            font=Fonts.BODY_BOLD, text_color=Colors.PRIMARY, anchor="e",
        )
        value_label.pack(side="right")

        ctk.CTkLabel(
            row, text=description, font=Fonts.SMALL,
            text_color=Colors.TEXT_MUTED, anchor="w",
        ).pack(fill="x", pady=(2, 8))

        def on_change(val):
            value_label.configure(
                text=format_func(val) if format_func else str(int(val))
            )

        slider = ctk.CTkSlider(
            row, from_=min_val, to=max_val,
            number_of_steps=(max_val - min_val) // 10,
            fg_color=Colors.BG_INPUT,
            progress_color=Colors.PRIMARY,
            button_color=Colors.TEXT_PRIMARY,
            button_hover_color=Colors.PRIMARY_LIGHT,
            height=16,
            command=on_change,
        )
        slider.set(default_val)
        slider.pack(fill="x")

    def _toggle_theme(self):
        """Toggle dark/light theme."""
        if self.theme_switch.get():
            ctk.set_appearance_mode("dark")
            self.theme_label.configure(text="Dark Mode")
        else:
            ctk.set_appearance_mode("light")
            self.theme_label.configure(text="Light Mode")

    def get_settings(self) -> dict:
        """Get current settings values."""
        return {
            "selected_drives": [
                drive for drive, var in self.drive_vars.items() if var.get()
            ],
        }
