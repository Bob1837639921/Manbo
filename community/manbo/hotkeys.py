"""Windows notifications. Never intercept or synthesize a copy keystroke."""
import ctypes
from ctypes.wintypes import HWND, MSG, DWORD
import os
import time

from PySide6.QtCore import QAbstractNativeEventFilter, QTimer
from PySide6.QtWidgets import QApplication

from .settings import valid_shortcut


class DoubleCopy:
    def __init__(self):
        self.previous = None

    def match(self, pid, sequence, text, now):
        previous = self.previous
        self.previous = None
        if not text or not pid:
            return False
        if previous:
            owner, serial, content, stamp = previous
            if owner == pid and serial != sequence and text == content and 0 < now - stamp <= .65:
                return True
        self.previous = (pid, sequence, text, now)
        return False


class Shortcuts(QAbstractNativeEventFilter):
    def __init__(self, window, capture, selected):
        super().__init__()
        self.user = u = ctypes.windll.user32
        u.GetClipboardOwner.restype = u.GetForegroundWindow.restype = HWND
        u.GetClipboardSequenceNumber.restype = DWORD
        self.hwnd = HWND(int(window.winId()))
        self.actions = {}
        self.errors = []
        self.settings = window.settings
        self.callbacks = (window.editor, capture)
        self.keys = tuple(self.settings.value(key, default) for key, default in
                          (("show", "Alt+Q"), ("capture", "Alt+X")))
        self.enabled = self.settings.value("selection", True, type=bool)
        window.snip.setToolTip(self.keys[1])
        self.errors = self.register(self.keys)
        self.selected = selected
        self.pair = DoubleCopy()
        self.expire = QTimer(window, singleShot=True, interval=660)
        self.expire.timeout.connect(self.clear)
        self.listening = bool(u.AddClipboardFormatListener(self.hwnd))
        if not self.listening:
            self.errors.append("双复制")
        QApplication.instance().installNativeEventFilter(self)

    def register(self, keys):
        failed = []
        for index, chord in enumerate(keys, start=1):
            if not valid_shortcut(chord):
                failed.append(chord)
                continue
            *mods, key = chord.split("+")
            flags = 0x4000 | sum({"Ctrl": 2, "Alt": 1, "Shift": 4}[mod] for mod in mods)
            vk = ord(key) if len(key) == 1 else 111 + int(key[1:])
            if self.user.RegisterHotKey(self.hwnd, index, flags, vk):
                self.actions[index] = self.callbacks[index - 1]
            else:
                failed.append(chord)
        return failed

    def unregister(self):
        for code in self.actions:
            self.user.UnregisterHotKey(self.hwnd, code)
        self.actions.clear()

    def configure(self, keys, enabled):
        if keys[0] == keys[1]:
            return "两个快捷键不能相同。"
        if keys != self.keys:
            self.unregister()
            failed = self.register(keys)
            if failed:
                self.unregister()
                self.register(self.keys)
                return "快捷键已占用或无效，请重新录制：" + "、".join(failed)
        self.keys, self.enabled = keys, enabled
        self.clear()
        for name, value in zip(("show", "capture", "selection"), (*keys, enabled)):
            self.settings.setValue(name, value)
        return ""

    def clear(self):
        self.pair.previous = None

    def pid(self, hwnd):
        process = DWORD()
        self.user.GetWindowThreadProcessId(HWND(hwnd), ctypes.byref(process))
        return process.value

    def copied(self):
        u = self.user
        sequence = u.GetClipboardSequenceNumber()
        owner = self.pid(u.GetClipboardOwner())
        if (not owner or owner == os.getpid() or owner != self.pid(u.GetForegroundWindow())
                or not u.GetAsyncKeyState(0x11) & 0x8000):
            self.clear()
            return
        stamp = time.monotonic()

        def read():
            if not self.enabled or sequence != u.GetClipboardSequenceNumber() or owner != self.pid(u.GetForegroundWindow()):
                return
            text = QApplication.clipboard().text().strip()
            if sequence != u.GetClipboardSequenceNumber():
                return
            if self.pair.match(owner, sequence, text, stamp):
                self.selected(text)
            self.expire.start()
        QTimer.singleShot(25, read)

    def nativeEventFilter(self, kind, message):
        if bytes(kind) == b"windows_generic_MSG":
            msg = MSG.from_address(int(message))
            if msg.hWnd == self.hwnd.value and not QApplication.activeModalWidget():
                if msg.message == 0x0312 and msg.wParam in self.actions:
                    QTimer.singleShot(0, self.actions[msg.wParam])
                elif msg.message == 0x031D and self.enabled:
                    self.copied()
        return False, 0

    def stop(self):
        QApplication.instance().removeNativeEventFilter(self)
        self.unregister()
        if self.listening:
            self.user.RemoveClipboardFormatListener(self.hwnd)
