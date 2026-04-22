"""
Sift — Utility Functions
Helpers for formatting, privilege management, and disk operations.
"""

import os
import sys
import ctypes
import shutil
import hashlib
from pathlib import Path
from datetime import datetime


def format_bytes(size_bytes: int) -> str:
    """Convert bytes to a human-readable string (e.g., '1.23 GB')."""
    if size_bytes < 0:
        return "0 B"
    
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    if unit_index == 0:
        return f"{int(size)} B"
    return f"{size:.2f} {units[unit_index]}"


def parse_bytes(size_str: str) -> int:
    """Parse a human-readable size string back to bytes (e.g., '1.5 GB' -> bytes)."""
    units = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
    size_str = size_str.strip().upper()
    
    for unit, multiplier in sorted(units.items(), key=lambda x: -len(x[0])):
        if size_str.endswith(unit):
            number = float(size_str[:-len(unit)].strip())
            return int(number * multiplier)
    
    return int(float(size_str))


def is_admin() -> bool:
    """Check if the current process has Administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def request_admin():
    """Re-launch the current script with elevated (admin) privileges."""
    if not is_admin():
        try:
            script = os.path.abspath(sys.argv[0])
            params = " ".join(sys.argv[1:])
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, f'"{script}" {params}', None, 1
            )
            sys.exit(0)
        except Exception as e:
            print(f"Failed to elevate privileges: {e}")
            sys.exit(1)


def get_disk_usage(path: str = None) -> dict:
    """
    Get disk usage statistics for a given path/drive.
    Returns dict with 'total', 'used', 'free' in bytes and 'percent_used'.
    If no path is provided, defaults to the system drive.
    """
    if path is None:
        path = os.environ.get("SYSTEMDRIVE", "C:") + os.sep
    try:
        total, used, free = shutil.disk_usage(path)
        percent_used = (used / total * 100) if total > 0 else 0
        return {
            "path": path,
            "total": total,
            "used": used,
            "free": free,
            "percent_used": round(percent_used, 1),
        }
    except Exception:
        return {
            "path": path,
            "total": 0,
            "used": 0,
            "free": 0,
            "percent_used": 0,
        }


def get_all_drives_usage() -> list:
    """Get disk usage for all available drives."""
    from config import get_available_drives
    
    results = []
    for drive in get_available_drives():
        usage = get_disk_usage(drive)
        if usage["total"] > 0:
            results.append(usage)
    return results


def get_file_hash(filepath: str, chunk_size: int = 8192) -> str:
    """Calculate MD5 hash of a file for duplicate detection."""
    hasher = hashlib.md5()
    try:
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return ""


def get_file_info(filepath: str) -> dict:
    """Get detailed info about a file."""
    try:
        stat = os.stat(filepath)
        return {
            "path": filepath,
            "name": os.path.basename(filepath),
            "extension": os.path.splitext(filepath)[1].lower(),
            "size": stat.st_size,
            "size_formatted": format_bytes(stat.st_size),
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "created": datetime.fromtimestamp(stat.st_ctime),
            "accessed": datetime.fromtimestamp(stat.st_atime),
        }
    except (PermissionError, OSError, FileNotFoundError):
        return None


def safe_delete(filepath: str) -> tuple:
    """
    Safely delete a file. Returns (success: bool, message: str).
    Checks against safe-list before deletion.
    """
    from config import SAFE_DIRECTORIES, SAFE_EXTENSIONS, SAFE_FILENAMES
    
    filepath = os.path.abspath(filepath)
    filename = os.path.basename(filepath).lower()
    extension = os.path.splitext(filepath)[1].lower()
    
    # Check safe-list: protected filename
    if filename in SAFE_FILENAMES:
        return False, f"Protected file: {filename}"
    
    # Check safe-list: protected extension
    if extension in SAFE_EXTENSIONS:
        return False, f"Protected extension: {extension}"
    
    # Check safe-list: protected directory
    for safe_dir in SAFE_DIRECTORIES:
        try:
            if os.path.commonpath([filepath, safe_dir]) == os.path.normpath(safe_dir):
                return False, f"Protected directory: {safe_dir}"
        except ValueError:
            # Different drives
            continue
    
    # Attempt deletion
    try:
        if os.path.isfile(filepath):
            os.remove(filepath)
            return True, "Deleted successfully"
        elif os.path.isdir(filepath):
            shutil.rmtree(filepath, ignore_errors=True)
            return True, "Directory removed"
        else:
            return False, "Path does not exist"
    except PermissionError:
        return False, "Permission denied"
    except OSError as e:
        return False, f"Error: {e}"


def safe_delete_batch(filepaths: list, progress_callback=None) -> dict:
    """
    Delete multiple files safely. Returns summary dict.
    progress_callback(current, total, filepath) is called for each file.
    """
    results = {
        "total": len(filepaths),
        "deleted": 0,
        "failed": 0,
        "skipped": 0,
        "space_freed": 0,
        "errors": [],
    }
    
    for i, filepath in enumerate(filepaths):
        if progress_callback:
            progress_callback(i + 1, len(filepaths), filepath)
        
        try:
            size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
        except OSError:
            size = 0
        
        success, message = safe_delete(filepath)
        
        if success:
            results["deleted"] += 1
            results["space_freed"] += size
        elif "Protected" in message:
            results["skipped"] += 1
        else:
            results["failed"] += 1
            results["errors"].append({"path": filepath, "error": message})
    
    return results


def get_recycle_bin_size() -> int:
    """Get the total size of the Recycle Bin (all drives)."""
    total_size = 0
    try:
        from config import get_available_drives
        for drive in get_available_drives():
            recycle_path = os.path.join(drive, "$Recycle.Bin")
            if os.path.exists(recycle_path):
                for dirpath, dirnames, filenames in os.walk(recycle_path):
                    for f in filenames:
                        try:
                            total_size += os.path.getsize(os.path.join(dirpath, f))
                        except (PermissionError, OSError):
                            continue
    except Exception:
        pass
    return total_size


def empty_recycle_bin() -> tuple:
    """Empty the Windows Recycle Bin. Returns (success, message)."""
    try:
        # SHEmptyRecycleBin flags: SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
        flags = 0x00000001 | 0x00000002 | 0x00000004
        result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
        if result == 0:
            return True, "Recycle Bin emptied"
        else:
            return False, f"Failed with code: {result}"
    except Exception as e:
        return False, f"Error: {e}"
