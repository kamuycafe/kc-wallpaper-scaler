from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QCheckBox, QLabel, QPushButton
from .i18n import tr
from .engine import MODELS
from .component_dialog import DOWNLOAD_LABEL


def startup_notice(window):
    settings = window.settings
    if settings.data.get("hide_component_notice"):
        return
    engine = window.engine()
    if (window.segmenter.installed() and engine.path.is_file()
            and all(engine.supports(model, scale) for model in MODELS.values()
                    for scale in ((2, 3, 4) if model == MODELS["AnimeVideoV3"] else (4,)))):
        return
    dialog = QDialog(window)
    dialog.setWindowIcon(window.windowIcon())
    dialog.setWindowTitle(tr("Componentes de IA não instalados"))
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(22, 20, 22, 18)
    layout.setSpacing(14)
    for text in (tr("Instale os componentes para habilitar a ampliação por IA e a remoção de fundo."),
                 tr("As demais ferramentas funcionam normalmente sem eles.")):
        label = QLabel(text)
        label.setWordWrap(True)
        label.setMinimumWidth(390)
        layout.addWidget(label)
    hide = QCheckBox(tr("Não mostrar este aviso novamente"))
    layout.addWidget(hide)
    actions = QHBoxLayout()
    actions.addStretch()
    later = QPushButton(tr("Agora não"))
    later.clicked.connect(dialog.reject)
    later.setDefault(True)
    download = QPushButton(tr(DOWNLOAD_LABEL))
    download.setObjectName("primary")
    download.clicked.connect(dialog.accept)
    actions.addWidget(later)
    actions.addWidget(download)
    layout.addLayout(actions)
    open_manager = dialog.exec()
    if hide.isChecked():
        settings.data["hide_component_notice"] = True
        settings.save()
    dialog.deleteLater()
    if open_manager:
        window.show_components()
