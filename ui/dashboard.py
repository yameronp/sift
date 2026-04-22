"""
Sift — Dashboard View
Overview of disk usage, quick stats, and quick scan button.
"""

import customtkinter as ctk
import threading

from ui.components import (
    Colors, Fonts, StatCard, RingChart, ScrollableCardFrame, CategoryBadge,
)
from utils import format_bytes, get_disk_usage, get_all_drives_usage, get_recycle_bin_size
from config import get_available_drives


class DashboardView(ctk.CTkFrame):
    """Main dashboard tab showing disk overview and quick stats."""

    def __init__(self, master, app_controller=None, **kwargs):
        super().__init__(master, fg_color=Colors.BG_DARK, **kwargs)
        self.app_controller = app_controller

        self._build_ui()
        self._load_data()

    def _build_ui(self):
        # ─── Header ────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(25, 5))

        title = ctk.CTkLabel(
            header, text="Dashboard", font=Fonts.HEADING,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        title.pack(side="left")

        # Refresh button
        refresh_btn = ctk.CTkButton(
            header, text="\u21BB  Refresh", width=100, height=34,
            font=Fonts.SMALL_BOLD,
            fg_color=Colors.BG_CARD,
            hover_color=Colors.BG_CARD_HOVER,
            border_width=1, border_color=Colors.BORDER,
            corner_radius=10,
            command=self._load_data,
        )
        refresh_btn.pack(side="right")

        subtitle = ctk.CTkLabel(
            self, text="Your system storage at a glance",
            font=Fonts.SMALL, text_color=Colors.TEXT_SECONDARY, anchor="w",
        )
        subtitle.pack(fill="x", padx=30, pady=(0, 20))

        # ─── Scrollable Content ────────────────────────────────────
        self.content = ScrollableCardFrame(self)
        self.content.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # ─── Disk Overview Section ─────────────────────────────────
        self.disk_section = ctk.CTkFrame(self.content, fg_color="transparent")
        self.disk_section.pack(fill="x", padx=10, pady=(10, 10))

        # ─── Stats Cards Row ──────────────────────────────────────
        self.stats_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.stats_frame.pack(fill="x", padx=10, pady=(0, 10))

        # ─── Quick Actions ────────────────────────────────────────
        actions_frame = ctk.CTkFrame(
            self.content, fg_color=Colors.BG_CARD,
            corner_radius=16, border_width=1, border_color=Colors.BORDER,
        )
        actions_frame.pack(fill="x", padx=10, pady=(5, 10))

        actions_header = ctk.CTkLabel(
            actions_frame, text="Quick Actions", font=Fonts.SUBHEADING,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        actions_header.pack(fill="x", padx=20, pady=(18, 12))

        btn_row = ctk.CTkFrame(actions_frame, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 18))

        # Quick Scan button
        quick_scan_btn = ctk.CTkButton(
            btn_row, text="\U0001F50D  Quick Scan", height=44,
            font=Fonts.BODY_BOLD,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.PRIMARY_HOVER,
            corner_radius=12,
            command=self._quick_scan,
        )
        quick_scan_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        # Full Drive Scan button
        full_scan_btn = ctk.CTkButton(
            btn_row, text="\U0001F4BF  Full Drive Scan", height=44,
            font=Fonts.BODY_BOLD,
            fg_color=Colors.BG_INPUT,
            hover_color=Colors.BG_CARD_HOVER,
            border_width=1, border_color=Colors.PRIMARY,
            corner_radius=12,
            command=self._full_scan,
        )
        full_scan_btn.pack(side="left", fill="x", expand=True, padx=(6, 6))

        # Empty Recycle Bin button
        recycle_btn = ctk.CTkButton(
            btn_row, text="\U0001F5D1  Empty Recycle Bin", height=44,
            font=Fonts.BODY_BOLD,
            fg_color=Colors.BG_INPUT,
            hover_color=Colors.ACCENT_RED,
            border_width=1, border_color=Colors.ACCENT_RED,
            corner_radius=12,
            command=self._empty_recycle_bin,
        )
        recycle_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))

    def _load_data(self):
        """Load disk usage data in a background thread."""
        threading.Thread(target=self._load_data_thread, daemon=True).start()

    def _load_data_thread(self):
        drives = get_all_drives_usage()
        recycle_size = get_recycle_bin_size()
        self.after(0, lambda: self._render_data(drives, recycle_size))

    def _render_data(self, drives: list, recycle_size: int):
        """Render disk usage data on the UI."""
        # Clear existing content
        for widget in self.disk_section.winfo_children():
            widget.destroy()
        for widget in self.stats_frame.winfo_children():
            widget.destroy()

        # ─── Drive Cards with Ring Charts ──────────────────────────
        for i, drive in enumerate(drives):
            drive_card = ctk.CTkFrame(
                self.disk_section, fg_color=Colors.BG_CARD,
                corner_radius=16, border_width=1, border_color=Colors.BORDER,
            )
            drive_card.pack(fill="x", pady=(0, 10))

            inner = ctk.CTkFrame(drive_card, fg_color="transparent")
            inner.pack(fill="x", padx=20, pady=18)

            # Left: Ring chart
            chart = RingChart(inner, size=140, thickness=16, bg_color=Colors.BG_CARD)
            chart.pack(side="left", padx=(0, 20))

            used_pct = drive["percent_used"]
            free_pct = 100 - used_pct

            # Color gradient based on usage
            if used_pct > 90:
                used_color = Colors.ACCENT_RED
            elif used_pct > 70:
                used_color = Colors.ACCENT_ORANGE
            else:
                used_color = Colors.PRIMARY

            chart.set_data([
                {"value": used_pct, "color": used_color, "label": "Used"},
                {"value": free_pct, "color": Colors.BORDER, "label": "Free"},
            ])
            chart.set_center_text(f"{used_pct}%", "Used")

            # Right: Drive details
            details = ctk.CTkFrame(inner, fg_color="transparent")
            details.pack(side="left", fill="both", expand=True)

            drive_name = ctk.CTkLabel(
                details, text=f"Drive {drive['path']}", font=Fonts.SUBHEADING,
                text_color=Colors.TEXT_PRIMARY, anchor="w",
            )
            drive_name.pack(fill="x", pady=(0, 8))

            # Progress bar
            progress = ctk.CTkProgressBar(
                details, height=8,
                fg_color=Colors.BG_INPUT,
                progress_color=used_color,
                corner_radius=4,
            )
            progress.pack(fill="x", pady=(0, 10))
            progress.set(used_pct / 100)

            # Stats row
            stats_row = ctk.CTkFrame(details, fg_color="transparent")
            stats_row.pack(fill="x")

            for label, value, color in [
                ("Total", format_bytes(drive["total"]), Colors.TEXT_SECONDARY),
                ("Used", format_bytes(drive["used"]), used_color),
                ("Free", format_bytes(drive["free"]), Colors.ACCENT_GREEN),
            ]:
                stat = ctk.CTkFrame(stats_row, fg_color="transparent")
                stat.pack(side="left", fill="x", expand=True)

                ctk.CTkLabel(
                    stat, text=label, font=Fonts.TINY,
                    text_color=Colors.TEXT_MUTED, anchor="w",
                ).pack(fill="x")

                ctk.CTkLabel(
                    stat, text=value, font=Fonts.BODY_BOLD,
                    text_color=color, anchor="w",
                ).pack(fill="x")

        # ─── Summary Stats Cards ──────────────────────────────────
        total_free = sum(d["free"] for d in drives)
        total_used = sum(d["used"] for d in drives)
        total_total = sum(d["total"] for d in drives)

        cards_data = [
            ("Total Storage", format_bytes(total_total), "\U0001F4BE", Colors.PRIMARY),
            ("Used Space", format_bytes(total_used), "\U0001F4CA", Colors.ACCENT_ORANGE),
            ("Free Space", format_bytes(total_free), "\u2705", Colors.ACCENT_GREEN),
            ("Recycle Bin", format_bytes(recycle_size), "\U0001F5D1", Colors.ACCENT_RED),
        ]

        for i, (title, value, icon, color) in enumerate(cards_data):
            card = StatCard(
                self.stats_frame, title=title, value=value,
                icon=icon, accent_color=color,
            )
            card.pack(side="left", fill="x", expand=True, padx=(0 if i == 0 else 5, 5))

    def _quick_scan(self):
        if self.app_controller:
            self.app_controller.switch_to_scanner("quick")

    def _full_scan(self):
        if self.app_controller:
            self.app_controller.switch_to_scanner("full")

    def _empty_recycle_bin(self):
        if self.app_controller:
            from ui.components import ConfirmDialog
            ConfirmDialog(
                self,
                title="Empty Recycle Bin",
                message="Are you sure you want to permanently empty the Recycle Bin? This action cannot be undone.",
                confirm_text="Empty",
                confirm_color=Colors.ACCENT_RED,
                on_confirm=self._do_empty_recycle_bin,
            )

    def _do_empty_recycle_bin(self):
        from utils import empty_recycle_bin
        success, msg = empty_recycle_bin()
        self._load_data()
