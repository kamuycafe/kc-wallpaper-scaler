from pathlib import Path

from PySide6.QtCore import QDir, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QFileDialog, QGridLayout, QHBoxLayout, QLabel, QToolButton, QWidget

from .i18n import tr


ASSET_ROOT = Path(__file__).resolve().parents[1] / "assets"


class ImportActivity(QWidget):
    def __init__(self):
        super().__init__()
        self.frames = []
        strip = QPixmap(str(ASSET_ROOT / "coffee-import.png"))
        for column in range(strip.width() // 32):
            self.frames.append(strip.copy(column * 32, 0, 32, 32))
        self.frame = 0
        self.icon = QLabel()
        self.icon.setFixedSize(32, 32)
        self.message_source = "Importando imagens..."
        self.message = QLabel(tr(self.message_source), objectName="hint")
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.icon)
        row.addWidget(self.message, 1)
        self.timer = QTimer(self, interval=160)
        self.timer.timeout.connect(self.advance)
        self.hide()

    def advance(self):
        if self.frames:
            self.frame = (self.frame + 1) % len(self.frames)
            self.icon.setPixmap(self.frames[self.frame])

    def start(self):
        self.frame = -1
        self.advance()
        self.set_message("Importando imagens...")
        self.show()
        self.timer.start()

    def set_message(self, source):
        self.message_source = source
        self.retranslate()

    def retranslate(self):
        self.message.setText(tr(self.message_source))

    def stop(self):
        self.timer.stop()
        self.hide()


class FolderDialog(QFileDialog):
    def __init__(self, parent, image_filter):
        super().__init__(parent)
        self.setOption(QFileDialog.Option.DontUseNativeDialog)
        self.setObjectName("folderImport")
        self.setWindowTitle(tr("Importar pasta"))
        self.setFileMode(QFileDialog.FileMode.Directory)
        self.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
        self.setOption(QFileDialog.Option.ShowDirsOnly, False)
        self.setFilter(QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot)
        self.setNameFilter(tr(image_filter))
        for key, label in (
            (QFileDialog.DialogLabel.LookIn, "Local"),
            (QFileDialog.DialogLabel.FileName, "Pasta"),
            (QFileDialog.DialogLabel.FileType, "Arquivos visíveis"),
            (QFileDialog.DialogLabel.Accept, "Selecionar pasta"),
            (QFileDialog.DialogLabel.Reject, "Cancelar"),
        ):
            self.setLabelText(key, tr(label))
        instruction = QLabel(tr("Navegue até a pasta e clique em Selecionar pasta. A importação inclui "
                                "as imagens compatíveis do primeiro nível."), objectName="hint", wordWrap=True)
        layout = self.layout()
        if isinstance(layout, QGridLayout):
            layout.addWidget(instruction, layout.rowCount(), 0, 1, layout.columnCount())
        for name, symbol, caption in (
            ("backButton", "left", "Voltar"),
            ("forwardButton", "right", "Avançar"),
            ("toParentButton", "up", "Subir um nível"),
            ("newFolderButton", "plus", "Nova pasta"),
        ):
            button = self.findChild(QToolButton, name)
            if button is None:
                continue
            icon = QIcon()
            for mode, suffix in ((QIcon.Mode.Normal, ""), (QIcon.Mode.Disabled, "-disabled")):
                icon.addPixmap(QPixmap(str(ASSET_ROOT / "controls" / f"{symbol}{suffix}.png")), mode)
            button.setIcon(icon)
            button.setToolTip(tr(caption))
        self.resize(720, 460)
