"""Continuous surfaces shared with the Windows edition."""
from PySide6.QtCore import QSize, QEvent, QObject, QRectF, Qt
from PySide6.QtGui import QIcon, QPixmap, QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QGraphicsDropShadowEffect, QMenu

# Manbo's light capsule uses radius 21 + 3, including its loading phase.
CARD = 24
WINDOW = 28
PANEL = 20
CONTROL = 14


def continuous_path(rect, radius, *, top_only=False):
    """Two mirrored cubics per corner, with zero curvature at the straight edges."""
    rect = QRectF(rect)
    r = max(0., min(radius, rect.width() / 2, rect.height() / 2))
    x, y, right, bottom = rect.left(), rect.top(), rect.right(), rect.bottom()
    path = QPainterPath()
    path.moveTo(x + r, y)

    def corner(cx, cy, dx, dy):
        # Local axes follow the incoming and outgoing edges. The first three
        # points are collinear at each end; the two halves meet at 45 degrees.
        def point(u, v):
            return cx + r * (dx * u - dy * v), cy + r * (dy * u + dx * v)

        path.lineTo(*point(-1, 0))
        path.cubicTo(*point(-.64, 0), *point(-.42, 0), *point(-.21, .21))
        path.cubicTo(*point(0, .42), *point(0, .64), *point(0, 1))

    corner(right, y, 1, 0)
    if top_only:
        path.lineTo(right, bottom)
        path.lineTo(x, bottom)
    else:
        corner(right, bottom, 0, 1)
        corner(x, bottom, -1, 0)
    corner(x, y, 0, -1)
    path.closeSubpath()
    return path


class ButtonFocus(QObject):
    """Show a focus ring for keyboard navigation, not the last mouse click."""

    def __init__(self, button):
        super().__init__(button)
        self.keyboard = False
        button.installEventFilter(self)

    def eventFilter(self, button, event):
        kind = event.type()
        if kind == QEvent.FocusIn:
            self.keyboard = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason, Qt.ShortcutFocusReason)
        elif kind == QEvent.MouseButtonPress:
            self.keyboard = False
        elif kind == QEvent.KeyPress and event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.keyboard = True
        else:
            return False
        button.update()
        return False


class _Surface(QObject):
    """Paint behind Qt's native content, preserving its input and focus handling."""

    def eventFilter(self, widget, event):
        if event.type() != QEvent.Paint:
            return False
        fill, stroke = self.fill, self.stroke
        if not widget.isEnabled():
            fill = self.disabled
        else:
            if isinstance(widget, QAbstractButton) and widget.isDown() and self.pressed:
                fill = self.pressed
            elif isinstance(widget, QAbstractButton) and widget.isChecked() and self.checked:
                fill = self.checked
                stroke = self.checked_border
            elif widget.underMouse() and self.hover:
                fill = self.hover
            if self.focus and widget.hasFocus() and (self.button_focus is None or self.button_focus.keyboard):
                if isinstance(widget, QAbstractButton):
                    if not fill:
                        fill = self.hover or self.checked
                else:
                    stroke = self.focus
        if not fill and not stroke:
            return False
        painter = QPainter(widget)
        painter.setRenderHint(QPainter.Antialiasing)
        width = 2 if stroke and stroke == self.checked_border else 1
        inset = width / 2 if stroke else 0
        bounds = QRectF(widget.rect()).adjusted(inset, inset, -inset, -inset)
        square = (self.radius == WINDOW or self.top_only) and widget.window().isMaximized()
        radius = 0 if square else self.radius
        path = continuous_path(bounds, radius, top_only=self.top_only)
        if fill:
            painter.fillPath(path, QColor(fill) if isinstance(fill, str) else fill)
        if stroke:
            painter.strokePath(path, QPen(QColor(stroke), width))
        painter.end()
        return False


def surface(widget, fill, radius=CONTROL, stroke=None, *, hover=None, pressed=None,
            checked=None, checked_border=None, focus=None, top_only=False, disabled=None):
    layer = getattr(widget, "_corner_surface", None)
    if layer is None:
        layer = _Surface(widget)
        layer.button_focus = ButtonFocus(widget) if isinstance(widget, QAbstractButton) else None
        widget._corner_surface = layer
        widget.installEventFilter(layer)
    layer.fill, layer.stroke, layer.radius = fill, stroke, radius
    layer.hover, layer.pressed = hover, pressed
    layer.checked, layer.checked_border = checked, checked_border
    layer.focus, layer.top_only = focus, top_only
    layer.disabled = disabled if disabled is not None else fill
    widget.setAttribute(Qt.WA_Hover, bool(hover))
    widget.update()


def set_close_icon(button, color, name="关闭", size=12):
    """Draw symmetric strokes without relying on a font baseline."""
    button.setAccessibleName(name)
    button.setToolTip("")
    button.setCursor(Qt.PointingHandCursor)
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    pixmap.setDevicePixelRatio(4)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), 1.45, Qt.SolidLine, Qt.RoundCap))
    painter.translate(8, 8)
    half = size // 2 - 1
    painter.drawLine(-half, -half, half, half)
    painter.drawLine(-half, half, half, -half)
    painter.end()
    button.setIcon(QIcon(pixmap))
    button.setIconSize(QSize(16, 16))


class RoundedMenu(QMenu):
    def __init__(self, parent, palette):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlag(Qt.FramelessWindowHint)
        bg, line, active = palette
        surface(self, bg, PANEL, line)
        self.selection_color = QColor(active)

    def showEvent(self, event):
        super().showEvent(event)
        # The Windows Qt style adds a rectangular shadow after polishing.
        # Its offset shows through the transparent corners of our custom panel.
        if isinstance(self.graphicsEffect(), QGraphicsDropShadowEffect):
            self.setGraphicsEffect(None)

    def paintEvent(self, event):
        action = self.activeAction()
        if action and action.isEnabled() and not action.isSeparator():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.fillPath(continuous_path(self.actionGeometry(action), CONTROL - 3), self.selection_color)
            painter.end()
        super().paintEvent(event)
