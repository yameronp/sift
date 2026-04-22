"""
Sift — Main Application Window
CustomTkinter app with sidebar navigation and tab management.
"""

import customtkinter as ctk

from ui.components import Colors, Fonts
from ui.dashboard import DashboardView
from ui.scanner_view import ScannerView
from ui.apps_view import AppsView
from ui.settings_view import SettingsView


class SiftApp(ctk.CTk):
    """Main application window with sidebar navigation."""

    def __init__(self):
        super().__init__()

        # ─── Window Setup ─────────────────────────────────────────
        self.title("Sift")
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.configure(fg_color=Colors.BG_DARK)

        # Set dark mode
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # ─── Layout: Sidebar + Content ────────────────────────────
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content()

        # Default tab
        self._switch_tab("dashboard")

    def _build_sidebar(self):
        """Build the navigation sidebar."""
        self.sidebar = ctk.CTkFrame(
            self, fg_color=Colors.BG_SIDEBAR,
            width=220, corner_radius=0,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # ─── Logo / Brand ─────────────────────────────────────────
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(24, 8))

        # App icon
        icon_frame = ctk.CTkFrame(
            brand, fg_color=Colors.PRIMARY,
            width=40, height=40, corner_radius=12,
        )
        icon_frame.pack(side="left")
        icon_frame.pack_propagate(False)

        icon_text = ctk.CTkLabel(
            icon_frame, text="S", font=("Segoe UI", 20, "bold"),
            text_color="#FFFFFF",
        )
        icon_text.pack(expand=True)

        app_name = ctk.CTkLabel(
            brand, text="Sift", font=("Segoe UI", 22, "bold"),
            text_color=Colors.TEXT_PRIMARY,
        )
        app_name.pack(side="left", padx=(12, 0))

        version = ctk.CTkLabel(
            brand, text="v1.0", font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED,
        )
        version.pack(side="left", padx=(6, 0), pady=(6, 0))

        # Separator
        ctk.CTkFrame(
            self.sidebar, fg_color=Colors.BORDER, height=1,
        ).pack(fill="x", padx=16, pady=(12, 16))

        # ─── Navigation Buttons ──────────────────────────────────
        self.nav_buttons = {}
        nav_items = [
            ("dashboard", "\U0001F3E0", "Dashboard"),
            ("scanner", "\U0001F50D", "Scanner"),
            ("apps", "\U0001F4E6", "Applications"),
            ("settings", "\u2699\uFE0F", "Settings"),
        ]

        for key, icon, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}  {label}",
                font=Fonts.BODY,
                fg_color="transparent",
                hover_color=Colors.BG_CARD_HOVER,
                text_color=Colors.TEXT_SECONDARY,
                anchor="w",
                height=44,
                corner_radius=10,
                command=lambda k=key: self._switch_tab(k),
            )
            btn.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[key] = btn

        # ─── Bottom section ───────────────────────────────────────
        spacer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        # Storage indicator at bottom
        self.storage_frame = ctk.CTkFrame(
            self.sidebar, fg_color=Colors.BG_CARD,
            corner_radius=12, height=70,
        )
        self.storage_frame.pack(fill="x", padx=12, pady=(0, 16))
        self.storage_frame.pack_propagate(False)

        storage_inner = ctk.CTkFrame(self.storage_frame, fg_color="transparent")
        storage_inner.pack(fill="both", expand=True, padx=12, pady=10)

        ctk.CTkLabel(
            storage_inner, text="System Storage",
            font=Fonts.TINY, text_color=Colors.TEXT_MUTED, anchor="w",
        ).pack(fill="x")

        self.storage_bar = ctk.CTkProgressBar(
            storage_inner, height=6,
            fg_color=Colors.BG_INPUT,
            progress_color=Colors.PRIMARY,
            corner_radius=3,
        )
        self.storage_bar.pack(fill="x", pady=(6, 4))
        self.storage_bar.set(0.5)

        self.storage_label = ctk.CTkLabel(
            storage_inner, text="Loading...",
            font=Fonts.TINY, text_color=Colors.TEXT_SECONDARY, anchor="w",
        )
        self.storage_label.pack(fill="x")

        # Load storage info
        self._update_storage_indicator()

    def _build_content(self):
        """Build the main content area."""
        self.content = ctk.CTkFrame(
            self, fg_color=Colors.BG_DARK, corner_radius=0,
        )
        self.content.grid(row=0, column=1, sticky="nsew")

        # Create views (lazy loaded)
        self.views = {}
        self.current_view = None

    def _get_view(self, name: str):
        """Get or create a view by name."""
        if name not in self.views:
            if name == "dashboard":
                self.views[name] = DashboardView(self.content, app_controller=self)
            elif name == "scanner":
                self.views[name] = ScannerView(self.content, app_controller=self)
            elif name == "apps":
                self.views[name] = AppsView(self.content, app_controller=self)
            elif name == "settings":
                self.views[name] = SettingsView(self.content, app_controller=self)
        return self.views[name]

    def _switch_tab(self, tab_name: str):
        """Switch to a different tab."""
        # Hide current view
        if self.current_view:
            self.current_view.pack_forget()

        # Update nav button styles
        for key, btn in self.nav_buttons.items():
            if key == tab_name:
                btn.configure(
                    fg_color="#1E1A3A",  # Dark purple tint
                    text_color=Colors.PRIMARY,
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=Colors.TEXT_SECONDARY,
                )

        # Show new view
        view = self._get_view(tab_name)
        view.pack(fill="both", expand=True)
        self.current_view = view

    def _update_storage_indicator(self):
        """Update the storage indicator in the sidebar."""
        import threading
        from utils import get_disk_usage, format_bytes

        def update():
            usage = get_disk_usage()  # Defaults to system drive
            self.after(0, lambda: self._set_storage_info(usage))

        threading.Thread(target=update, daemon=True).start()

    def _set_storage_info(self, usage: dict):
        """Set storage info on the UI."""
        from utils import format_bytes

        pct = usage["percent_used"] / 100
        self.storage_bar.set(pct)

        if usage["percent_used"] > 90:
            self.storage_bar.configure(progress_color=Colors.ACCENT_RED)
        elif usage["percent_used"] > 70:
            self.storage_bar.configure(progress_color=Colors.ACCENT_ORANGE)
        else:
            self.storage_bar.configure(progress_color=Colors.PRIMARY)

        self.storage_label.configure(
            text=f"{format_bytes(usage['free'])} free of {format_bytes(usage['total'])}"
        )

    # ─── Public API (for child views) ──────────────────────────────────────────

    def switch_to_scanner(self, scan_type: str = "quick"):
        """Switch to scanner tab and start a scan."""
        self._switch_tab("scanner")
        scanner_view = self._get_view("scanner")
        scanner_view.start_scan(scan_type)
