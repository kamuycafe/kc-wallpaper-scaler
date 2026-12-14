from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from .i18n import tr
from .imaging import LANCZOS


def pixmap(image, limit=1600):
    thumbnail = image.copy() if max(image.size) <= limit else image.resize(
        tuple(max(1, round(axis * limit / max(image.size))) for axis in image.size), LANCZOS)
    buffer = thumbnail.tobytes()
    qimage = QImage(buffer, thumbnail.width, thumbnail.height, QImage.Format.Format_RGBA8888)
    return QPixmap.fromImage(qimage)


class Canvas(QWidget):
    changed = Signal(tuple)
    wheel_zoom = Signal(int)
    handles = ((0, 0), (1, 0), (0, 1), (1, 1))

    def __init__(self):
        super().__init__()
        self.setMinimumSize(300, 270)
        self.setMouseTracking(True)
        self.picture = self.before = None
        self.crop = None
        self.zoom = 1
        self.split = .5
        self.drag = None
        self.mode = "crop"
        self.free_crop = False
        self.fixed_crop = False
        self.pan = QPointF()
        tile = QPixmap(24, 24)
        tile.fill(QColor("#273548"))
        painter = QPainter(tile)
        painter.fillRect(0, 0, 12, 12, QColor("#425269"))
        painter.fillRect(12, 12, 12, 12, QColor("#425269"))
        painter.end()
        self.checkerboard = QBrush(tile)

    def images(self, picture=None, before=None, crop=None):
        self.picture, self.before, self.crop = picture, before, crop
        self.update()

    def image_rect(self):
        aspect = self.picture.width() / self.picture.height()
        width = max(1, min(self.width() - 24, (self.height() - 24) * aspect)) * self.zoom
        height = width / aspect
        return QRectF((self.width() - width) / 2 + self.pan.x(),
                      (self.height() - height) / 2 + self.pan.y(), width, height)

    def crop_rect(self, area):
        x0, y0, x1, y1 = self.crop
        return QRectF(area.left() + area.width() * x0, area.top() + area.height() * y0,
                      area.width() * (x1 - x0), area.height() * (y1 - y0))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#101722"))
        painter.setPen(QColor("#E4EDF7"))
        if self.picture is None:
            center = self.rect().center()
            icon = QRectF(center.x() - 22, center.y() - 56, 44, 34)
            painter.setPen(QPen(QColor("#65B5FF"), 2))
            painter.drawRoundedRect(icon, 4, 4)
            painter.drawLine(QPointF(center.x(), icon.top() + 7), QPointF(center.x(), icon.bottom() - 7))
            painter.drawLine(QPointF(center.x() - 6, icon.bottom() - 13), QPointF(center.x(), icon.bottom() - 7))
            painter.drawLine(QPointF(center.x() + 6, icon.bottom() - 13), QPointF(center.x(), icon.bottom() - 7))
            painter.setPen(QColor("#E4EDF7"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             tr("Arraste suas imagens aqui"))
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        area = self.image_rect()
        painter.fillRect(area, self.checkerboard)
        painter.drawPixmap(area, self.picture, QRectF(self.picture.rect()))
        if self.mode == "compare" and self.before:
            x = area.left() + area.width() * self.split
            painter.save()
            painter.setClipRect(QRectF(area.left(), area.top(), area.width() * self.split, area.height()))
            painter.fillRect(area, self.checkerboard)
            painter.drawPixmap(area, self.before, QRectF(self.before.rect()))
            painter.restore()
            painter.setPen(QPen(QColor("#65B5FF"), 2))
            painter.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            painter.setBrush(QColor("#65B5FF"))
            painter.drawEllipse(QPointF(x, area.center().y()), 5, 5)
        if self.mode == "crop" and self.crop:
            crop = self.crop_rect(area)
            shade = QPainterPath()
            shade.addRect(area)
            shade.addRect(crop)
            painter.fillPath(shade, QColor(0, 0, 0, 150))
            painter.setPen(QPen(QColor("#65B5FF"), 1))
            painter.drawRect(crop)
            for factor in (1 / 3, 2 / 3):
                x, y = crop.x() + crop.width() * factor, crop.y() + crop.height() * factor
                painter.drawLine(QPointF(x, crop.top()), QPointF(x, crop.bottom()))
                painter.drawLine(QPointF(crop.left(), y), QPointF(crop.right(), y))
            for hx, hy in (() if self.fixed_crop else self.handles):
                x, y = crop.x() + hx * crop.width(), crop.y() + hy * crop.height()
                painter.fillRect(QRectF(x - 4, y - 4, 8, 8), QColor("#E4EDF7"))

    def mousePressEvent(self, event):
        if self.picture is None:
            return
        point = event.position()
        if event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton):
            self.drag = ("pan", point, self.pan)
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        area = self.image_rect()
        if self.mode == "compare" and self.before:
            self.drag = ("split",)
            self.mouseMoveEvent(event)
        if self.mode == "crop" and self.crop:
            crop = self.crop_rect(area)
            for hx, hy in (() if self.fixed_crop else self.handles):
                handle = QPointF(crop.x() + hx * crop.width(), crop.y() + hy * crop.height())
                if (point - handle).manhattanLength() < 15:
                    self.drag = ("resize", hx, hy, self.crop)
                    return
            if crop.contains(point):
                self.drag = ("move", point, self.crop)

    def mouseMoveEvent(self, event):
        if not self.drag:
            return
        area, point = self.image_rect(), event.position()
        kind, *data = self.drag
        if kind == "pan":
            start, initial = data
            self.pan = initial + point - start
        elif kind == "split":
            self.split = max(0, min(1, (point.x() - area.x()) / area.width()))
        elif kind == "move":
            start, (x0, y0, x1, y1) = data
            dx = max(-x0, min(1 - x1, (point.x() - start.x()) / area.width()))
            dy = max(-y0, min(1 - y1, (point.y() - start.y()) / area.height()))
            self.crop = (x0 + dx, y0 + dy, x1 + dx, y1 + dy)
        elif kind == "resize":
            hx, hy, (x0, y0, x1, y1) = data
            anchor_x, anchor_y = (x0 if hx else x1), (y0 if hy else y1)
            sx, sy = (1 if hx else -1), (1 if hy else -1)
            width, height = x1 - x0, y1 - y0
            if self.free_crop:
                pointer_x = (point.x() - area.x()) / area.width()
                pointer_y = (point.y() - area.y()) / area.height()
                x = min(1, max(anchor_x + min(.005, 1 - anchor_x), pointer_x)) if hx else max(0, min(anchor_x - min(.005, anchor_x), pointer_x))
                y = min(1, max(anchor_y + min(.005, 1 - anchor_y), pointer_y)) if hy else max(0, min(anchor_y - min(.005, anchor_y), pointer_y))
            else:
                vx, vy = sx * width * area.width(), sy * height * area.height()
                delta = point - QPointF(area.x() + anchor_x * area.width(), area.y() + anchor_y * area.height())
                scale = (delta.x() * vx + delta.y() * vy) / (vx * vx + vy * vy)
                maximum = min((1 - anchor_x if hx else anchor_x) / width,
                              (1 - anchor_y if hy else anchor_y) / height)
                scale = max(min(.01 / max(width, height), maximum), min(scale, maximum))
                x, y = anchor_x + sx * width * scale, anchor_y + sy * height * scale
            self.crop = (min(x, anchor_x), min(y, anchor_y), max(x, anchor_x), max(y, anchor_y))
        if kind in ("move", "resize"):
            self.changed.emit(self.crop)
        self.update()

    def mouseReleaseEvent(self, event):
        self.drag = None

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if self.picture is None or self.picture.isNull() or not delta or self.drag:
            event.ignore()
            return
        cursor = event.position()
        old_center = self.image_rect().center()
        old_zoom = self.zoom
        self.wheel_zoom.emit(delta)
        if self.zoom != old_zoom and self.zoom > 1:
            # Keep the same image point under the cursor. At 100% restore fit.
            self.pan += (cursor - old_center) * (1 - self.zoom / old_zoom)
            self.update()
        event.accept()

    def set_zoom(self, value):
        self.zoom = value / 100
        if self.zoom == 1:
            self.pan = QPointF()
        self.update()
