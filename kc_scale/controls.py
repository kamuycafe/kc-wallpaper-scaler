from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QButtonGroup, QGridLayout, QPushButton, QWidget
from .i18n import tr


def shape_icon(ratio):
    icon = QPixmap(48, 28)
    icon.fill(Qt.GlobalColor.transparent)
    painter = QPainter(icon)
    painter.setPen(QPen(QColor("#C5E5FF"), 2))
    if ratio is None:
        painter.setPen(QPen(QColor("#C5E5FF"), 2, Qt.PenStyle.DashLine))
        ratio = 1.4
    width = min(31, 21 * ratio)
    height = width / ratio
    painter.drawRoundedRect(QRectF((48-width)/2, (28-height)/2, width, height), 1, 1)
    painter.end()
    return QIcon(icon)


class RatioGrid(QWidget):
    currentIndexChanged = Signal(int)

    def __init__(self, ratios, tooltips):
        super().__init__()
        self.ratios = ratios
        self.group = QButtonGroup(self)
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.buttons = []
        for i, label in enumerate(ratios):
            button = QPushButton(tr(label))
            ratio = None
            if ":" in label:
                width, height = map(int, label.split(":"))
                ratio = width / height
            button.setIcon(shape_icon(ratio if label != "Original" else 1.5))
            button.setIconSize(QSize(24, 16))
            button.setCheckable(True)
            button.setToolTip(tr(tooltips.get(label, label)))
            self.group.addButton(button, i)
            layout.addWidget(button, i // 3, i % 3)
            self.buttons.append(button)
        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.currentIndexChanged.emit)

    def currentData(self):
        return self.ratios[self.group.checkedId()]

    def findData(self, value):
        return self.ratios.index(value)

    def setCurrentIndex(self, index):
        self.buttons[index].setChecked(True)
        self.currentIndexChanged.emit(index)
