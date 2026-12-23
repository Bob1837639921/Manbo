"""Manbo Community for Windows."""
import sys
from pathlib import Path
from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QMessageBox

from manbo.capsule import Capsule
from manbo.hotkeys import Shortcuts
from manbo.settings import Preferences


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Manbo Community")
    if "--self-test" in sys.argv:
        from manbo.ocr import recognize
        icon = QIcon(str(Path(__file__).parent / "assets" / "icon.svg"))
        window = Capsule(icon)
        window.editor("Hello World")
        app.processEvents()
        text = recognize(window.grab().toImage())
        window.shutdown()
        return 0 if not icon.pixmap(26, 26).isNull() and "Hello" in text else 1
    folder = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "community.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None, "Manbo Community", "社区版已运行。请在系统托盘打开。")
        return 0
    icon = QIcon(str(Path(__file__).parent / "assets" / "icon.svg"))
    app.setWindowIcon(icon)
    panel = Capsule(icon)
    shortcuts = Shortcuts(panel, panel.capture, lambda text: panel.run("translate", text, near=True))
    tray = QSystemTrayIcon(icon, app)
    tray.setToolTip("Manbo Community")
    menu = QMenu()

    def preferences():
        Preferences(panel, shortcuts).exec()

    panel.preferences_requested.connect(preferences)
    menu.addAction("输入翻译", lambda: panel.editor())
    menu.addAction("截图提字", panel.capture)
    menu.addAction("设置", preferences)
    menu.addSeparator()
    menu.addAction("退出社区版", app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: panel.editor() if reason == QSystemTrayIcon.Trigger else None)
    tray.show()
    app.aboutToQuit.connect(shortcuts.stop)
    app.aboutToQuit.connect(panel.shutdown)
    panel.editor()
    if shortcuts.errors:
        QMessageBox.warning(panel, "部分快捷键不可用", "、".join(shortcuts.errors) +
                            " 注册失败。请退出其他占用快捷键的应用后重启，或使用托盘菜单。")
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
