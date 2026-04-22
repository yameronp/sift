"""
Sift — Reusable UI Components
Custom widgets: stat cards, ring charts, confirmation dialogs, styled frames.
"""

import customtkinter as ctk
import math


# ─── Color Palette ──────────────────────────────────────────────────────────────
class Colors:
    """Curated color palette for Sift."""
    # Primary
    PRIMARY = "#6C5CE7"           # Purple
    PRIMARY_HOVER = "#5A4BD1"
    PRIMARY_LIGHT = "#A29BFE"

    # Accents
    ACCENT_GREEN = "#00D2A0"     # Success / free space
    ACCENT_RED = "#FF6B6B"       # Danger / delete
    ACCENT_RED_HOVER = "#EE5A5A"
    ACCENT_ORANGE = "#FDCB6E"    # Warning
    ACCENT_BLUE = "#74B9FF"      # Info
    ACCENT_CYAN = "#00CEC9"

    # Dark theme backgrounds
    BG_DARK = "#0F0F1A"
    BG_CARD = "#1A1A2E"
    BG_CARD_HOVER = "#222240"
    BG_SIDEBAR = "#12121F"
    BG_INPUT = "#252542"

    # Text
    TEXT_PRIMARY = "#EAEAFF"
    TEXT_SECONDARY = "#8888AA"
    TEXT_MUTED = "#555577"

    # Borders
    BORDER = "#2A2A45"
    BORDER_FOCUS = "#6C5CE7"

    # Category colors
    CAT_TEMP = "#FF6B6B"
    CAT_DOWNLOADS = "#FDCB6E"
    CAT_LARGE = "#74B9FF"
    CAT_JUNK = "#A29BFE"
    CAT_CACHE = "#00CEC9"
    CAT_DUPLICATE = "#FD79A8"

    @staticmethod
    def category_color(category: str) -> str:
        """Get color for a scan category."""
        return {
            "Temporary Files": Colors.CAT_TEMP,
            "Old Downloads": Colors.CAT_DOWNLOADS,
            "Large Files": Colors.CAT_LARGE,
            "Junk Files": Colors.CAT_JUNK,
            "Cache Files": Colors.CAT_CACHE,
            "Duplicate Files": Colors.CAT_DUPLICATE,
        }.get(category, Colors.TEXT_SECONDARY)


# ─── Fonts ──────────────────────────────────────────────────────────────────────
class Fonts:
    """Font definitions."""
    HEADING = ("Segoe UI", 22, "bold")
    SUBHEADING = ("Segoe UI", 16, "bold")
    BODY = ("Segoe UI", 13)
    BODY_BOLD = ("Segoe UI", 13, "bold")
    SMALL = ("Segoe UI", 11)
    SMALL_BOLD = ("Segoe UI", 11, "bold")
    TINY = ("Segoe UI", 9)
    MONO = ("Cascadia Code", 11)


# ─── Stat Card Widget ──────────────────────────────────────────────────────────

class StatCard(ctk.CTkFrame):
    """A styled card showing a label, value, and optional icon."""

    def __init__(self, master, title: str, value: str, icon: str = "",
                 accent_color: str = Colors.PRIMARY, **kwargs):
        super().__init__(
            master,
            fg_color=Colors.BG_CARD,
            corner_radius=16,
            border_width=1,
            border_color=Colors.BORDER,
            **kwargs,
        )

        self.configure(height=110)

        # Icon + Title row
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 4))

        if icon:
            icon_label = ctk.CTkLabel(
                header, text=icon, font=("Segoe UI", 20),
                text_color=accent_color,
            )
            icon_label.pack(side="left", padx=(0, 8))

        title_label = ctk.CTkLabel(
            header, text=title, font=Fonts.SMALL,
            text_color=Colors.TEXT_SECONDARY, anchor="w",
        )
        title_label.pack(side="left", fill="x", expand=True)

        # Value
        self.value_label = ctk.CTkLabel(
            self, text=value, font=Fonts.HEADING,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        self.value_label.pack(fill="x", padx=20, pady=(0, 18))

    def set_value(self, value: str):
        self.value_label.configure(text=value)


# ─── Ring Chart Widget ──────────────────────────────────────────────────────────

class RingChart(ctk.CTkCanvas):
    """A donut/ring chart for disk usage visualization."""

    def __init__(self, master, size: int = 200, thickness: int = 20,
                 bg_color: str = Colors.BG_CARD, **kwargs):
        super().__init__(
            master, width=size, height=size,
            bg=bg_color, highlightthickness=0, **kwargs,
        )
        self.size = size
        self.thickness = thickness
        self.bg_color = bg_color
        self.segments = []

    def set_data(self, segments: list):
        """
        Set chart data. Each segment: { 'value': float, 'color': str, 'label': str }
        Values should sum to the total (100% equivalent).
        """
        self.segments = segments
        self._draw()

    def _draw(self):
        self.delete("all")
        cx = self.size / 2
        cy = self.size / 2
        r_outer = (self.size - 10) / 2
        r_inner = r_outer - self.thickness

        total = sum(s["value"] for s in self.segments) or 1
        start_angle = 90  # Start from top

        for segment in self.segments:
            extent = (segment["value"] / total) * 360

            if extent < 0.5:
                start_angle -= extent
                continue

            # Draw outer arc
            self.create_arc(
                cx - r_outer, cy - r_outer,
                cx + r_outer, cy + r_outer,
                start=start_angle, extent=-extent,
                fill=segment["color"], outline=segment["color"],
                width=0, style="pieslice",
            )

            start_angle -= extent

        # Draw inner circle to create donut effect
        self.create_oval(
            cx - r_inner, cy - r_inner,
            cx + r_inner, cy + r_inner,
            fill=self.bg_color, outline=self.bg_color,
        )

    def set_center_text(self, text: str, subtext: str = ""):
        """Add center text to the ring chart."""
        cx = self.size / 2
        cy = self.size / 2

        if subtext:
            self.create_text(
                cx, cy - 10, text=text,
                font=("Segoe UI", 18, "bold"),
                fill=Colors.TEXT_PRIMARY,
            )
            self.create_text(
                cx, cy + 14, text=subtext,
                font=("Segoe UI", 10),
                fill=Colors.TEXT_SECONDARY,
            )
        else:
            self.create_text(
                cx, cy, text=text,
                font=("Segoe UI", 16, "bold"),
                fill=Colors.TEXT_PRIMARY,
            )


# ─── Category Badge ────────────────────────────────────────────────────────────

class CategoryBadge(ctk.CTkFrame):
    """A small colored badge for file categories."""

    def __init__(self, master, text: str, color: str = Colors.PRIMARY, **kwargs):
        super().__init__(
            master, fg_color=color, corner_radius=8,
            height=24, **kwargs,
        )
        self.pack_propagate(False)

        label = ctk.CTkLabel(
            self, text=text, font=Fonts.TINY,
            text_color="#FFFFFF",
        )
        label.pack(padx=8, pady=2)


# ─── File Row Widget ───────────────────────────────────────────────────────────

class FileRow(ctk.CTkFrame):
    """A single row in the scan results list with checkbox."""

    def __init__(self, master, scan_result, on_select=None, **kwargs):
        super().__init__(
            master, fg_color=Colors.BG_CARD,
            corner_radius=10, height=56, **kwargs,
        )
        self.pack_propagate(False)
        self.scan_result = scan_result
        self.on_select = on_select

        # Hover effect
        self.bind("<Enter>", lambda e: self.configure(fg_color=Colors.BG_CARD_HOVER))
        self.bind("<Leave>", lambda e: self.configure(fg_color=Colors.BG_CARD))

        # Checkbox
        self.check_var = ctk.BooleanVar(value=scan_result.selected)
        self.checkbox = ctk.CTkCheckBox(
            self, text="", variable=self.check_var,
            width=24, height=24,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.PRIMARY_HOVER,
            border_color=Colors.BORDER,
            command=self._on_toggle,
        )
        self.checkbox.pack(side="left", padx=(14, 10), pady=12)

        # File icon (by extension)
        icon = self._get_icon(scan_result.extension)
        icon_label = ctk.CTkLabel(
            self, text=icon, font=("Segoe UI", 18),
            text_color=Colors.category_color(scan_result.category),
            width=30,
        )
        icon_label.pack(side="left", padx=(0, 8))

        # File name and path
        name_frame = ctk.CTkFrame(self, fg_color="transparent")
        name_frame.pack(side="left", fill="both", expand=True, pady=8)

        name_label = ctk.CTkLabel(
            name_frame, text=scan_result.name, font=Fonts.BODY,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        name_label.pack(fill="x")

        path_text = scan_result.reason
        path_label = ctk.CTkLabel(
            name_frame, text=path_text, font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED, anchor="w",
        )
        path_label.pack(fill="x")

        # Size
        size_label = ctk.CTkLabel(
            self, text=scan_result.size_formatted, font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_SECONDARY, width=90,
        )
        size_label.pack(side="right", padx=(8, 14))

        # Category badge
        badge = CategoryBadge(
            self, text=scan_result.category,
            color=Colors.category_color(scan_result.category),
        )
        badge.pack(side="right", padx=4)

    def _on_toggle(self):
        self.scan_result.selected = self.check_var.get()
        if self.on_select:
            self.on_select(self.scan_result)

    def _get_icon(self, ext: str) -> str:
        icons = {
            ".tmp": "\U0001F4C4", ".temp": "\U0001F4C4", ".log": "\U0001F4DD",
            ".bak": "\U0001F504", ".cache": "\U0001F4BE", ".dmp": "\U0001F4A5",
            ".zip": "\U0001F4E6", ".rar": "\U0001F4E6", ".7z": "\U0001F4E6",
            ".exe": "\u2699\uFE0F", ".msi": "\u2699\uFE0F",
            ".mp4": "\U0001F3AC", ".avi": "\U0001F3AC", ".mkv": "\U0001F3AC",
            ".mp3": "\U0001F3B5", ".wav": "\U0001F3B5", ".flac": "\U0001F3B5",
            ".jpg": "\U0001F5BC\uFE0F", ".png": "\U0001F5BC\uFE0F", ".gif": "\U0001F5BC\uFE0F",
            ".pdf": "\U0001F4D5", ".doc": "\U0001F4D5", ".docx": "\U0001F4D5",
        }
        return icons.get(ext, "\U0001F4C4")

    def set_selected(self, selected: bool):
        self.check_var.set(selected)
        self.scan_result.selected = selected


# ─── App Row Widget ────────────────────────────────────────────────────────────

class AppRow(ctk.CTkFrame):
    """A single row in the installed apps list."""

    def __init__(self, master, app, on_uninstall=None, **kwargs):
        super().__init__(
            master, fg_color=Colors.BG_CARD,
            corner_radius=10, height=64, **kwargs,
        )
        self.pack_propagate(False)
        self.app = app
        self.on_uninstall = on_uninstall

        # Hover effect
        self.bind("<Enter>", lambda e: self.configure(fg_color=Colors.BG_CARD_HOVER))
        self.bind("<Leave>", lambda e: self.configure(fg_color=Colors.BG_CARD))

        # App icon placeholder
        icon_label = ctk.CTkLabel(
            self, text="\U0001F4E6", font=("Segoe UI", 22),
            text_color=Colors.PRIMARY_LIGHT, width=40,
        )
        icon_label.pack(side="left", padx=(14, 10))

        # App name and details
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, pady=8)

        name_label = ctk.CTkLabel(
            info_frame, text=app.name, font=Fonts.BODY_BOLD,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        name_label.pack(fill="x")

        details = []
        if app.version:
            details.append(f"v{app.version}")
        if app.publisher:
            details.append(app.publisher)
        detail_text = " | ".join(details) if details else "Unknown"

        detail_label = ctk.CTkLabel(
            info_frame, text=detail_text, font=Fonts.TINY,
            text_color=Colors.TEXT_MUTED, anchor="w",
        )
        detail_label.pack(fill="x")

        # Size
        if app.install_size > 0:
            size_label = ctk.CTkLabel(
                self, text=app.install_size_formatted, font=Fonts.BODY_BOLD,
                text_color=Colors.TEXT_SECONDARY, width=90,
            )
            size_label.pack(side="right", padx=(4, 8))

        # Uninstall button
        uninstall_btn = ctk.CTkButton(
            self, text="Uninstall", width=90, height=32,
            font=Fonts.SMALL_BOLD,
            fg_color=Colors.ACCENT_RED,
            hover_color=Colors.ACCENT_RED_HOVER,
            corner_radius=8,
            command=self._on_uninstall,
        )
        uninstall_btn.pack(side="right", padx=8)

    def _on_uninstall(self):
        if self.on_uninstall:
            self.on_uninstall(self.app)


# ─── Confirmation Dialog ───────────────────────────────────────────────────────

class ConfirmDialog(ctk.CTkToplevel):
    """A styled confirmation dialog."""

    def __init__(self, master, title: str = "Confirm",
                 message: str = "Are you sure?",
                 confirm_text: str = "Confirm",
                 cancel_text: str = "Cancel",
                 confirm_color: str = Colors.ACCENT_RED,
                 on_confirm=None, on_cancel=None, **kwargs):
        super().__init__(master, **kwargs)

        self.title(title)
        self.geometry("420x220")
        self.resizable(False, False)
        self.configure(fg_color=Colors.BG_DARK)
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel

        # Center on parent
        self.transient(master)
        self.grab_set()

        # Icon
        icon_label = ctk.CTkLabel(
            self, text="\u26A0\uFE0F", font=("Segoe UI", 36),
        )
        icon_label.pack(pady=(24, 8))

        # Message
        msg_label = ctk.CTkLabel(
            self, text=message, font=Fonts.BODY,
            text_color=Colors.TEXT_PRIMARY,
            wraplength=360,
        )
        msg_label.pack(padx=24, pady=(0, 20))

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=(0, 20))

        cancel_btn = ctk.CTkButton(
            btn_frame, text=cancel_text, width=120, height=38,
            font=Fonts.BODY_BOLD,
            fg_color=Colors.BG_CARD,
            hover_color=Colors.BG_CARD_HOVER,
            border_width=1, border_color=Colors.BORDER,
            corner_radius=10,
            command=self._cancel,
        )
        cancel_btn.pack(side="left", expand=True, padx=(0, 8))

        confirm_btn = ctk.CTkButton(
            btn_frame, text=confirm_text, width=120, height=38,
            font=Fonts.BODY_BOLD,
            fg_color=confirm_color,
            hover_color=confirm_color,
            corner_radius=10,
            command=self._confirm,
        )
        confirm_btn.pack(side="right", expand=True, padx=(8, 0))

    def _confirm(self):
        if self.on_confirm:
            self.on_confirm()
        self.destroy()

    def _cancel(self):
        if self.on_cancel:
            self.on_cancel()
        self.destroy()


# ─── Scrollable Card Frame ─────────────────────────────────────────────────────

class ScrollableCardFrame(ctk.CTkScrollableFrame):
    """A scrollable frame with card styling."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=Colors.BG_DARK,
            scrollbar_button_color=Colors.BORDER,
            scrollbar_button_hover_color=Colors.PRIMARY,
            **kwargs,
        )


# ─── Search Bar ────────────────────────────────────────────────────────────────

class SearchBar(ctk.CTkFrame):
    """A styled search input."""

    def __init__(self, master, placeholder: str = "Search...",
                 on_search=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_search = on_search

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            font=Fonts.BODY,
            fg_color=Colors.BG_INPUT,
            border_color=Colors.BORDER,
            text_color=Colors.TEXT_PRIMARY,
            placeholder_text_color=Colors.TEXT_MUTED,
            corner_radius=10,
            height=38,
        )
        self.entry.pack(fill="x", padx=0)
        self.entry.bind("<KeyRelease>", self._on_key)

    def _on_key(self, event):
        if self.on_search:
            self.on_search(self.entry.get())

    def get(self) -> str:
        return self.entry.get()

    def clear(self):
        self.entry.delete(0, "end")
