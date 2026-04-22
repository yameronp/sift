"""
Sift — Scanning Engine
Core scanner that identifies temp files, old downloads, large files,
junk files, cache files, and supports whole-drive scanning.
"""

import os
import time
from datetime import datetime, timedelta
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import (
    TEMP_DIRECTORIES,
    DOWNLOADS_FOLDER,
    CACHE_DIRECTORIES,
    LARGE_FILE_THRESHOLD_MB,
    OLD_FILE_THRESHOLD_DAYS,
    SAFE_DIRECTORIES,
    SAFE_EXTENSIONS,
    SAFE_FILENAMES,
    SKIP_DIRECTORIES,
    JUNK_EXTENSIONS,
    CATEGORY_TEMP,
    CATEGORY_DOWNLOADS,
    CATEGORY_LARGE,
    CATEGORY_JUNK,
    CATEGORY_CACHE,
    CATEGORY_DUPLICATE,
    get_available_drives,
)
from utils import format_bytes, get_file_hash


class ScanResult:
    """Represents a single item found during a scan."""

    __slots__ = [
        "path", "name", "extension", "size", "size_formatted",
        "category", "last_modified", "safe_to_delete", "reason",
        "selected", "hash",
    ]

    def __init__(self, path: str, size: int, category: str, reason: str = "",
                 last_modified: datetime = None, safe_to_delete: bool = True,
                 file_hash: str = ""):
        self.path = path
        self.name = os.path.basename(path)
        self.extension = os.path.splitext(path)[1].lower()
        self.size = size
        self.size_formatted = format_bytes(size)
        self.category = category
        self.last_modified = last_modified or datetime.now()
        self.safe_to_delete = safe_to_delete
        self.reason = reason
        self.selected = False  # For UI checkbox state
        self.hash = file_hash

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "name": self.name,
            "extension": self.extension,
            "size": self.size,
            "size_formatted": self.size_formatted,
            "category": self.category,
            "last_modified": self.last_modified.strftime("%Y-%m-%d %H:%M"),
            "safe_to_delete": self.safe_to_delete,
            "reason": self.reason,
        }


class Scanner:
    """
    Core scanning engine for Sift.
    Supports targeted scans (temp, downloads, cache) and full drive scans.
    """

    def __init__(self):
        self.results: list[ScanResult] = []
        self.scan_errors: list[dict] = []
        self.is_scanning = False
        self.scan_cancelled = False
        self.files_scanned = 0
        self.dirs_scanned = 0
        self.total_junk_size = 0

        # Callbacks for UI updates
        self.on_progress = None       # (message: str, files_scanned: int)
        self.on_item_found = None     # (result: ScanResult)
        self.on_scan_complete = None  # (results: list[ScanResult])
        self.on_error = None          # (error: str)

    def cancel_scan(self):
        """Signal the scanner to stop."""
        self.scan_cancelled = True

    def _reset(self):
        """Reset scanner state for a new scan."""
        self.results = []
        self.scan_errors = []
        self.is_scanning = True
        self.scan_cancelled = False
        self.files_scanned = 0
        self.dirs_scanned = 0
        self.total_junk_size = 0

    def _is_safe_path(self, filepath: str) -> bool:
        """Check if a file path is on the safe-list (should NOT be deleted)."""
        filepath_lower = filepath.lower()
        filename = os.path.basename(filepath).lower()
        extension = os.path.splitext(filepath)[1].lower()

        # Check protected filenames
        if filename in SAFE_FILENAMES:
            return True

        # Check protected extensions
        if extension in SAFE_EXTENSIONS:
            return True

        # Check protected directories
        for safe_dir in SAFE_DIRECTORIES:
            try:
                safe_norm = os.path.normpath(safe_dir).lower()
                file_norm = os.path.normpath(filepath).lower()
                if file_norm.startswith(safe_norm):
                    return True
            except (ValueError, TypeError):
                continue

        return False

    def _should_skip_dir(self, dirname: str) -> bool:
        """Check if a directory should be skipped during drive scan."""
        return dirname in SKIP_DIRECTORIES or dirname.startswith("$")

    def _emit_progress(self, message: str):
        """Send a progress update to the UI."""
        if self.on_progress and not self.scan_cancelled:
            self.on_progress(message, self.files_scanned)

    def _add_result(self, result: ScanResult):
        """Add a scan result and notify UI."""
        self.results.append(result)
        self.total_junk_size += result.size
        if self.on_item_found:
            self.on_item_found(result)

    # ─── Scan: Temporary Files ──────────────────────────────────────────────────

    def scan_temp_files(self) -> list[ScanResult]:
        """Scan system and user temp directories."""
        results = []
        self._emit_progress("Scanning temporary files...")

        for temp_dir in TEMP_DIRECTORIES:
            if self.scan_cancelled:
                break
            if not os.path.exists(temp_dir):
                continue

            self._emit_progress(f"Scanning: {temp_dir}")

            try:
                for dirpath, dirnames, filenames in os.walk(temp_dir, topdown=True):
                    if self.scan_cancelled:
                        break

                    for filename in filenames:
                        if self.scan_cancelled:
                            break

                        filepath = os.path.join(dirpath, filename)
                        self.files_scanned += 1

                        if self._is_safe_path(filepath):
                            continue

                        try:
                            stat = os.stat(filepath)
                            result = ScanResult(
                                path=filepath,
                                size=stat.st_size,
                                category=CATEGORY_TEMP,
                                reason=f"Temporary file in {os.path.basename(temp_dir)}",
                                last_modified=datetime.fromtimestamp(stat.st_mtime),
                            )
                            results.append(result)
                            self._add_result(result)
                        except (PermissionError, OSError):
                            continue

            except (PermissionError, OSError) as e:
                self.scan_errors.append({"path": temp_dir, "error": str(e)})

        return results

    # ─── Scan: Old Downloads ────────────────────────────────────────────────────

    def scan_old_downloads(self, days: int = None) -> list[ScanResult]:
        """Scan Downloads folder for files older than N days."""
        days = days or OLD_FILE_THRESHOLD_DAYS
        results = []
        cutoff = datetime.now() - timedelta(days=days)

        self._emit_progress(f"Scanning Downloads (older than {days} days)...")

        if not os.path.exists(DOWNLOADS_FOLDER):
            return results

        try:
            for entry in os.scandir(DOWNLOADS_FOLDER):
                if self.scan_cancelled:
                    break

                self.files_scanned += 1

                if not entry.is_file():
                    continue
                if self._is_safe_path(entry.path):
                    continue

                try:
                    stat = entry.stat()
                    modified = datetime.fromtimestamp(stat.st_mtime)

                    if modified < cutoff:
                        result = ScanResult(
                            path=entry.path,
                            size=stat.st_size,
                            category=CATEGORY_DOWNLOADS,
                            reason=f"Not modified in {days}+ days (last: {modified.strftime('%Y-%m-%d')})",
                            last_modified=modified,
                        )
                        results.append(result)
                        self._add_result(result)
                except (PermissionError, OSError):
                    continue

        except (PermissionError, OSError) as e:
            self.scan_errors.append({"path": DOWNLOADS_FOLDER, "error": str(e)})

        return results

    # ─── Scan: Large Files ──────────────────────────────────────────────────────

    def scan_large_files(self, directories: list = None,
                         threshold_mb: int = None) -> list[ScanResult]:
        """Scan specified directories for files above the size threshold."""
        threshold_mb = threshold_mb or LARGE_FILE_THRESHOLD_MB
        threshold_bytes = threshold_mb * 1024 * 1024
        results = []

        if directories is None:
            directories = [os.path.expanduser("~")]

        self._emit_progress(f"Scanning for large files (>{threshold_mb} MB)...")

        for directory in directories:
            if self.scan_cancelled:
                break
            if not os.path.exists(directory):
                continue

            try:
                for dirpath, dirnames, filenames in os.walk(directory, topdown=True):
                    if self.scan_cancelled:
                        break

                    # Skip protected/system directories
                    dirnames[:] = [
                        d for d in dirnames
                        if not self._should_skip_dir(d)
                    ]

                    self.dirs_scanned += 1

                    for filename in filenames:
                        if self.scan_cancelled:
                            break

                        filepath = os.path.join(dirpath, filename)
                        self.files_scanned += 1

                        if self._is_safe_path(filepath):
                            continue

                        try:
                            size = os.path.getsize(filepath)
                            if size >= threshold_bytes:
                                stat = os.stat(filepath)
                                result = ScanResult(
                                    path=filepath,
                                    size=size,
                                    category=CATEGORY_LARGE,
                                    reason=f"Large file ({format_bytes(size)})",
                                    last_modified=datetime.fromtimestamp(stat.st_mtime),
                                )
                                results.append(result)
                                self._add_result(result)
                        except (PermissionError, OSError):
                            continue

            except (PermissionError, OSError) as e:
                self.scan_errors.append({"path": directory, "error": str(e)})

        return results

    # ─── Scan: Junk Files (by extension) ────────────────────────────────────────

    def scan_junk_files(self, directories: list = None) -> list[ScanResult]:
        """Scan for files with known junk extensions (.tmp, .log, .bak, etc.)."""
        results = []

        if directories is None:
            directories = [os.path.expanduser("~")]

        self._emit_progress("Scanning for junk files...")

        for directory in directories:
            if self.scan_cancelled:
                break
            if not os.path.exists(directory):
                continue

            try:
                for dirpath, dirnames, filenames in os.walk(directory, topdown=True):
                    if self.scan_cancelled:
                        break

                    dirnames[:] = [
                        d for d in dirnames
                        if not self._should_skip_dir(d)
                    ]

                    for filename in filenames:
                        if self.scan_cancelled:
                            break

                        ext = os.path.splitext(filename)[1].lower()
                        if ext not in JUNK_EXTENSIONS:
                            continue

                        filepath = os.path.join(dirpath, filename)
                        self.files_scanned += 1

                        if self._is_safe_path(filepath):
                            continue

                        try:
                            stat = os.stat(filepath)
                            result = ScanResult(
                                path=filepath,
                                size=stat.st_size,
                                category=CATEGORY_JUNK,
                                reason=f"Junk file type ({ext})",
                                last_modified=datetime.fromtimestamp(stat.st_mtime),
                            )
                            results.append(result)
                            self._add_result(result)
                        except (PermissionError, OSError):
                            continue

            except (PermissionError, OSError) as e:
                self.scan_errors.append({"path": directory, "error": str(e)})

        return results

    # ─── Scan: Cache Files ──────────────────────────────────────────────────────

    def scan_cache_files(self) -> list[ScanResult]:
        """Scan known application cache directories."""
        results = []
        self._emit_progress("Scanning application caches...")

        for cache_dir in CACHE_DIRECTORIES:
            if self.scan_cancelled:
                break
            if not os.path.exists(cache_dir):
                continue

            self._emit_progress(f"Scanning cache: {os.path.basename(cache_dir)}")

            try:
                for dirpath, dirnames, filenames in os.walk(cache_dir):
                    if self.scan_cancelled:
                        break

                    for filename in filenames:
                        if self.scan_cancelled:
                            break

                        filepath = os.path.join(dirpath, filename)
                        self.files_scanned += 1

                        if self._is_safe_path(filepath):
                            continue

                        try:
                            stat = os.stat(filepath)
                            result = ScanResult(
                                path=filepath,
                                size=stat.st_size,
                                category=CATEGORY_CACHE,
                                reason=f"App cache ({os.path.basename(cache_dir)})",
                                last_modified=datetime.fromtimestamp(stat.st_mtime),
                            )
                            results.append(result)
                            self._add_result(result)
                        except (PermissionError, OSError):
                            continue

            except (PermissionError, OSError) as e:
                self.scan_errors.append({"path": cache_dir, "error": str(e)})

        return results

    # ─── Scan: Whole Drive ──────────────────────────────────────────────────────

    def scan_drive(self, drive: str, threshold_mb: int = None,
                   include_junk: bool = True, include_large: bool = True) -> list[ScanResult]:
        """
        Full drive scan — walks the entire drive to find junk and large files.
        This is the 'whole drive' feature. It skips system/protected directories
        and respects the safe-list.
        """
        threshold_mb = threshold_mb or LARGE_FILE_THRESHOLD_MB
        threshold_bytes = threshold_mb * 1024 * 1024
        results = []

        self._emit_progress(f"Scanning drive {drive} ...")

        try:
            for dirpath, dirnames, filenames in os.walk(drive, topdown=True):
                if self.scan_cancelled:
                    break

                # Skip system & protected directories
                dirnames[:] = [
                    d for d in dirnames
                    if not self._should_skip_dir(d)
                    and not self._is_safe_path(os.path.join(dirpath, d))
                ]

                self.dirs_scanned += 1

                # Periodic progress update
                if self.dirs_scanned % 100 == 0:
                    self._emit_progress(
                        f"Drive {drive} — {self.dirs_scanned} dirs, "
                        f"{self.files_scanned} files scanned, "
                        f"{len(self.results)} items found"
                    )

                for filename in filenames:
                    if self.scan_cancelled:
                        break

                    filepath = os.path.join(dirpath, filename)
                    self.files_scanned += 1

                    if self._is_safe_path(filepath):
                        continue

                    ext = os.path.splitext(filename)[1].lower()

                    try:
                        stat = os.stat(filepath)
                        modified = datetime.fromtimestamp(stat.st_mtime)

                        # Check if it's a junk file
                        if include_junk and ext in JUNK_EXTENSIONS:
                            result = ScanResult(
                                path=filepath,
                                size=stat.st_size,
                                category=CATEGORY_JUNK,
                                reason=f"Junk file type ({ext})",
                                last_modified=modified,
                            )
                            results.append(result)
                            self._add_result(result)
                            continue

                        # Check if it's a large file
                        if include_large and stat.st_size >= threshold_bytes:
                            result = ScanResult(
                                path=filepath,
                                size=stat.st_size,
                                category=CATEGORY_LARGE,
                                reason=f"Large file ({format_bytes(stat.st_size)})",
                                last_modified=modified,
                            )
                            results.append(result)
                            self._add_result(result)

                    except (PermissionError, OSError):
                        continue

        except (PermissionError, OSError) as e:
            self.scan_errors.append({"path": drive, "error": str(e)})

        return results

    # ─── Full Scan (All Categories) ─────────────────────────────────────────────

    def full_scan(self, drives: list = None, large_file_threshold_mb: int = None,
                  old_file_days: int = None) -> list[ScanResult]:
        """
        Run a comprehensive scan across all categories.
        If drives are specified, performs whole-drive scans too.
        """
        self._reset()
        start_time = time.time()

        try:
            # 1. Temp files
            if not self.scan_cancelled:
                self.scan_temp_files()

            # 2. Old downloads
            if not self.scan_cancelled:
                self.scan_old_downloads(days=old_file_days)

            # 3. Cache files
            if not self.scan_cancelled:
                self.scan_cache_files()

            # 4. Drive-level scans (junk + large files)
            if not self.scan_cancelled and drives:
                for drive in drives:
                    if self.scan_cancelled:
                        break
                    self.scan_drive(
                        drive,
                        threshold_mb=large_file_threshold_mb,
                        include_junk=True,
                        include_large=True,
                    )
            else:
                # Default: scan user home for junk + large files
                if not self.scan_cancelled:
                    self.scan_junk_files()
                if not self.scan_cancelled:
                    self.scan_large_files(threshold_mb=large_file_threshold_mb)

        except Exception as e:
            if self.on_error:
                self.on_error(str(e))

        elapsed = time.time() - start_time
        self.is_scanning = False

        self._emit_progress(
            f"Scan complete — {len(self.results)} items found "
            f"({format_bytes(self.total_junk_size)}) in {elapsed:.1f}s"
        )

        if self.on_scan_complete:
            self.on_scan_complete(self.results)

        return self.results

    # ─── Quick Scan (Fast, targeted) ────────────────────────────────────────────

    def quick_scan(self) -> list[ScanResult]:
        """Fast scan — only temp files, old downloads, and caches."""
        self._reset()
        start_time = time.time()

        try:
            if not self.scan_cancelled:
                self.scan_temp_files()
            if not self.scan_cancelled:
                self.scan_old_downloads()
            if not self.scan_cancelled:
                self.scan_cache_files()
        except Exception as e:
            if self.on_error:
                self.on_error(str(e))

        elapsed = time.time() - start_time
        self.is_scanning = False

        self._emit_progress(
            f"Quick scan done — {len(self.results)} items "
            f"({format_bytes(self.total_junk_size)}) in {elapsed:.1f}s"
        )

        if self.on_scan_complete:
            self.on_scan_complete(self.results)

        return self.results

    # ─── Results Helpers ────────────────────────────────────────────────────────

    def get_results_by_category(self) -> dict:
        """Group results by category."""
        grouped = defaultdict(list)
        for r in self.results:
            grouped[r.category].append(r)
        return dict(grouped)

    def get_category_summary(self) -> list[dict]:
        """Get a summary of results per category."""
        grouped = self.get_results_by_category()
        summary = []
        for category, items in grouped.items():
            total_size = sum(r.size for r in items)
            summary.append({
                "category": category,
                "count": len(items),
                "total_size": total_size,
                "total_size_formatted": format_bytes(total_size),
            })
        summary.sort(key=lambda x: x["total_size"], reverse=True)
        return summary

    def get_selected_results(self) -> list[ScanResult]:
        """Return only results that are selected (checked by user)."""
        return [r for r in self.results if r.selected]

    def get_total_selected_size(self) -> int:
        """Total size of selected items."""
        return sum(r.size for r in self.results if r.selected)

    def select_all(self):
        """Select all results."""
        for r in self.results:
            if r.safe_to_delete:
                r.selected = True

    def deselect_all(self):
        """Deselect all results."""
        for r in self.results:
            r.selected = False

    def select_category(self, category: str):
        """Select all results in a category."""
        for r in self.results:
            if r.category == category and r.safe_to_delete:
                r.selected = True


# ─── Standalone Test ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Sift Scanner — Standalone Test")
    print("=" * 60)

    scanner = Scanner()

    # Progress callback
    def on_progress(msg, count):
        print(f"  [{count} files] {msg}")

    scanner.on_progress = on_progress

    # Run a quick scan (safe, fast)
    print("\nRunning quick scan...")
    results = scanner.quick_scan()

    # Print summary
    print(f"\n{'=' * 60}")
    print(f"  Total items found: {len(results)}")
    print(f"  Total size: {format_bytes(scanner.total_junk_size)}")
    print(f"  Errors: {len(scanner.scan_errors)}")
    print(f"{'=' * 60}")

    for cat in scanner.get_category_summary():
        print(f"  {cat['category']}: {cat['count']} items ({cat['total_size_formatted']})")

    # Show first 10 results
    print(f"\n  First 10 items:")
    for r in results[:10]:
        print(f"    [{r.category}] {r.name} - {r.size_formatted}")
