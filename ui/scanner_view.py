"""
Sift — Scanner View
File list with checkboxes, category filters, and clean button.
"""

import customtkinter as ctk
import threading
from datetime import datetime

from ui.components import (
    Colors, Fonts, FileRow, StatCard, CategoryBadge,
    ScrollableCardFrame, SearchBar, ConfirmDialog,
)
from scanner import Scanner, ScanResult
from utils import format_bytes, safe_delete_batch
from config import get_available_drives, CATEGORY_TEMP, CATEGORY_DOWNLOADS, CATEGORY_LARGE, CATEGORY_JUNK, CATEGORY_CACHE


class ScannerView(ctk.CTkFrame):
    """Scanner tab — displays scan results and allows cleaning."""

    def __init__(self, master, app_controller=None, **kwargs):
        super().__init__(master, fg_color=Colors.BG_DARK, **kwargs)
        self.app_controller = app_controller
        self.scanner = Scanner()
        self.file_rows = []
        self.active_filter = "All"
        self.search_query = ""

        self._build_ui()

    def _build_ui(self):
        # ─── Header ────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(25, 5))

        title = ctk.CTkLabel(
            header, text="Scanner", font=Fonts.HEADING,
            text_color=Colors.TEXT_PRIMARY, anchor="w",
        )
        title.pack(side="left")

        # Clean button
        self.clean_btn = ctk.CTkButton(
            header, text="\U0001F9F9  Clean Selected", width=160, height=38,
            font=Fonts.BODY_BOLD,
            fg_color=Colors.ACCENT_RED,
            hover_color=Colors.ACCENT_RED_HOVER,
            corner_radius=10,
            command=self._clean_selected,
            state="disabled",
        )
        self.clean_btn.pack(side="right", padx=(8, 0))

        # Scan buttons
        scan_full_btn = ctk.CTkButton(
            header, text="\U0001F4BF  Full Scan", width=120, height=38,
            font=Fonts.SMALL_BOLD,
            fg_color=Colors.PRIMARY,
            hover_color=Colors.PRIMARY_HOVER,
            corner_radius=10,
            command=lambda: self.start_scan("full"),
        )
        scan_full_btn.pack(side="right", padx=4)

        scan_quick_btn = ctk.CTkButton(
            header, text="\u26A1  Quick Scan", width=120, height=38,
            font=Fonts.SMALL_BOLD,
            fg_color=Colors.BG_CARD,
            hover_color=Colors.BG_CARD_HOVER,
            border_width=1, border_color=Colors.BORDER,
            corner_radius=10,
            command=lambda: self.start_scan("quick"),
        )
        scan_quick_btn.pack(side="right", padx=4)

        # ─── Status / Progress Bar ────────────────────────────────
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent", height=50)
        self.status_frame.pack(fill="x", padx=30, pady=(5, 0))
        self.status_frame.pack_propagate(False)

        self.status_label = ctk.CTkLabel(
            self.status_frame, text="Run a scan to find reclaimable space",
            font=Fonts.SMALL, text_color=Colors.TEXT_SECONDARY, anchor="w",
        )
        self.status_label.pack(side="left", fill="x", expand=True)

        self.selected_label = ctk.CTkLabel(
            self.status_frame, text="",
            font=Fonts.SMALL_BOLD, text_color=Colors.PRIMARY, anchor="e",
        )
        self.selected_label.pack(side="right")

        self.progress = ctk.CTkProgressBar(
            self, height=3,
            fg_color=Colors.BG_CARD,
            progress_color=Colors.PRIMARY,
            corner_radius=2,
        )
        self.progress.pack(fill="x", padx=30, pady=(2, 8))
        self.progress.set(0)

        # ─── Filter / Search Row ──────────────────────────────────
        filter_frame = ctk.CTkFrame(self, fg_color="transparent")
        filter_frame.pack(fill="x", padx=30, pady=(0, 8))

        # Category filter buttons
        self.filter_buttons = {}
        categories = ["All", CATEGORY_TEMP, CATEGORY_DOWNLOADS, CATEGORY_LARGE, CATEGORY_JUNK, CATEGORY_CACHE]

        for cat in categories:
            short_name = cat.split()[0] if cat != "All" else "All"
            btn = ctk.CTkButton(
                filter_frame, text=short_name, width=75, height=30,
                font=Fonts.SMALL,
                fg_color=Colors.PRIMARY if cat == "All" else Colors.BG_CARD,
                hover_color=Colors.PRIMARY_HOVER,
                corner_radius=8,
                command=lambda c=cat: self._set_filter(c),
            )
            btn.pack(side="left", padx=(0, 4))
            self.filter_buttons[cat] = btn

        # Search bar
        self.search = SearchBar(
            filter_frame, placeholder="Search files...",
            on_search=self._on_search,
        )
        self.search.pack(side="right", fill="x", expand=True, padx=(12, 0))

        # ─── Select All / Deselect ────────────────────────────────
        select_frame = ctk.CTkFrame(self, fg_color="transparent")
        select_frame.pack(fill="x", padx=30, pady=(0, 4))

        self.select_all_btn = ctk.CTkButton(
            select_frame, text="Select All", width=85, height=28,
            font=Fonts.TINY,
            fg_color=Colors.BG_INPUT,
            hover_color=Colors.BG_CARD_HOVER,
            corner_radius=6,
            command=self._select_all,
        )
        self.select_all_btn.pack(side="left", padx=(0, 4))

        deselect_btn = ctk.CTkButton(
            select_frame, text="Deselect All", width=85, height=28,
            font=Fonts.TINY,
            fg_color=Colors.BG_INPUT,
            hover_color=Colors.BG_CARD_HOVER,
            corner_radius=6,
            command=self._deselect_all,
        )
        deselect_btn.pack(side="left")

        self.count_label = ctk.CTkLabel(
            select_frame, text="",
            font=Fonts.SMALL, text_color=Colors.TEXT_MUTED, anchor="e",
        )
        self.count_label.pack(side="right")

        # ─── Results List ─────────────────────────────────────────
        self.results_frame = ScrollableCardFrame(self)
        self.results_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # ─── Empty State ──────────────────────────────────────────
        self.empty_label = ctk.CTkLabel(
            self.results_frame,
            text="\U0001F50D\n\nNo scan results yet\nRun a Quick Scan or Full Scan to get started",
            font=Fonts.BODY, text_color=Colors.TEXT_MUTED,
            justify="center",
        )
        self.empty_label.pack(expand=True, pady=80)

    # ─── Scan Control ──────────────────────────────────────────────────────────

    def start_scan(self, scan_type: str = "quick"):
        """Start a scan in a background thread."""
        if self.scanner.is_scanning:
            self.scanner.cancel_scan()
            return

        # Reset UI
        self.file_rows.clear()
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        self.empty_label = None
        self.progress.set(0)
        self.status_label.configure(text="Starting scan...")
        self.clean_btn.configure(state="disabled")

        # Set up callbacks
        self.scanner.on_progress = self._on_progress
        self.scanner.on_scan_complete = self._on_scan_complete

        # Run in thread
        def run():
            if scan_type == "quick":
                self.scanner.quick_scan()
            elif scan_type == "full":
                drives = get_available_drives()
                self.scanner.full_scan(drives=drives)
            else:
                self.scanner.quick_scan()

        threading.Thread(target=run, daemon=True).start()

        # Animate progress bar
        self._animate_progress()

    def _animate_progress(self):
        """Indeterminate progress animation during scan."""
        if not self.scanner.is_scanning:
            self.progress.set(1.0)
            return

        current = self.progress.get()
        next_val = current + 0.005
        if next_val > 0.95:
            next_val = 0.1
        self.progress.set(next_val)
        self.after(50, self._animate_progress)

    def _on_progress(self, message: str, files_scanned: int):
        """Progress callback from scanner (called from background thread)."""
        self.after(0, lambda: self.status_label.configure(
            text=f"{message} ({files_scanned:,} files scanned)"
        ))

    def _on_scan_complete(self, results: list):
        """Scan complete callback (called from background thread)."""
        self.after(0, lambda: self._render_results(results))

    # ─── Render Results ────────────────────────────────────────────────────────

    def _render_results(self, results: list):
        """Render all scan results in the list."""
        self.progress.set(1.0)

        # Clear existing
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        self.file_rows.clear()

        if not results:
            self.status_label.configure(text="No items found - your system is clean!")
            self.empty_label = ctk.CTkLabel(
                self.results_frame,
                text="\u2728\n\nYour system looks clean!\nNo junk files were found.",
                font=Fonts.BODY, text_color=Colors.ACCENT_GREEN,
                justify="center",
            )
            self.empty_label.pack(expand=True, pady=80)
            return

        # Summary header
        summary = self.scanner.get_category_summary()
        total_size = format_bytes(self.scanner.total_junk_size)

        self.status_label.configure(
            text=f"Found {len(results):,} items ({total_size})"
        )

        # Category summary cards
        summary_frame = ctk.CTkFrame(self.results_frame, fg_color="transparent")
        summary_frame.pack(fill="x", padx=4, pady=(4, 8))

        for cat in summary:
            cat_card = ctk.CTkFrame(
                summary_frame, fg_color=Colors.BG_CARD,
                corner_radius=10, height=50,
            )
            cat_card.pack(side="left", fill="x", expand=True, padx=(0, 4))
            cat_card.pack_propagate(False)

            color = Colors.category_color(cat["category"])
            dot = ctk.CTkLabel(
                cat_card, text="\u25CF", font=("Segoe UI", 10),
                text_color=color, width=16,
            )
            dot.pack(side="left", padx=(10, 4))

            ctk.CTkLabel(
                cat_card, text=cat["category"].split()[0], font=Fonts.SMALL,
                text_color=Colors.TEXT_SECONDARY,
            ).pack(side="left")

            ctk.CTkLabel(
                cat_card, text=cat["total_size_formatted"], font=Fonts.SMALL_BOLD,
                text_color=Colors.TEXT_PRIMARY,
            ).pack(side="right", padx=10)

        # Apply current filter
        self._apply_filter()

    def _apply_filter(self):
        """Apply category filter and search to results."""
        # Clear existing rows
        for row in self.file_rows:
            row.destroy()
        self.file_rows.clear()

        results = self.scanner.results
        
        # Filter by category
        if self.active_filter != "All":
            results = [r for r in results if r.category == self.active_filter]

        # Filter by search
        if self.search_query:
            q = self.search_query.lower()
            results = [r for r in results if q in r.name.lower() or q in r.path.lower()]

        # Sort by size (largest first)
        results.sort(key=lambda r: r.size, reverse=True)

        self.count_label.configure(text=f"{len(results):,} items")

        # Render rows (limit to 500 for performance)
        display_results = results[:500]

        for result in display_results:
            row = FileRow(
                self.results_frame,
                scan_result=result,
                on_select=self._on_file_select,
            )
            row.pack(fill="x", padx=4, pady=2)
            self.file_rows.append(row)

        if len(results) > 500:
            more_label = ctk.CTkLabel(
                self.results_frame,
                text=f"... and {len(results) - 500:,} more items",
                font=Fonts.SMALL, text_color=Colors.TEXT_MUTED,
            )
            more_label.pack(pady=10)
            self.file_rows.append(more_label)

        self._update_selected_info()

    # ─── Filters ───────────────────────────────────────────────────────────────

    def _set_filter(self, category: str):
        """Set the active category filter."""
        self.active_filter = category

        for cat, btn in self.filter_buttons.items():
            if cat == category:
                btn.configure(fg_color=Colors.PRIMARY)
            else:
                btn.configure(fg_color=Colors.BG_CARD)

        if self.scanner.results:
            self._apply_filter()

    def _on_search(self, query: str):
        """Handle search input."""
        self.search_query = query
        if self.scanner.results:
            self._apply_filter()

    # ─── Selection ─────────────────────────────────────────────────────────────

    def _on_file_select(self, result):
        """Handle file selection toggle."""
        self._update_selected_info()

    def _update_selected_info(self):
        """Update the selected items info."""
        selected = self.scanner.get_selected_results()
        total = self.scanner.get_total_selected_size()

        if selected:
            self.selected_label.configure(
                text=f"{len(selected)} selected ({format_bytes(total)})"
            )
            self.clean_btn.configure(state="normal")
        else:
            self.selected_label.configure(text="")
            self.clean_btn.configure(state="disabled")

    def _select_all(self):
        """Select all visible items."""
        for row in self.file_rows:
            if isinstance(row, FileRow):
                row.set_selected(True)
        self._update_selected_info()

    def _deselect_all(self):
        """Deselect all items."""
        self.scanner.deselect_all()
        for row in self.file_rows:
            if isinstance(row, FileRow):
                row.set_selected(False)
        self._update_selected_info()

    # ─── Cleaning ──────────────────────────────────────────────────────────────

    def _clean_selected(self):
        """Delete selected files with confirmation."""
        selected = self.scanner.get_selected_results()
        total = format_bytes(self.scanner.get_total_selected_size())

        ConfirmDialog(
            self,
            title="Clean Files",
            message=f"You are about to permanently delete {len(selected)} files ({total}).\n\nThis action cannot be undone!",
            confirm_text=f"Delete {len(selected)} files",
            confirm_color=Colors.ACCENT_RED,
            on_confirm=self._do_clean,
        )

    def _do_clean(self):
        """Perform the actual deletion in a background thread."""
        selected = self.scanner.get_selected_results()
        paths = [r.path for r in selected]

        self.status_label.configure(text="Cleaning files...")
        self.clean_btn.configure(state="disabled")
        self.progress.set(0)

        def run():
            def on_progress(current, total, filepath):
                self.after(0, lambda c=current, t=total: (
                    self.progress.set(c / t),
                    self.status_label.configure(
                        text=f"Deleting {c}/{t}..."
                    ),
                ))

            results = safe_delete_batch(paths, progress_callback=on_progress)
            self.after(0, lambda: self._on_clean_complete(results))

        threading.Thread(target=run, daemon=True).start()

    def _on_clean_complete(self, results: dict):
        """Handle clean completion."""
        freed = format_bytes(results["space_freed"])
        self.status_label.configure(
            text=f"Done! Deleted {results['deleted']} files, freed {freed}. "
                 f"Failed: {results['failed']}, Skipped: {results['skipped']}"
        )
        self.progress.set(1.0)

        # Remove deleted items from scanner results
        deleted_paths = set()
        for r in self.scanner.results:
            if r.selected:
                deleted_paths.add(r.path)
        self.scanner.results = [r for r in self.scanner.results if r.path not in deleted_paths]

        # Re-render
        self._render_results(self.scanner.results)
