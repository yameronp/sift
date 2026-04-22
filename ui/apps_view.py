"""
Sift — Apps View
Lists installed applications with search, sort, and uninstall.
"""

import customtkinter as ctk
import threading

from ui.components import (
    Colors, Fonts, AppRow, ScrollableCardFrame,
    SearchBar, ConfirmDialog, StatCard,
)
from app_manager import (
    get_installed_apps, uninstall_app, get_apps_summary,
    search_apps, sort_apps, InstalledApp,
)
from utils import format_bytes


class AppsView(ctk.CTkFrame):
    """Apps management tab — list installed apps with uninstall."""

    def __init__(self, master, app_controller=None, **kwargs):
        super().__init__(master, fg_color=Colors.BG_DARK, **kwargs)
        self.app_controller = app_controller
        self.all_apps = []
        self.app_rows = []
        self.current_sort = "name"
        self.sort_reverse = False
        self.show_system = False

        self._build_ui()
        self._load_apps()

    def _build_ui(self):
        # ─── Header ────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(25, 5))

        title = ctk.CTkLabel(
            header, text="Applications", font=Fonts.HEADING,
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
            command=self._load_apps,
        )
        refresh_btn.pack(side="right")

        self.subtitle = ctk.CTkLabel(
            self, text="Loading applications...",
            font=Fonts.SMALL, text_color=Colors.TEXT_SECONDARY, anchor="w",
        )
        self.subtitle.pack(fill="x", padx=30, pady=(0, 10))

        # ─── Stats Row ────────────────────────────────────────────
        self.stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_frame.pack(fill="x", padx=30, pady=(0, 10))

        # ─── Search & Sort Row ────────────────────────────────────
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=30, pady=(0, 8))

        self.search = SearchBar(
            controls, placeholder="Search apps...",
            on_search=self._on_search,
        )
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 8))

        # Sort dropdown
        sort_label = ctk.CTkLabel(
            controls, text="Sort:", font=Fonts.SMALL,
            text_color=Colors.TEXT_SECONDARY,
        )
        sort_label.pack(side="left", padx=(0, 4))

        self.sort_menu = ctk.CTkOptionMenu(
            controls,
            values=["Name", "Size (largest)", "Size (smallest)", "Publisher"],
            font=Fonts.SMALL,
            fg_color=Colors.BG_INPUT,
            button_color=Colors.BG_CARD_HOVER,
            button_hover_color=Colors.PRIMARY,
            dropdown_fg_color=Colors.BG_CARD,
            dropdown_hover_color=Colors.BG_CARD_HOVER,
            dropdown_text_color=Colors.TEXT_PRIMARY,
            corner_radius=8,
            width=150, height=32,
            command=self._on_sort_change,
        )
        self.sort_menu.pack(side="left", padx=(0, 8))

        # Show system components toggle
        self.system_var = ctk.BooleanVar(value=False)
        system_check = ctk.CTkCheckBox(
            controls, text="System", variable=self.system_var,
            font=Fonts.SMALL,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.PRIMARY_HOVER,
            border_color=Colors.BORDER,
            text_color=Colors.TEXT_SECONDARY,
            width=24, height=24,
            command=self._toggle_system,
        )
        system_check.pack(side="left")

        # ─── App List ────────────────────────────────────────────
        self.list_frame = ScrollableCardFrame(self)
        self.list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # Loading label
        self.loading_label = ctk.CTkLabel(
            self.list_frame,
            text="\U0001F4E6\n\nLoading installed applications...",
            font=Fonts.BODY, text_color=Colors.TEXT_MUTED,
            justify="center",
        )
        self.loading_label.pack(expand=True, pady=80)

    def _load_apps(self):
        """Load installed apps in background thread."""
        self.subtitle.configure(text="Loading applications...")
        threading.Thread(target=self._load_apps_thread, daemon=True).start()

    def _load_apps_thread(self):
        apps = get_installed_apps(include_system=True)
        self.after(0, lambda: self._render_apps(apps))

    def _render_apps(self, apps: list):
        """Render the app list."""
        self.all_apps = apps
        self._apply_filters()

        # Stats
        for w in self.stats_frame.winfo_children():
            w.destroy()

        user_apps = [a for a in apps if not a.is_system_component]
        system_apps = [a for a in apps if a.is_system_component]

        summary = get_apps_summary(user_apps)

        stats_data = [
            ("Total Apps", str(len(user_apps)), "\U0001F4E6", Colors.PRIMARY),
            ("Total Size", summary["total_size_formatted"], "\U0001F4BE", Colors.ACCENT_ORANGE),
            ("System Components", str(len(system_apps)), "\u2699\uFE0F", Colors.TEXT_MUTED),
        ]

        for i, (title, value, icon, color) in enumerate(stats_data):
            card = StatCard(
                self.stats_frame, title=title, value=value,
                icon=icon, accent_color=color,
            )
            card.pack(side="left", fill="x", expand=True, padx=(0 if i == 0 else 5, 5))

    def _apply_filters(self):
        """Apply search, sort, and system filter."""
        apps = self.all_apps

        # Filter system components
        if not self.show_system:
            apps = [a for a in apps if not a.is_system_component]

        # Search
        query = self.search.get() if hasattr(self, 'search') else ""
        if query:
            apps = search_apps(apps, query)

        # Sort
        sort_map = {
            "Name": ("name", False),
            "Size (largest)": ("size", True),
            "Size (smallest)": ("size", False),
            "Publisher": ("publisher", False),
        }
        sort_key, reverse = sort_map.get(
            self.sort_menu.get() if hasattr(self, 'sort_menu') else "Name",
            ("name", False)
        )
        apps = sort_apps(apps, by=sort_key, reverse=reverse)

        # Render
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        self.app_rows.clear()

        self.subtitle.configure(
            text=f"{len(apps)} applications installed"
        )

        if not apps:
            ctk.CTkLabel(
                self.list_frame,
                text="No applications found",
                font=Fonts.BODY, text_color=Colors.TEXT_MUTED,
            ).pack(pady=40)
            return

        for app in apps:
            row = AppRow(
                self.list_frame, app=app,
                on_uninstall=self._on_uninstall,
            )
            row.pack(fill="x", padx=4, pady=2)
            self.app_rows.append(row)

    def _on_search(self, query: str):
        self._apply_filters()

    def _on_sort_change(self, value: str):
        self._apply_filters()

    def _toggle_system(self):
        self.show_system = self.system_var.get()
        self._apply_filters()

    def _on_uninstall(self, app: InstalledApp):
        """Handle uninstall button click."""
        ConfirmDialog(
            self,
            title="Uninstall Application",
            message=f"Are you sure you want to uninstall '{app.name}'?\n\nThis will launch the application's uninstaller.",
            confirm_text="Uninstall",
            confirm_color=Colors.ACCENT_RED,
            on_confirm=lambda: self._do_uninstall(app),
        )

    def _do_uninstall(self, app: InstalledApp):
        """Trigger app uninstallation."""
        success, message = uninstall_app(app)
        if not success:
            # Show error
            ConfirmDialog(
                self,
                title="Uninstall Failed",
                message=f"Failed to uninstall '{app.name}':\n{message}",
                confirm_text="OK",
                confirm_color=Colors.PRIMARY,
                on_confirm=lambda: None,
            )
