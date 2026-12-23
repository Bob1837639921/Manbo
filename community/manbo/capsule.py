"""Small, tray-resident translator. The UI owns one cancellable session."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from PySide6.QtCore import Qt, QSettings, QPoint, QPointF, Signal, QTimer, QPropertyAnimation, QEasingCurve, QVariantAnimation, QRectF, QSize
from PySide6.QtGui import QCursor, QShortcut, QTextDocument, QPainter, QPolygonF, QColor
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QPlainTextEdit, QLabel,
    QHBoxLayout, QVBoxLayout, QFrame,
)

from .corners import CARD, CONTROL, RoundedMenu, continuous_path, set_close_icon, surface
from .loading import draw_runner
from .translate import translate, LANGUAGES
from .ocr import Region, recognize


class LanguageButton(QPushButton):
    """Draw the indicator on the same surface as the label in both themes."""
    def pick(self, target):
        menu = RoundedMenu(self, self.menu_colors)
        for code, label in LANGUAGES.items():
            menu.addAction(("✓   " if code == target else "     ") + label).setData(code)
        pos = QPoint(self.width() - menu.sizeHint().width(), self.height() + 5)
        picked = menu.exec(self.mapToGlobal(pos))
        menu.deleteLater()
        return picked.data() if picked else None

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ink = self.palette().buttonText().color()
        ink.setAlpha(204 if self.underMouse() else 158)
        p.setPen(Qt.NoPen)
        p.setBrush(ink)
        p.translate(self.width() - 16, self.height() / 2)
        p.drawPolygon(QPolygonF([QPointF(-4, -2), QPointF(4, -2), QPointF(0, 3)]))
        p.end()


class Capsule(QWidget):
    preferences_requested = Signal()
    completed = Signal(object, str, str, str)

    def __init__(self, icon):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Manbo Community")
        self.compact = QSize(116, 58)
        self.waiting = False
        self.preview = None
        self.expand = QVariantAnimation(self, duration=270)
        self.expand.setStartValue(0.)
        self.expand.setEndValue(1.)
        self.expand.valueChanged.connect(self.expand_frame)
        self.expand.finished.connect(self.show_card)
        self.settings = QSettings("ManboCommunity", "Preferences")
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.token = Event()
        self.completed.connect(self.finish, Qt.QueuedConnection)
        self.region = Region()
        self.region.ready.connect(lambda image: self.run("ocr", image))
        self.source = ""
        self.theme = self.settings.value("theme", "系统")
        if self.theme not in ("系统", "浅色", "深色"):
            self.theme = "系统"
        self.card = QFrame(self, objectName="card")
        self.card.setFixedWidth(464)
        body = QVBoxLayout(self.card)
        body.setContentsMargins(18, 14, 18, 14)
        body.setSpacing(10)
        top = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(icon.pixmap(26, 26))
        top.addWidget(mark)
        self.title = QLabel("Manbo", objectName="brand")
        top.addWidget(self.title)
        top.addStretch()
        self.target = self.settings.value("lang", "zh-CN")
        if self.target not in LANGUAGES:
            self.target = "zh-CN"
        self.language = LanguageButton(LANGUAGES[self.target], objectName="language")
        self.language.setToolTip("目标语言")
        self.language.setCursor(Qt.PointingHandCursor)
        self.language.clicked.connect(self.choose_language)
        top.addWidget(self.language)
        self.preferences = self.button("设置", self.open_preferences, "偏好设置")
        top.addWidget(self.preferences)
        self.close_btn = self.button("", self.hide, "关闭 · Esc", "close")
        self.close_btn.setFixedSize(28, 28)
        top.addWidget(self.close_btn)
        body.addLayout(top)
        self.original = QPlainTextEdit(readOnly=True)
        self.original.setMaximumHeight(0)
        self.original.setMinimumHeight(0)
        self.original.setObjectName("original")
        self.original.hide()
        body.addWidget(self.original)
        self.motion = QPropertyAnimation(self.original, b"maximumHeight", self)
        self.motion.setDuration(190)
        self.motion.setEasingCurve(QEasingCurve.OutCubic)
        self.motion.valueChanged.connect(self.fit)
        self.motion.finished.connect(self.settled)
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("输入或粘贴文字，按 Ctrl + Enter 翻译")
        self.text.setFixedHeight(108)
        body.addWidget(self.text)
        self.tick = QTimer(self, interval=33)
        self.tick.timeout.connect(self.update)
        self.status = QLabel(objectName="status")
        self.status.setWordWrap(True)
        body.addWidget(self.status)
        footer = QHBoxLayout()
        self.toggle = self.button("原文", self.reveal)
        self.snip = self.button("截图提字", self.capture, "Alt + X")
        self.edit = self.button("编辑", lambda: self.editor(self.source))
        self.copy = self.button("复制", self.copy_text)
        self.go = self.button("翻译", self.submit, "Ctrl + Enter", "primary")
        for control in (self.toggle, self.snip, self.edit):
            footer.addWidget(control)
        footer.addStretch()
        footer.addWidget(self.copy)
        footer.addWidget(self.go)
        body.addLayout(footer)
        QShortcut("Escape", self, activated=self.hide)
        QShortcut("Ctrl+Return", self, activated=self.submit)
        self.apply_theme(self.theme)
        QApplication.styleHints().colorSchemeChanged.connect(lambda: self.apply_theme(self.theme))

    def open_preferences(self):
        self.preferences_requested.emit()

    def button(self, label, action, tip="", name=""):
        button = QPushButton(label, objectName=name)
        button.setCursor(Qt.PointingHandCursor)
        button.setToolTip(tip)
        button.clicked.connect(action)
        return button

    def apply_theme(self, theme):
        self.theme = theme
        self.settings.setValue("theme", theme)
        dark = theme == "深色" or (theme == "系统" and QApplication.styleHints().colorScheme == Qt.ColorScheme.Dark)
        bg, fg, line, subtle, muted = (
            ("#24252b", "#f2f3f8", "#41434e", "#32343d", "#bac0ce") if dark else
            ("#ffffff", "#17223a", "#d9deea", "#f2f5fa", "#586884")
        )
        self.paper, self.outline, self.ink = QColor(bg), QColor(line), QColor(fg)
        self.subtle = subtle
        self.language.menu_colors = (bg, line, subtle)
        self.card.setAutoFillBackground(False)
        surface(self.card, bg, CARD, line)
        surface(self.original, subtle, CONTROL)
        set_close_icon(self.close_btn, muted)
        self.close_btn.setToolTip("关闭 · Esc")
        self.style_buttons(self.card)
        self.setStyleSheet(f"""
            QWidget {{color:{fg}; font:14px "Microsoft YaHei UI";}}
            #card {{background:transparent; border:none;}}
            #brand {{font:700 18px "Segoe UI";}}
            #status {{color:{muted}; font-size:12px;}}
            QPushButton {{border:0; background:transparent; padding:7px 12px;}}
            #section {{font-weight:700; font-size:16px;}}
            #warning {{color:{"#ffa694" if dark else "#ab3023"};}}
            QPushButton:checked {{color:white;}}
            #language {{padding-right:32px;}}
            QMenu {{background:transparent; color:{fg}; border:none; padding:7px;}}
            QMenu::item {{padding:6px 14px;}} QMenu::item:selected {{background:transparent;}}
            #close {{padding:0;}}
            #primary {{color:white; padding:7px 23px;}}
            QPlainTextEdit {{border:0; background:{bg}; font-size:18px; selection-background-color:#2766e0; selection-color:white;}}
            #original {{font-size:15px; color:{muted}; background:transparent; padding:6px;}}
        """)

    def style_buttons(self, root):
        for button in root.findChildren(QPushButton):
            if button.objectName() == "primary":
                surface(button, "#215de0", CONTROL, hover="#124ac6", pressed="#124ac6")
            elif button.objectName() == "close":
                surface(button, None, 12, hover=self.subtle)
            else:
                surface(button, self.subtle, CONTROL, hover=self.outline, checked="#215de0",
                        focus="#215de0")

    def fit(self):
        self.card.layout().invalidate()
        self.card.setFixedHeight(self.card.sizeHint().height())
        self.card.layout().activate()
        self.setFixedSize(self.card.size())
        self.clamp()

    def clamp(self):
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        bounds = screen.availableGeometry()
        self.move(max(bounds.left(), min(self.x(), bounds.right() - self.width() + 1)),
                  max(bounds.top(), min(self.y(), bounds.bottom() - self.height() + 1)))

    def settled(self):
        if not self.original.maximumHeight():
            self.original.hide()
        self.fit()

    def reveal(self):
        opened = self.toggle.text() == "收起"
        self.motion.stop()
        self.original.show()
        self.toggle.setText("原文" if opened else "收起")
        self.motion.setStartValue(self.original.maximumHeight())
        self.motion.setEndValue(0 if opened else self.content_height(self.original, 112, 26))
        self.motion.start()

    def content_height(self, field, cap, pad):
        doc = QTextDocument()
        doc.setDefaultFont(field.font())
        doc.setPlainText(field.toPlainText())
        doc.setTextWidth(self.card.width() - 76)
        return min(cap, int(doc.size().height()) + pad)

    def display(self, mode, content="", note="", near=False):
        busy, result = mode == "busy", mode == "result"
        animate = self.waiting and self.isVisible() and not busy
        self.expand.stop()
        self.motion.stop()
        self.preview = None
        self.waiting = busy
        if busy:
            center = self.frameGeometry().center()
            self.card.hide()
            self.setFixedSize(self.compact)
            if near:
                self.move(QCursor.pos() + QPoint(12, 16))
            else:
                self.move(center - self.rect().center())
            self.clamp()
            self.setToolTip("按 Esc 取消")
            self.tick.start()
            self.show()
            self.raise_()
            self.activateWindow()
            self.update()
            return
        self.setToolTip("")
        self.tick.stop()
        self.original.hide()
        self.original.setMaximumHeight(0)
        self.toggle.setText("原文")
        self.toggle.setVisible(result)
        self.edit.setVisible(result)
        self.snip.setVisible(mode == "edit")
        self.go.setVisible(mode == "edit")
        self.text.setReadOnly(result)
        self.text.setPlainText(content)
        self.text.setFixedHeight(self.content_height(self.text, 260, 10) if result else 96)
        self.status.setText(note)
        self.status.setVisible(bool(note))
        self.focus_editor = mode == "edit"
        if animate:
            # Render at final width once. Only the clip changes during expansion.
            self.anchor = self.frameGeometry().center()
            self.card.layout().invalidate()
            self.card.setFixedHeight(self.card.sizeHint().height())
            self.card.layout().activate()
            self.preview = self.card.grab()
            self.expand_frame(0.)
            self.expand.start()
        else:
            self.show_card()
            self.show()
            self.raise_()
            self.activateWindow()

    def expand_frame(self, t):
        self.progress = t
        size = self.compact + (self.card.size() - self.compact) * (1 - (1 - t) ** 3)
        self.setFixedSize(size)
        self.move(self.anchor - self.rect().center())
        self.clamp()
        self.update()

    def paintEvent(self, event):
        if not self.waiting and self.preview is None:
            return
        t = 0 if self.waiting else self.progress
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        clip = continuous_path(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), CARD)
        p.fillPath(clip, self.paper)
        p.setPen(self.outline)
        p.drawPath(clip)
        p.setClipPath(clip)
        if t < .55:
            ink = QColor(self.ink)
            ink.setAlphaF(1 - t / .55)
            draw_runner(p, QRectF((self.width()-84)/2, (self.height()-36)/2, 84, 36), ink)
        if self.preview is not None and t > .38:
            p.setOpacity(min(1., (t - .38) / .62))
            p.drawPixmap((self.width()-self.card.width())//2, (self.height()-self.card.height())//2,
                         self.preview)
        p.end()

    def show_card(self):
        self.preview = None
        self.card.show()
        self.fit()
        if self.focus_editor:
            self.text.setFocus()
        self.update()

    def editor(self, content=""):
        self.token.set()
        self.source = ""
        note = ("连续两次 Ctrl+C 会把相同的文字发送给 Google，可在设置中关闭。"
                if self.settings.value("selection", True, type=bool) else "翻译使用 Google 在线服务。")
        self.display("edit", content, note)
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        self.move(screen.availableGeometry().center() - self.rect().center())

    def capture(self):
        self.hide()
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        QTimer.singleShot(140, lambda: self.region.start(screen))

    def submit(self):
        if self.go.isVisible() and self.text.toPlainText().strip():
            self.run("translate", self.text.toPlainText())

    def copy_text(self):
        if self.text.toPlainText():
            QApplication.clipboard().setText(self.text.toPlainText())
            self.copy.setText("已复制")
            QTimer.singleShot(1000, lambda: self.copy.setText("复制"))

    def choose_language(self):
        code = self.language.pick(self.target)
        if code:
            self.set_language(code)

    def set_language(self, code):
        if code == self.target:
            return
        self.target = code
        self.language.setText(LANGUAGES[self.target])
        self.settings.setValue("lang", self.target)
        if self.source and self.isVisible():
            self.run("translate", self.source)

    def run(self, mode, value, near=False):
        self.token.set()
        token = self.token = Event()
        target = self.target
        self.source = value if mode == "translate" else ""
        self.display("busy", near=near or not self.isVisible())

        def work():
            if token.is_set():
                return
            try:
                data = recognize(value) if mode == "ocr" else translate(value, target, token.is_set)
                error = "" if data else "未识别到文字，请重新框选。"
            except Exception:
                data = ""
                error = ("识别失败，请确认 OCR 依赖已安装。" if mode == "ocr" else
                         "无法连接 Google 翻译或返回异常，请检查网络后重试。")
            if not token.is_set():
                self.completed.emit(token, mode, data, error)
        self.pool.submit(work)

    def finish(self, token, mode, content, error):
        if token is not self.token or token.is_set() or not self.isVisible():
            return
        if error or mode == "ocr":
            original = self.source
            self.source = ""
            self.display("edit", original if error else content, error or "本地识别完成，点击翻译才会发送文字。")
        else:
            self.original.setPlainText(self.source)
            self.display("result", content)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def hideEvent(self, event):
        self.token.set()
        self.source = ""
        self.waiting = False
        self.expand.stop()
        self.motion.stop()
        self.preview = None
        self.tick.stop()
        super().hideEvent(event)

    def shutdown(self):
        self.token.set()
        self.pool.shutdown(wait=False, cancel_futures=True)
