"""Community preferences. Only persist controls implemented by this build."""
from PySide6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from .capsule import LanguageButton
from .corners import CARD, CONTROL, surface, set_close_icon
from .translate import LANGUAGES, PROVIDERS, provider_ready


class ToggleSwitch(QCheckBox):
    """圆润平滑的主题开关控件。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(44, 24)
        self.setCursor(Qt.PointingHandCursor)
        self._pos = 0.0
        self._on_color = QColor("#0067B8")
        self._off_color = QColor("#CFDDEB")
        self._knob_color = QColor("#FFFFFF")
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_pos)
        self.toggled.connect(self._animate)

    def _set_pos(self, value):
        self._pos = float(value)
        self.update()

    def _animate(self, checked):
        target = 1.0 if checked else 0.0
        if not self.isVisible():
            self._anim.stop()
            self._pos = target
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(target)
        self._anim.start()

    def set_theme(self, palette):
        self._on_color = QColor(palette["primary"])
        self._off_color = QColor(palette["border"])
        self.update()

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        r = h / 2.0
        c0, c1 = self._off_color, self._on_color
        t = self._pos
        track = QColor(
            round(c0.red() + (c1.red() - c0.red()) * t),
            round(c0.green() + (c1.green() - c0.green()) * t),
            round(c0.blue() + (c1.blue() - c0.blue()) * t),
        )
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(QRectF(0, 0, w, h), r, r)

        margin = 3.0
        knob_d = h - margin * 2.0
        knob_x = margin + (w - knob_d - margin * 2.0) * t
        p.setBrush(self._knob_color)
        p.setPen(QPen(QColor(0, 0, 0, 26), 0.7))
        p.drawEllipse(QRectF(knob_x, margin, knob_d, knob_d))


class ShortcutRecorder(QPushButton):
    """Record a single chord and keep the previous value until it is valid."""
    def __init__(self, default):
        super().__init__(default)
        self.value = default
        self.recording = False
        self.setAutoDefault(False)
        self.setMinimumWidth(180)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self.begin)

    def begin(self):
        self.setFocus()
        self.recording = True
        self.setText("请按组合键…")

    def finish(self, value):
        self.value = value
        self.recording = False
        self.setText(value)

    def focusOutEvent(self, event):
        self.finish(self.value)
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if not self.recording:
            return super().keyPressEvent(event)
        key = event.key()
        if key == Qt.Key_Escape:
            self.finish(self.value)
        elif key not in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta):
            value = QKeySequence(event.keyCombination()).toString(QKeySequence.PortableText)
            if valid_shortcut(value):
                self.finish(value)
            else:
                self.setText("组合无效，请重按")
        event.accept()


def valid_shortcut(value):
    import re
    if re.fullmatch(r"Shift\+[A-Z0-9]", value):
        return False
    if value in ("Ctrl+C", "Ctrl+V", "Ctrl+X", "Ctrl+A", "Ctrl+Z", "Alt+F4", "Alt+Tab", "Ctrl+S"):
        return False
    return bool(re.fullmatch(r"(?:(?:Ctrl|Alt|Shift)\+)+(?:[A-Z0-9]|F[1-9]|F1[0-2])|F[1-9]|F1[0-2]", value))


class Preferences(QDialog):
    def __init__(self, panel, shortcuts):
        super().__init__(None, Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        surface(self, panel.paper, CARD, panel.outline)
        self.setWindowTitle("Manbo Community")
        self.setFixedWidth(422)
        self.setObjectName("preferences")
        self.setStyleSheet(panel.styleSheet())
        self.panel = panel
        self.shortcuts = shortcuts
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 22)
        layout.setSpacing(14)

        def row(label, *widgets):
            line = QHBoxLayout()
            line.addWidget(QLabel(label))
            line.addStretch()
            for control in widgets:
                line.addWidget(control)
            layout.addLayout(line)

        close = QPushButton(objectName="close")
        close.setFixedSize(28, 28)
        set_close_icon(close, panel.ink)
        close.clicked.connect(self.reject)
        header = QHBoxLayout()
        header.addWidget(QLabel("翻译与外观", objectName="section"), 1)
        header.addWidget(close)
        layout.addLayout(header)
        self.target = panel.target
        self.language = LanguageButton(LANGUAGES[self.target], objectName="language")
        self.language.menu_colors = panel.language.menu_colors
        self.language.clicked.connect(self.choose)
        row("目标语言", self.language)
        self.provider, saved_creds = panel.active_provider()
        self.service = LanguageButton(PROVIDERS.get(self.provider, "请选择服务"), items=PROVIDERS, objectName="language")
        self.service.menu_colors = panel.language.menu_colors
        self.service.clicked.connect(self.choose_provider)
        row("翻译服务", self.service)

        self.cred_inputs = {}
        self.cred_groups = {}
        self.cred_box = QWidget(self)
        cred_layout = QVBoxLayout(self.cred_box)
        cred_layout.setContentsMargins(0, 0, 0, 2)
        cred_layout.setSpacing(8)

        def build_group(provider_key, specs):
            box = QWidget(self.cred_box)
            box_layout = QVBoxLayout(box)
            box_layout.setContentsMargins(0, 0, 0, 0)
            box_layout.setSpacing(8)
            for key, title, hint, secret in specs:
                line = QHBoxLayout()
                tag = QLabel(title)
                tag.setFixedWidth(74)
                field = QLineEdit(saved_creds.get(key, ""))
                field.setPlaceholderText(hint)
                if secret:
                    field.setEchoMode(QLineEdit.Password)
                surface(field, panel.subtle, CONTROL)
                self.cred_inputs[key] = field
                line.addWidget(tag)
                line.addWidget(field, 1)
                box_layout.addLayout(line)
            cred_layout.addWidget(box)
            self.cred_groups[provider_key] = box

        build_group("baidu", (
            ("baidu_app_id", "APP ID", "百度翻译开放平台 APP ID", False),
            ("baidu_secret", "密钥", "百度翻译开放平台密钥", True),
        ))
        build_group("tencent", (
            ("tencent_id", "SecretId", "腾讯云 API SecretId", False),
            ("tencent_key", "SecretKey", "腾讯云 API SecretKey", True),
        ))
        build_group("openai", (
            ("ai_base_url", "接口地址", "如 https://api.deepseek.com/v1", False),
            ("ai_model", "模型名称", "如 deepseek-chat", False),
            ("ai_api_key", "API Key", "API Key（本地 Ollama 可留空）", True),
        ))
        cred_note = QLabel("密钥仅保存在本机社区版配置中，直连所选官方接口。", objectName="status")
        cred_note.setWordWrap(True)
        cred_layout.addWidget(cred_note)
        layout.addWidget(self.cred_box)

        self.themes = QButtonGroup(self)
        for name in ("系统", "浅色", "深色"):
            button = QPushButton(name, checkable=True)
            self.themes.addButton(button)
            button.setChecked(panel.theme == name)
        row("外观", *self.themes.buttons())
        layout.addSpacing(3)
        layout.addWidget(QLabel("快捷键与划词", objectName="section"))
        self.double = ToggleSwitch()
        self.double.setAccessibleName("连续复制翻译")
        self.double.setChecked(shortcuts.enabled)
        row("连续两次 Ctrl+C 翻译", self.double)
        self.description = QLabel(objectName="status")
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        self.show_key, self.ocr_key = [ShortcutRecorder(key) for key in shortcuts.keys]
        row("打开输入窗口", self.show_key)
        row("截图提字", self.ocr_key)
        self.warning = QLabel(objectName="warning")
        self.warning.setWordWrap(True)
        self.warning.hide()
        layout.addWidget(self.warning)
        reset = QPushButton("恢复默认快捷键")
        reset.clicked.connect(self.reset_keys)
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        save = QPushButton("保存", objectName="primary")
        save.clicked.connect(self.save)
        footer = QHBoxLayout()
        footer.addWidget(reset)
        footer.addStretch()
        footer.addWidget(cancel)
        footer.addWidget(save)
        layout.addSpacing(6)
        layout.addLayout(footer)
        panel.style_buttons(self)
        for control in self.findChildren(QPushButton):
            control.setAutoDefault(False)
            control.setCursor(Qt.PointingHandCursor)
        self.sync_provider_ui()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.position().y() < 60:
            if self.windowHandle().startSystemMove():
                return
        super().mousePressEvent(event)

    def reset_keys(self):
        self.show_key.finish("Alt+Q")
        self.ocr_key.finish("Alt+X")

    def choose(self):
        code = self.language.pick(self.target)
        if code:
            self.target = code
            self.language.setText(LANGUAGES[code])

    def choose_provider(self):
        code = self.service.pick(self.provider)
        if code:
            self.set_provider_choice(code)

    def set_provider_choice(self, code):
        if code not in PROVIDERS:
            return
        self.provider = code
        self.service.setText(PROVIDERS[code])
        self.warning.hide()
        self.sync_provider_ui()

    def sync_provider_ui(self):
        needs_keys = self.provider in self.cred_groups
        for key, group in self.cred_groups.items():
            group.setVisible(key == self.provider)
        self.cred_box.setVisible(needs_keys)
        self.description.setText(
            f"开启后，连续复制的相同文字会发送至 {PROVIDERS.get(self.provider, '所选服务')}。\n"
            "截图提字在本机完成，识别结果不会自动发送。"
        )
        self.adjustSize()

    def collect_credentials(self):
        return {key: field.text().strip() for key, field in self.cred_inputs.items()}

    def save(self):
        creds = self.collect_credentials()
        if not provider_ready(self.provider, creds):
            messages = {
                "baidu": "请填写完整的百度翻译 APP ID 和密钥，或切换为免密钥服务。",
                "tencent": "请填写完整的腾讯云 SecretId 和 SecretKey，或切换为免密钥服务。",
                "openai": "请填写 AI 模型名称与 API Key（本地服务可免填 Key）。",
            }
            self.warning.setText(messages.get(self.provider, "请选择可用的翻译服务。"))
            self.warning.show()
            self.adjustSize()
            return
        keys = (self.show_key.value, self.ocr_key.value)
        error = self.shortcuts.configure(keys, self.double.isChecked())
        if error:
            self.warning.setText(error)
            self.warning.show()
            self.adjustSize()
            return
        self.panel.apply_theme(self.themes.checkedButton().text())
        self.panel.set_provider(self.provider, creds, target=self.target)
        self.panel.snip.setToolTip(keys[1])
        self.panel.refresh_note()
        self.accept()
