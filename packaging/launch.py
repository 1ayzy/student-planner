"""Portable desktop bundle entry point."""
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
packages = root.parent / "packages"
sys.path[:0] = [str(root), str(packages)]
qt = packages / "PyQt6" / "Qt6"
os.environ["QT_PLUGIN_PATH"] = str(qt / "plugins")
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(qt / "plugins" / "platforms")
os.environ["QT_API"] = "pyqt6"
if sys.platform == "win32":
    qt_dlls = os.add_dll_directory(str(qt / "bin"))

try:
    from main import main
    sys.exit(main())
except Exception:
    if sys.platform == "win32":
        import ctypes
        import traceback
        ctypes.windll.user32.MessageBoxW(None, traceback.format_exc(), "Student Planner", 16)
    raise
