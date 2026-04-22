"""
Sift — Application Manager
Detects installed applications and provides uninstall triggers.
"""

import os
import subprocess
import winreg
from dataclasses import dataclass, field
from typing import Optional

from utils import format_bytes


@dataclass
class InstalledApp:
    """Represents an installed application."""
    name: str
    version: str = ""
    publisher: str = ""
    install_size: int = 0
    install_size_formatted: str = ""
    install_location: str = ""
    uninstall_string: str = ""
    quiet_uninstall_string: str = ""
    icon_path: str = ""
    install_date: str = ""
    is_system_component: bool = False
    selected: bool = False

    def __post_init__(self):
        if self.install_size and not self.install_size_formatted:
            self.install_size_formatted = format_bytes(self.install_size)


# ─── Registry Paths for Installed Apps ──────────────────────────────────────────
_UNINSTALL_KEYS = [
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
]

# Keywords that indicate system/framework components (usually not user-facing apps)
_SYSTEM_KEYWORDS = {
    "microsoft visual c++", "microsoft .net", ".net framework", ".net runtime",
    "windows sdk", "windows software development kit",
    "microsoft windows desktop runtime",
    "microsoft asp.net", "microsoft aspnetcore",
    "vs ", "visual studio ",  # VS redistributables
    "windows driver", "windows kit",
    "microsoft onedrive",  # Pre-installed, usually can't uninstall cleanly
    "microsoft update", "security update", "hotfix",
    "kb", "update for",
    "microsoft edge", "microsoft edge webview",
}


def _read_reg_value(key, name: str, default=""):
    """Safely read a registry value."""
    try:
        value, _ = winreg.QueryValueEx(key, name)
        return value if value else default
    except (FileNotFoundError, OSError):
        return default


def _is_system_component(name: str, publisher: str, system_component_flag: int) -> bool:
    """Determine if an app is a system component that should be hidden by default."""
    if system_component_flag == 1:
        return True

    name_lower = name.lower()
    for keyword in _SYSTEM_KEYWORDS:
        if keyword in name_lower:
            return True

    return False


def get_installed_apps(include_system: bool = False) -> list[InstalledApp]:
    """
    Retrieve all installed applications from the Windows registry.
    
    Args:
        include_system: If True, include system components (Visual C++, .NET, etc.)
    
    Returns:
        Sorted list of InstalledApp objects.
    """
    apps = []
    seen_names = set()

    for hive, key_path in _UNINSTALL_KEYS:
        try:
            with winreg.OpenKey(hive, key_path) as key:
                num_subkeys = winreg.QueryInfoKey(key)[0]

                for i in range(num_subkeys):
                    try:
                        subkey_name = winreg.EnumKey(key, i)

                        with winreg.OpenKey(key, subkey_name) as subkey:
                            name = _read_reg_value(subkey, "DisplayName")

                            # Skip entries without a display name
                            if not name or name.strip() == "":
                                continue

                            # Skip duplicates
                            if name in seen_names:
                                continue
                            seen_names.add(name)

                            # Read all app properties
                            version = _read_reg_value(subkey, "DisplayVersion")
                            publisher = _read_reg_value(subkey, "Publisher")
                            uninstall_string = _read_reg_value(subkey, "UninstallString")
                            quiet_uninstall = _read_reg_value(subkey, "QuietUninstallString")
                            install_location = _read_reg_value(subkey, "InstallLocation")
                            icon = _read_reg_value(subkey, "DisplayIcon")
                            install_date = _read_reg_value(subkey, "InstallDate")

                            # Parse install size (registry stores in KB)
                            try:
                                size_kb = int(_read_reg_value(subkey, "EstimatedSize", "0"))
                                install_size = size_kb * 1024  # Convert to bytes
                            except (ValueError, TypeError):
                                install_size = 0

                            # Check system component flag
                            try:
                                sys_component = int(
                                    _read_reg_value(subkey, "SystemComponent", "0")
                                )
                            except (ValueError, TypeError):
                                sys_component = 0

                            is_system = _is_system_component(name, publisher, sys_component)

                            # Skip system components unless requested
                            if is_system and not include_system:
                                continue

                            # Skip entries without an uninstall string
                            if not uninstall_string:
                                continue

                            # Parse icon path (remove icon index if present)
                            if icon and "," in icon:
                                icon = icon.split(",")[0].strip().strip('"')

                            app = InstalledApp(
                                name=name,
                                version=version,
                                publisher=publisher,
                                install_size=install_size,
                                install_location=install_location,
                                uninstall_string=uninstall_string,
                                quiet_uninstall_string=quiet_uninstall,
                                icon_path=icon,
                                install_date=install_date,
                                is_system_component=is_system,
                            )
                            apps.append(app)

                    except (OSError, WindowsError):
                        continue

        except (OSError, WindowsError):
            continue

    # Sort by name (case-insensitive)
    apps.sort(key=lambda a: a.name.lower())
    return apps


def uninstall_app(app: InstalledApp, quiet: bool = False) -> tuple:
    """
    Trigger the uninstall process for an application.
    
    Args:
        app: The InstalledApp to uninstall
        quiet: If True, attempt silent/quiet uninstall
    
    Returns:
        (success: bool, message: str)
    """
    uninstall_cmd = ""

    if quiet and app.quiet_uninstall_string:
        uninstall_cmd = app.quiet_uninstall_string
    elif app.uninstall_string:
        uninstall_cmd = app.uninstall_string
    else:
        return False, "No uninstall command available"

    try:
        # Handle MsiExec commands
        if "msiexec" in uninstall_cmd.lower():
            subprocess.Popen(uninstall_cmd, shell=True)
        else:
            # Handle quoted paths
            if uninstall_cmd.startswith('"'):
                parts = uninstall_cmd.split('"')
                exe = parts[1]
                args = '"'.join(parts[2:]).strip()
                subprocess.Popen(f'"{exe}" {args}', shell=True)
            else:
                subprocess.Popen(uninstall_cmd, shell=True)

        return True, f"Uninstall triggered for {app.name}"

    except FileNotFoundError:
        return False, f"Uninstaller not found: {uninstall_cmd}"
    except PermissionError:
        return False, "Permission denied — try running as Administrator"
    except Exception as e:
        return False, f"Error: {e}"


def get_apps_summary(apps: list[InstalledApp]) -> dict:
    """Get summary statistics about installed apps."""
    total_size = sum(a.install_size for a in apps)
    with_size = [a for a in apps if a.install_size > 0]
    largest = sorted(with_size, key=lambda a: a.install_size, reverse=True)[:10]

    return {
        "total_apps": len(apps),
        "total_size": total_size,
        "total_size_formatted": format_bytes(total_size),
        "apps_with_size": len(with_size),
        "top_10_largest": largest,
    }


def search_apps(apps: list[InstalledApp], query: str) -> list[InstalledApp]:
    """Filter apps by search query (matches name and publisher)."""
    query = query.lower().strip()
    if not query:
        return apps
    return [
        a for a in apps
        if query in a.name.lower() or query in a.publisher.lower()
    ]


def sort_apps(apps: list[InstalledApp], by: str = "name",
              reverse: bool = False) -> list[InstalledApp]:
    """Sort apps by a given field."""
    key_map = {
        "name": lambda a: a.name.lower(),
        "size": lambda a: a.install_size,
        "publisher": lambda a: a.publisher.lower(),
        "date": lambda a: a.install_date,
    }
    key_func = key_map.get(by, key_map["name"])
    return sorted(apps, key=key_func, reverse=reverse)


# ─── Standalone Test ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Sift App Manager - Standalone Test")
    print("=" * 60)

    print("\nLoading installed applications...")
    apps = get_installed_apps(include_system=False)

    summary = get_apps_summary(apps)
    print(f"\n  Total apps: {summary['total_apps']}")
    print(f"  Total size: {summary['total_size_formatted']}")
    print(f"  Apps with size info: {summary['apps_with_size']}")

    print(f"\n  Top 10 largest apps:")
    for app in summary["top_10_largest"]:
        print(f"    {app.name} - {app.install_size_formatted}")

    print(f"\n  All apps ({len(apps)}):")
    for app in apps[:20]:
        size = f" ({app.install_size_formatted})" if app.install_size else ""
        print(f"    {app.name} v{app.version}{size}")

    if len(apps) > 20:
        print(f"    ... and {len(apps) - 20} more")
