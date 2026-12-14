"""Optional component installation dialog."""
from threading import Event

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QDialog, QLabel, QProgressBar, QPushButton, QVBoxLayout

from .components import SIZES, ComponentStore, catalog
from .engine import Cancelled
from .i18n import tr

DOWNLOAD_LABEL = "Baixar componentes"
BACKGROUND_NEEDED = "Instale Remoção de fundo em Baixar componentes."
OPTIONS = {
    "upscale": ("Ampliação por IA", "GitHub · Real-ESRGAN"),
    "background": ("Remoção de fundo", "PyPI, GitHub e NuGet"),
}


class InstallThread(QThread):
    progress = Signal(object, object, str)
    result = Signal(bool, str)

    def __init__(self, store, kind, parent):
        super().__init__(parent)
        self.store = store
        self.kind = kind
        self.cancel = Event()

    def run(self):
        try:
            self.store.install(self.kind, self.cancel, self.progress.emit)
        except Cancelled:
            self.result.emit(False, tr("Instalação cancelada."))
        except Exception as error:
            if self.cancel.is_set():
                self.result.emit(False, tr("Instalação cancelada."))
            else:
                self.result.emit(False, tr("Falha na instalação (%1).", type(error).__name__))
        else:
            self.result.emit(True, tr("Instalação concluída."))


class ComponentDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr(DOWNLOAD_LABEL))
        self.store = ComponentStore(parent.root)
        self.worker = None
        self.changed = False
        self.buttons = {}
        self.details = {}
        layout = QVBoxLayout(self)
        for kind, (label, origin) in OPTIONS.items():
            button = QPushButton(tr(label))
            button.setObjectName("primary")
            button.clicked.connect(lambda checked=False, key=kind: self.begin(key))
            self.buttons[kind] = button
            self.details[kind] = QLabel()
            layout.addWidget(button)
            layout.addWidget(self.details[kind])
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.cancel_button = QPushButton(tr("Cancelar instalação"))
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_installation)
        self.close_button = QPushButton(tr("Fechar"))
        self.close_button.clicked.connect(self.reject)
        for item in (self.status, self.bar, self.cancel_button, self.close_button):
            layout.addWidget(item)
        self.refresh()
        if catalog() is None:
            self.status.setText(tr("Downloads disponíveis somente na homologação interna."))

    def refresh(self):
        allowed = catalog() is not None
        for kind, (_, origin) in OPTIONS.items():
            state = "Instalado" if self.store.active(kind) else "Disponível" if allowed else "Indisponível"
            self.details[kind].setText(f"{tr(state)} · {SIZES[kind] / 1_000_000:.1f} MB · {tr(origin)}")
            self.buttons[kind].setEnabled(allowed and self.worker is None)
        self.close_button.setEnabled(self.worker is None)

    def begin(self, kind):
        if self.worker is not None or catalog() is None:
            return
        self.worker = InstallThread(self.store, kind, self)
        self.worker.progress.connect(self.update_progress)
        self.worker.result.connect(self.show_result)
        self.worker.finished.connect(self.finish)
        self.bar.setValue(0)
        self.status.setText(tr("Preparando download…"))
        self.cancel_button.setEnabled(True)
        self.refresh()
        self.worker.start()

    def update_progress(self, done, total, name):
        self.bar.setValue(min(1000, done * 1000 // total))
        self.status.setText(tr(name))

    def show_result(self, ok, message):
        self.changed |= ok
        self.status.setText(message)

    def finish(self):
        self.worker.deleteLater()
        self.worker = None
        self.cancel_button.setEnabled(False)
        self.refresh()

    def cancel_installation(self):
        if self.worker is not None:
            self.worker.cancel.set()
            self.cancel_button.setEnabled(False)
            self.status.setText(tr("Cancelando…"))

    def reject(self):
        if self.worker is not None:
            self.cancel_installation()
            return
        super().reject()

