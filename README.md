<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows">
  <img src="https://img.shields.io/badge/UI-CustomTkinter-6C5CE7?style=for-the-badge" alt="CustomTkinter">
  <img src="https://img.shields.io/badge/license-MIT-green?style=for-the-badge" alt="MIT License">
</p>

<h1 align="center">🧹 Sift</h1>
<p align="center">
  <strong>A transparent, lightweight Windows utility for local storage optimization.</strong><br>
  Identify junk files, manage installed apps, and reclaim disk space — with full control over what gets deleted.
</p>

---

## ✨ Why Sift?

Most "PC cleaner" tools are black boxes — they scan your system and delete files without telling you what or why. **Sift is different.**

- **🔍 Transparent** — Every file flagged for removal is shown with its path, size, and reason
- **🛡️ Safe** — A strict whitelist protects system-critical files (`.sys`, `.dll`, `System32`, etc.)
- **⚡ Fast** — Uses `os.scandir` and `psutil` for high-performance scanning
- **🎯 Targeted** — Scan specific folders, or go full-drive for a deep clean
- **🎨 Modern UI** — Dark-themed dashboard built with CustomTkinter

---

## 🖥️ Screenshots

> *Coming soon — run the app to see it in action!*

---

## 🚀 Features

### 📊 Dashboard
- Real-time disk usage visualization with ring charts per drive
- Storage breakdown: total, used, free space with color-coded indicators
- Quick action buttons: Quick Scan, Full Drive Scan, Empty Recycle Bin

### 🔍 Smart Scanner (6 Scan Types)
| Scan Type | What It Finds |
|-----------|--------------|
| **Temp Files** | System & user temp directories (`%TEMP%`, `Prefetch`, `AppData\Local\Temp`) |
| **Old Downloads** | Files in Downloads older than 30 days (configurable) |
| **Large Files** | Files over 500MB across user directories (configurable) |
| **Junk Files** | `.tmp`, `.log`, `.bak`, `.dmp`, `.cache`, and more |
| **Cache Files** | Chrome, Edge, Firefox, pip, npm application caches |
| **Full Drive** | Walks entire drives to find all junk and oversized files |

- Category filtering and search
- Bulk select/deselect with "Select All"
- Confirmation dialog before any deletion

### 📦 Application Manager
- Lists all installed third-party apps from the Windows Registry
- Displays name, version, publisher, and estimated size
- Search, sort by name/size/publisher
- One-click uninstall trigger with confirmation
- Toggle to show/hide system components

### ⚙️ Settings
- Dark / Light mode toggle
- Configurable scan thresholds (file size, file age)
- Drive selection for full scans
- View default scan locations

---

## 🛡️ Safety Architecture

Sift implements a **multi-layer whitelist** to prevent accidental deletion of critical files:

```
Layer 1: Protected Directories
  → Windows, System32, SysWOW64, WinSxS, Recovery, Program Files\Windows Defender

Layer 2: Protected Extensions
  → .sys, .dll, .exe, .drv, .dat, .efi, .bin, .lnk

Layer 3: Protected Filenames
  → ntldr, bootmgr, pagefile.sys, NTUSER.DAT, desktop.ini

Layer 4: Skip Directories (Performance + Safety)
  → $Recycle.Bin, System Volume Information, node_modules, .git
```

Every file path is validated against **all 4 layers** before being flagged as deletable.

---

## 🏗️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.10+ |
| **UI Framework** | [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) |
| **Drive Discovery** | [psutil](https://github.com/giampaolo/psutil) |
| **App Registry** | Windows Registry (`winreg`) + [winapps](https://github.com/jleclanche/winapps) |
| **File Scanning** | `os.scandir` / `os.walk` with safe-list filtering |
| **Path Handling** | `pathlib` (no hardcoded drive letters) |
| **Threading** | Background threads for non-blocking UI |
| **Platform** | Windows 10/11 |

---

## 📁 Project Structure

```
sift/
├── main.py              # Entry point (admin check + launch)
├── config.py            # Safe-lists, scan targets, thresholds (pathlib-based)
├── scanner.py           # High-performance scanning engine (6 scan types)
├── app_manager.py       # Windows Registry app detection + uninstall
├── utils.py             # Helpers: safe_delete, format_bytes, disk_usage
├── requirements.txt     # Python dependencies
├── .gitignore           # Git ignore rules
├── LICENSE              # MIT License
└── ui/
    ├── __init__.py
    ├── app.py           # Main window + sidebar navigation
    ├── components.py    # Reusable widgets (stat cards, ring chart, dialogs)
    ├── dashboard.py     # Dashboard tab
    ├── scanner_view.py  # Scanner tab (file list + filters + clean)
    ├── apps_view.py     # Application management tab
    └── settings_view.py # Settings tab (theme, thresholds, drives)
```

---

## ⚡ Quick Start

### Prerequisites
- **Python 3.10+** installed on Windows
- **pip** package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/sift.git
cd sift

# Install dependencies
pip install -r requirements.txt

# Launch Sift
python main.py
```

### Run as Administrator (Optional)
For full access to system temp files and Windows Prefetch data:

```bash
# Right-click PowerShell → "Run as Administrator"
python main.py
```

> **Note:** Sift works without admin privileges, but some system directories won't be accessible.

---

## 🔧 Configuration

All scan thresholds are configurable in the Settings tab or directly in `config.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `LARGE_FILE_THRESHOLD_MB` | 500 | Files larger than this are flagged |
| `OLD_FILE_THRESHOLD_DAYS` | 30 | Downloads older than this are flagged |
| `DUPLICATE_MIN_SIZE_MB` | 1 | Minimum size for duplicate detection |

---

## 🗺️ Roadmap

- [ ] Duplicate file finder (hash-based detection)
- [ ] Storage treemap visualization
- [ ] Scan history & audit log
- [ ] Startup program manager
- [ ] PyInstaller packaging (standalone `.exe`)
- [ ] Scheduled scans

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Built with ❤️ for a cleaner Windows experience.
</p>
