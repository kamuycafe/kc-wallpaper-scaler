"""Offline presentation of the voluntary contribution link."""
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QDialog, QFrame, QLabel, QPushButton, QVBoxLayout

from .i18n import tr


DONATION_URL = (
    "https://www.paypal.com/donate/?business=VB8PS6GW5EFAA&no_recurring=1"
    "&item_name=Buy+us+a+coffee%21+Help+Kamuy+Caf%C3%A9+keep+developing+free%2C+"
    "open-source+software.+Thank+you+for+supporting+Urso+%26+Rina%21&currency_code=BRL"
)
ASSETS = Path(__file__).resolve().parents[1] / "assets" / "contribution"
QR_EDGE = 345


def qr_pixmap(asset_dir, pixel_ratio):
    renderer = QSvgRenderer(str(asset_dir / "paypal-qr.svg"))
    available = int(QR_EDGE * pixel_ratio)
    if renderer.isValid():
        modules = renderer.defaultSize().width()
        edge = (available // modules) * modules
        image = QImage(edge, edge, QImage.Format.Format_RGB32)
        image.fill(QColor("white"))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        renderer.render(painter, QRectF(0, 0, edge, edge))
        painter.end()
        picture = QPixmap.fromImage(image)
    else:
        picture = QPixmap(str(asset_dir / "paypal-qr.png")).scaled(
            available, available, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation
        )
    picture.setDevicePixelRatio(pixel_ratio)
    return picture


class ContributionDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setModal(False)
        self.setWindowIcon(parent.windowIcon())
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 16)
        layout.setSpacing(10)
        self.heading = self.label()
        self.heading.setObjectName("title")
        self.introduction = self.label()
        self.paypal_button = QPushButton(objectName="paypalContribution")
        self.paypal_button.setAutoDefault(False)
        self.paypal_button.clicked.connect(self.open_paypal)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setObjectName("contributionSeparator")
        self.qr = self.label()
        self.qr.setFixedSize(QR_EDGE, QR_EDGE)
        self.scan = self.label()
        self.terms = self.label()
        self.signature = self.label()
        self.error = self.label()
        self.error.setObjectName("warning")
        self.error.hide()
        self.close_button = QPushButton()
        self.close_button.setAutoDefault(False)
        self.close_button.clicked.connect(self.reject)
        for widget in (self.heading, self.introduction, self.paypal_button, line, self.qr,
                       self.scan, self.terms, self.signature, self.error, self.close_button):
            layout.addWidget(widget)
        for widget in (self.paypal_button, self.qr, self.close_button):
            layout.setAlignment(widget, Qt.AlignmentFlag.AlignHCenter)
        self.retranslate()
        self.close_button.setFocus()

    @staticmethod
    def label():
        return QLabel(alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True,
                      textFormat=Qt.TextFormat.PlainText)

    def showEvent(self, event):
        super().showEvent(event)
        self.qr.setPixmap(qr_pixmap(ASSETS, self.devicePixelRatioF()))
        self.error.hide()

    def open_paypal(self):
        destination = QUrl.fromEncoded(DONATION_URL.encode("ascii"), QUrl.ParsingMode.StrictMode)
        self.error.setVisible(not QDesktopServices.openUrl(destination))

    def retranslate(self):
        title = tr("Buy us a coffee!")
        self.setWindowTitle(title)
        self.heading.setText(title)
        self.introduction.setText(tr("Apoie o desenvolvimento de software gratuito e de código aberto do Kamuy Café."))
        self.paypal_button.setText(tr("Contribuir pelo PayPal"))
        self.qr.setAccessibleName(tr("QR code de contribuição do PayPal"))
        self.scan.setText(tr("Escaneie o código com a câmera do celular."))
        self.terms.setText(tr("Contribua com qualquer valor de forma voluntária, sem assinaturas ou cobranças recorrentes."))
        self.signature.setText(tr("Obrigado pelo apoio!\nUrso & Rina"))
        self.error.setText(tr("Não foi possível abrir o navegador. Você pode usar o QR code."))
        self.close_button.setText(tr("Fechar"))
        self.adjustSize()

