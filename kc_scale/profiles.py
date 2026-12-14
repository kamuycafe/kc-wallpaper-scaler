from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QDialog, QFileDialog, QGridLayout, QInputDialog,
                              QListWidget, QListWidgetItem, QMessageBox, QPushButton,
                              QVBoxLayout)
from .canvas import pixmap
from .i18n import tr
from .imaging import Stamp


class ProfilesDialog(QDialog):
    def __init__(self, parent, settings, index, filters):
        super().__init__(parent)
        self.settings, self.filters = settings, filters
        self.index = index
        self.edit_requested = False
        self.setWindowTitle(tr("Perfis de carimbo"))
        self.resize(465, 340)
        layout = QVBoxLayout(self)
        self.items = QListWidget()
        self.items.setIconSize(QSize(48, 48))
        self.items.currentRowChanged.connect(self.selection)
        self.items.itemDoubleClicked.connect(lambda _: self.edit())
        layout.addWidget(self.items)
        grid = QGridLayout()
        layout.addLayout(grid)
        self.profile_buttons = []
        for i, (label, action) in enumerate((
            ("Criar perfil…", self.create), ("Editar parâmetros", self.edit),
            ("Renomear…", self.rename), ("Duplicar", self.duplicate),
            ("Substituir logotipo…", self.replace_logo), ("Excluir…", self.delete),
            ("Fechar", self.accept),
        )):
            button = QPushButton(tr(label))
            button.clicked.connect(action)
            grid.addWidget(button, i // 3, i % 3)
            if i in range(1, 6):
                self.profile_buttons.append(button)
        self.refresh(index)

    def selection(self, row):
        self.index = row
        for button in getattr(self, "profile_buttons", ()):
            button.setEnabled(row >= 0)

    def refresh(self, index):
        self.items.clear()
        for stamp in self.settings.profiles:
            item = QListWidgetItem(stamp.name)
            try:
                item.setIcon(QIcon(pixmap(self.settings.logo(stamp), 48)))
            except (OSError, ValueError):
                item.setToolTip(tr("Logotipo indisponível"))
            self.items.addItem(item)
        self.items.setCurrentRow(index)
        self.selection(self.items.currentRow())

    def write(self, profiles, index):
        previous = self.settings.profiles
        self.settings.profiles = profiles
        try:
            self.settings.save()
        except OSError as error:
            self.settings.profiles = previous
            QMessageBox.warning(self, tr("Falha ao salvar o perfil"), str(error))
            return
        self.refresh(index)

    def select_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Selecionar logotipo"), "", self.filters)
        if path:
            try:
                return path, self.settings.add_logo(path)
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, tr("Falha ao importar o logotipo"), str(error))
        return "", ""

    def create(self):
        path, logo = self.select_logo()
        if logo:
            profiles = self.settings.profiles
            self.write([*profiles, Stamp(Path(path).stem, logo)], len(profiles))

    def edit(self):
        if self.index >= 0:
            self.edit_requested = True
            self.accept()

    def rename(self):
        profile = self.settings.profiles[self.index]
        name, ok = QInputDialog.getText(self, tr("Renomear perfil"), tr("Nome"), text=profile.name)
        if ok and name.strip():
            self.update_profile(replace(profile, name=name.strip()))

    def duplicate(self):
        profiles = self.settings.profiles
        profile = profiles[self.index]
        self.write([*profiles, replace(profile, name=f"{profile.name} ({tr('cópia')})")], len(profiles))

    def replace_logo(self):
        _, logo = self.select_logo()
        if logo:
            self.update_profile(replace(self.settings.profiles[self.index], logo=logo))

    def update_profile(self, profile):
        profiles = list(self.settings.profiles)
        profiles[self.index] = profile
        self.write(profiles, self.index)

    def delete(self):
        profile = self.settings.profiles[self.index]
        answer = QMessageBox.question(self, tr("Excluir perfil"),
                                      tr("Excluir o perfil «{}»?").format(profile.name),
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            profiles = list(self.settings.profiles)
            del profiles[self.index]
            self.write(profiles, min(self.index, len(profiles) - 1))
