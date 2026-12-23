import os
import tempfile
import unittest
from threading import Event
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QIcon
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from manbo.capsule import Capsule
from manbo.hotkeys import DoubleCopy, Shortcuts
from manbo.layout import restore_layout
from manbo.settings import Preferences, valid_shortcut
from manbo.translate import chunks, translate


class CommunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)

    def setUp(self):
        self.store = QSettings(self.temp.name + "/prefs.ini", QSettings.IniFormat)
        self.store.clear()
        with patch("manbo.capsule.QSettings", return_value=self.store):
            self.panel = Capsule(QIcon())
        self.addCleanup(self.panel.shutdown)
        self.addCleanup(self.panel.close)

    def test_pair(self):
        pair = DoubleCopy()
        self.assertFalse(pair.match(20, 1, "cat", 2))
        self.assertFalse(pair.match(20, 1, "cat", 2.1))
        self.assertFalse(pair.match(30, 2, "cat", 2.2))
        self.assertFalse(pair.match(30, 3, "dog", 2.3))
        self.assertFalse(pair.match(30, 4, "dog", 3.3))
        self.assertTrue(pair.match(30, 5, "dog", 3.5))
        self.assertIsNone(pair.previous)

    @patch("manbo.translate.requests.get")
    def test_translation(self, get):
        get.return_value.json.return_value = [[["你好"], ["世界"]]]
        self.assertEqual(translate("Hello", "zh-CN"), "你好世界")
        self.assertEqual(get.call_args.kwargs["params"]["tl"], "zh-CN")
        self.assertEqual(translate("Hello", "fr", lambda: True), "")
        self.assertEqual(get.call_count, 1)
        sample = "How are you? 你好！\n" * 200
        self.assertEqual("".join(chunks(sample)), sample)
        self.assertLessEqual(max(map(len, chunks(sample))), 900)

    def test_offline_ocr_layout(self):
        self.assertEqual(restore_layout([([(35, 0), (55, 15)], "world"),
                                         ([(0, 0), (30, 15)], "Hello")]), "Hello world")

    def test_close_ignores_delayed_response(self):
        self.panel.editor("before")
        self.panel.token = Event()
        token = self.panel.token
        self.panel.hide()
        self.panel.finish(token, "translate", "late", "")
        self.assertFalse(self.panel.isVisible())
        self.assertNotEqual(self.panel.text.toPlainText(), "late")

    def test_source_resets_and_settings_cancel(self):
        p = self.panel
        p.source = "Test"
        p.display("result", "测试")
        small = p.height()
        p.reveal()
        QTest.qWait(250)
        self.assertGreater(p.height(), small)
        p.display("result", "下一条")
        self.assertTrue(p.original.isHidden())
        keys = Mock(keys=("Alt+Q", "Alt+X"), enabled=True)
        dialog = Preferences(p, keys)
        dialog.double.setChecked(False)
        dialog.reject()
        keys.configure.assert_not_called()
        self.assertFalse(self.store.contains("selection"))
        self.assertEqual(dialog.language.text(), p.language.text())

    def test_compact_loader_expands_without_reflow(self):
        p = self.panel
        p.editor("Good morning")
        p.display("busy")
        self.assertEqual((p.width(), p.height()), (116, 58))
        self.assertTrue(p.card.isHidden())
        self.assertTrue(p.tick.isActive())
        p.display("result", "早上好")
        p.expand.setCurrentTime(120)
        self.assertTrue(116 < p.width() < 464)
        self.assertEqual(p.card.width(), 464)
        p.expand.setCurrentTime(270)
        self.assertTrue(p.card.isVisible())
        self.assertEqual(p.width(), 464)
        self.assertFalse(p.tick.isActive())
        p.display("busy")
        p.display("result", "下一条")
        p.hide()
        QTest.qWait(300)
        self.assertFalse(p.isVisible())
        self.assertIsNone(p.preview)

    def test_recorder(self):
        self.assertFalse(valid_shortcut("Ctrl+C"))
        self.assertTrue(valid_shortcut("Ctrl+Alt+M"))
        keys = Mock(keys=("Alt+Q", "Alt+X"), enabled=True)
        dialog = Preferences(self.panel, keys)
        dialog.show_key.begin()
        QTest.keyClick(dialog.show_key, Qt.Key_M, Qt.AltModifier)
        self.assertEqual(dialog.show_key.value, "Alt+M")
        dialog.reset_keys()
        self.assertEqual(dialog.show_key.value, "Alt+Q")
        self.assertTrue(Shortcuts.configure(keys, ("Alt+Q", "Alt+Q"), True))
        keys.register.assert_not_called()

    def test_cancel_invalid_hotkeys(self):
        keys = Mock(keys=("Alt+Q", "Alt+X"), enabled=True)
        keys.register.side_effect = [["Alt+T"], []]
        self.assertTrue(Shortcuts.configure(keys, ("Alt+T", "Alt+X"), True))
        self.assertEqual(keys.register.call_args.args[0], keys.keys)
        keys.settings.setValue.assert_not_called()
