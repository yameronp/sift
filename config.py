"""
Sift - Configuration & Constants

Defines safe-lists, scan paths, thresholds, and default settings.
All paths are resolved dynamically using environment variables and
pathlib to ensure portability across different Windows machines.
"""

import os
from pathlib import Path

import psutil

# ─── App Info ───────────────────────────────────────────────────────────────────
APP_NAME = "Sift"
APP_VERSION = "1.0.0"

# ─── Resolved System Paths (portable, no hardcoded drive letters) ───────────────
_HOME = Path.home()
_WINDIR = Path(os.environ.get("WINDIR", r"C:\Windows"))
_LOCALAPPDATA = Path(os.environ.get("LOCALAPPDATA", _HOME / "AppData" / "Local"))
_PROGRAMFILES = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
_PROGRAMDATA = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
_SYSTEM_DRIVE = Path(os.environ.get("SYSTEMDRIVE", "C:") + os.sep)

# ─── Scan Thresholds ───────────────────────────────────────────────────────────
LARGE_FILE_THRESHOLD_MB = 500          # Files above this size are flagged
OLD_FILE_THRESHOLD_DAYS = 30           # Downloads older than this are flagged
DUPLICATE_MIN_SIZE_MB = 1              # Only check duplicates above this size

# ─── Default Scan Targets ──────────────────────────────────────────────────────
# System & user temp directories
TEMP_DIRECTORIES = list({
    str(p) for p in [
        Path(os.environ.get("TEMP", "")),
        Path(os.environ.get("TMP", "")),
        _LOCALAPPDATA / "Temp",
        _WINDIR / "Temp",
        _WINDIR / "Prefetch",
    ]
    if str(p) and str(p) != "."
})

# User downloads folder
DOWNLOADS_FOLDER = str(_HOME / "Downloads")


# ─── Drive Detection (psutil) ──────────────────────────────────────────────────
def get_available_drives() -> list[str]:
    """
    Detect all fixed and removable drives using psutil.

    Returns a list of mount points (e.g., ['C:\\', 'D:\\']).
    Only includes drives with 'fixed' or 'removable' type.
    """
    drives = []
    try:
        for partition in psutil.disk_partitions(all=False):
            # Include fixed (local) and removable (USB) drives
            if "fixed" in partition.opts.lower() or "rw" in partition.opts.lower():
                drives.append(partition.mountpoint)
            elif partition.fstype and partition.fstype.lower() in (
                "ntfs", "fat32", "exfat", "refs",
            ):
                drives.append(partition.mountpoint)
    except Exception:
        # Fallback: at least include the system drive
        drives = [str(_SYSTEM_DRIVE)]
    return drives


# ─── Safe-List (NEVER delete these) ────────────────────────────────────────────
# Protected directories — scanning will skip these entirely.
# Built dynamically from environment variables for portability.
SAFE_DIRECTORIES = [
    str(_WINDIR),
    str(_WINDIR / "System32"),
    str(_WINDIR / "SysWOW64"),
    str(_WINDIR / "WinSxS"),
    str(_PROGRAMFILES / "Windows Defender"),
    str(_PROGRAMFILES / "Windows NT"),
    str(_PROGRAMDATA / "Microsoft"),
    str(_SYSTEM_DRIVE / "Recovery"),
    str(_SYSTEM_DRIVE / "$Recycle.Bin"),
    str(_SYSTEM_DRIVE / "System Volume Information"),
    str(_LOCALAPPDATA / "Microsoft"),
    str(_HOME / "NTUSER.DAT"),
]

# Protected file extensions — files with these extensions are NEVER flagged
SAFE_EXTENSIONS = frozenset({
    ".sys", ".dll", ".drv", ".ocx",       # System components
    ".exe", ".msi", ".msu",                # Executables & installers (in system dirs)
    ".inf", ".cat", ".mum",                # System manifests
    ".dat", ".hiv", ".evt", ".evtx",       # Registry & event logs
    ".efi", ".bin",                         # Boot files
    ".lnk",                                 # Shortcuts
})

# Protected filenames — these specific files are never touched
SAFE_FILENAMES = frozenset({
    "ntldr", "bootmgr", "boot.ini", "ntdetect.com",
    "pagefile.sys", "swapfile.sys", "hiberfil.sys",
    "desktop.ini", "thumbs.db",
    "ntuser.dat", "ntuser.ini",
    "usrclass.dat",
})

# Directories to skip during whole-drive scans (performance + safety)
SKIP_DIRECTORIES = frozenset({
    "$Recycle.Bin",
    "System Volume Information",
    "Recovery",
    "Windows",
    "ProgramData",
    "$WinREAgent",
    "$SysReset",
    "Config.Msi",
    ".git",
    "node_modules",
    "__pycache__",
    ".vs",
    ".idea",
    ".vscode",
})

# ─── Junk File Patterns ────────────────────────────────────────────────────────
# File extensions commonly considered junk / safe to remove
JUNK_EXTENSIONS = frozenset({
    # Temporary files
    ".tmp", ".temp", ".bak", ".old", ".orig",
    ".swp", ".swo",
    # Log files
    ".log", ".log1", ".log2",
    # Cache files
    ".cache",
    # Crash dumps
    ".dmp", ".mdmp",
    # Thumbnails & previews
    ".thumbdata", ".db",
    # Installer leftovers
    ".msp",
    # Browser cache types
    ".crdownload", ".partial",
    # Misc junk
    ".chk", ".gid", ".fts", ".ftg",
})

# ─── Scan Categories ───────────────────────────────────────────────────────────
CATEGORY_TEMP = "Temporary Files"
CATEGORY_DOWNLOADS = "Old Downloads"
CATEGORY_LARGE = "Large Files"
CATEGORY_JUNK = "Junk Files"
CATEGORY_DUPLICATE = "Duplicate Files"
CATEGORY_CACHE = "Cache Files"

# ─── Cache Directories (Common app caches) ─────────────────────────────────────
CACHE_DIRECTORIES = [
    str(p) for p in [
        _LOCALAPPDATA / "Google" / "Chrome" / "User Data" / "Default" / "Cache",
        _LOCALAPPDATA / "Google" / "Chrome" / "User Data" / "Default" / "Code Cache",
        _LOCALAPPDATA / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache",
        _LOCALAPPDATA / "Mozilla" / "Firefox" / "Profiles",
        _LOCALAPPDATA / "Temp",
        _LOCALAPPDATA / "CrashDumps",
        _LOCALAPPDATA / "pip" / "cache",
        _LOCALAPPDATA / "npm-cache",
    ]
    if p.exists()
]

# ─── Default Settings ──────────────────────────────────────────────────────────
DEFAULT_SETTINGS = {
    "theme": "dark",
    "large_file_threshold_mb": LARGE_FILE_THRESHOLD_MB,
    "old_file_threshold_days": OLD_FILE_THRESHOLD_DAYS,
    "scan_drives": [],           # Empty = user picks at scan time
    "custom_scan_dirs": [],      # Additional user-specified directories
    "show_hidden_files": False,
}
