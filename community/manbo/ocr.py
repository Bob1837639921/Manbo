"""Freeze one display before showing the selection overlay."""
from functools import lru_cache

from PySide6.QtCore import Qt, QRect, Signal
from PySide6.QtGui import QPainter, QColor, QImage
from PySide6.QtWidgets import QWidget


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def recognize(image):
    import numpy as np
    from .layout import restore_layout
    rgb = image.convertToFormat(QImage.Format_RGB888)
    rows = np.frombuffer(rgb.constBits(), dtype=np.uint8).reshape(rgb.height(), rgb.bytesPerLine())
    bgr = rows[:, :rgb.width() * 3].reshape(rgb.height(), rgb.width(), 3)[:, :, ::-1].copy()
    result, _ = engine()(bgr)
    return restore_layout(result)


class Region(QWidget):
    ready = Signal(QImage)

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setCursor(Qt.CrossCursor)

    def start(self, screen):
        self.origin = None
        self.area = QRect()
        self.frame = screen.grabWindow(0)
        self.setScreen(screen)
        self.setGeometry(screen.geometry())
        self.show()
        self.raise_()
        self.activateWindow()

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawPixmap(self.rect(), self.frame)
        p.fillRect(self.rect(), QColor(12, 18, 30, 105))
        if not self.area.isEmpty():
            p.save()
            p.setClipRect(self.area)
            p.drawPixmap(self.rect(), self.frame)
            p.restore()
            p.setPen(QColor("#468aff"))
            p.drawRect(self.area.adjusted(0, 0, -1, -1))
        else:
            p.setPen(Qt.white)
            p.drawText(self.rect().adjusted(0, 30, 0, 0), Qt.AlignHCenter | Qt.AlignTop,
                       "拖动框选文字    ·    Esc 取消")
        p.end()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.origin = event.position().toPoint()
        else:
            self.hide()

    def mouseMoveEvent(self, event):
        if self.origin is not None:
            self.area = QRect(self.origin, event.position().toPoint()).normalized() & self.rect()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self.origin is None:
            return
        self.mouseMoveEvent(event)
        self.hide()
        r = self.area
        if min(r.width(), r.height()) >= 4:
            scale = self.frame.devicePixelRatio()
            self.ready.emit(self.frame.copy(*(round(i * scale) for i in r.getRect())).toImage())
