"""Build a standalone folder on Windows with PyInstaller."""
import os
from pathlib import Path
import subprocess
import sys

from PySide6.QtGui import QGuiApplication, QIcon

if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    app = QGuiApplication([])
    Path("build").mkdir(exist_ok=True)
    if not QIcon("assets/icon.svg").pixmap(256, 256).save("build/app.ico"):
        raise SystemExit("Failed to render the app icon")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--windowed", "--onedir",
        "--name", "ManboCommunity", "--icon", "build/app.ico",
        "--add-data", "assets/icon.svg:assets", "--collect-data", "rapidocr_onnxruntime",
        "--hidden-import", "PySide6.QtSvg", "main.py",
    ], check=True)
