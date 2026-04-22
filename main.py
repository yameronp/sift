"""
Sift — Local Storage Optimization Tool
Main entry point. Checks for admin privileges and launches the UI.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import is_admin, request_admin


def main():
    # Check admin privileges (optional — scans work without admin,
    # but some system temp files won't be accessible)
    if not is_admin():
        print("[Sift] Running without admin privileges.")
        print("       Some system temp files may not be accessible.")
        print("       Run as Administrator for full access.\n")

    # Launch the app
    from ui.app import SiftApp
    app = SiftApp()
    app.mainloop()


if __name__ == "__main__":
    main()
