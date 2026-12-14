from dataclasses import dataclass, replace
import logging
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic
from uuid import uuid4

from PySide6.QtCore import QLocale, QSize, QTimer, Qt, Signal, QSignalBlocker
from PySide6.QtGui import QColor, QIcon, QPixmap, QKeySequence, QAction, QActionGroup
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QFileDialog, QFormLayout, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QApplication, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSlider, QSpinBox,
    QDoubleSpinBox, QSplitter, QTabWidget, QVBoxLayout, QWidget, QDialog, QTextBrowser, QMenu, QAbstractItemView, QAbstractSpinBox,
)

from .background import Segmenter, compose_background
from .canvas import Canvas, pixmap
from .engine import Engine, MODELS, find_engine, probe_devices, resolve_device
from .controls import RatioGrid
from .contribution import ContributionDialog
from .component_dialog import ComponentDialog, DOWNLOAD_LABEL, BACKGROUND_NEEDED
from .components import ComponentStore
from .profiles import ProfilesDialog
from .theme import CONTRAST, MenuStyle
from .i18n import LANGUAGES, capture_text, detect_language, install_translations, source_text, tr
from .importing import ImportWorker
from .import_ui import FolderDialog, ImportActivity
from .help_text import credits, manual
from .imaging import LANCZOS, Stamp, apply_stamp, frame_image, normalized_box, open_image
from .settings import Settings
from .worker import ExactCropTooLarge, Job, Options, Worker, output_geometry

RATIOS = ("Original", "Livre", "1:1", "16:9", "21:9", "16:10", "4:3", "3:2", "3:1",
          "9:16", "9:20", "4:5", "3:4", "2:3", "32:9", "Personalizada")
RATIO_HINTS = {"Original": "Proporção da imagem de origem", "Livre": "Sem bloqueio de proporção",
               "1:1": "Quadrado", "16:9": "Wallpaper convencional", "21:9": "Wallpaper ultrawide",
               "32:9": "Wallpaper super ultrawide", "9:16": "Stories e vídeos verticais",
               "4:5": "Publicações verticais", "3:2": "Fotografia",
               "9:20": "Wallpaper de celular", "3:1": "Banner panorâmico",
               "Personalizada": "Informe uma proporção em largura e altura"}
FILTER = "Imagens (*.png *.jpg *.jpeg *.webp)"
STYLE = """
QWidget { background: #101722; color: #E4EDF7; font-size: 13px; }
QTabWidget::pane, QListWidget, QScrollArea { border: 1px solid #253B55; }
QListWidget, QTabWidget::pane { background: #192638; }
QListWidget::item { padding: 6px; }
QListWidget::item:selected { background: #3478C6; }
QLabel#title { font-size: 21px; font-weight: 700; }
QLabel#hint { color: #A9C8E6; }
QLabel#warning { color: #FFD58A; }
QTabBar::tab { background: #192638; padding: 7px 8px; }
QTabBar::tab:selected { background: #253B55; border-bottom: 2px solid #65B5FF; }
QPushButton, QSpinBox, QDoubleSpinBox, QLineEdit, QComboBox { background: #253B55;
  border: 1px solid #355572; padding: 4px 6px; border-radius: 4px; min-height: 19px; }
QPushButton:hover, QComboBox:hover { border-color: #65B5FF; }
QPushButton:checked, QPushButton#primary { background: #3478C6; }
QWidget:disabled { color: #8E9BAA; }
QProgressBar { border: 1px solid #253B55; border-radius: 4px; text-align: center; }
QProgressBar::chunk { background: #3478C6; }
""" + CONTRAST


@dataclass
class Entry:
    source: Path
    size: tuple
    token: str
    signature: tuple
    crops: dict
    icon: QIcon


def combo(values):
    control = QComboBox()
    for label, data in values:
        control.addItem(tr(label), data)
    return control


def spin(low, high, value, decimal=False):
    control = QDoubleSpinBox() if decimal else QSpinBox()
    control.setRange(low, high)
    control.setValue(value)
    return control


class Window(QMainWindow):
    devices_found = Signal(object, object)
    def __init__(self, root, *, language=None):
        super().__init__()
        self.root = root
        self.devices = {}
        self.probe_pending = False
        self.probe_token = 0
        self.devices_found.connect(self.finish_probe)
        self.settings = Settings(root / "data")
        preferred = language or self.settings.data.get("language")
        self.language = preferred if preferred in LANGUAGES else detect_language()
        self.status_message = None
        self.device_unavailable = False
        self.item_status = {}
        self.temp = TemporaryDirectory(prefix="kc-scale-session-")
        self.entries, self.cache = [], {}
        self.tab_pages = {}
        self.background_preview = None
        self.background_compare = False
        self.contribution_dialog = None
        self.component_store = ComponentStore(root)
        self.refresh_segmenter()
        self.worker = None
        self.import_worker = None
        self.close_after_import = False
        self.preview_key = None
        self.active_entry_token = None
        self.updating_profile = False
        self.logo_key = None
        self.logo_image = None
        self.preview_timer = QTimer(self, interval=100, singleShot=True)
        self.preview_timer.timeout.connect(self.render_preview)
        self.setWindowTitle("KC Wallpaper Scaler")
        self.setAcceptDrops(True)
        self.resize(1310, 790)
        self.setMinimumSize(850, 650)
        with source_text():
            self.build()
            self.build_menus()
        self.translatable_text = capture_text(self)
        install_translations(QApplication.instance(), self.root, self.language)
        self.retranslate_static()
        self.restore()
        self.render_status()
        self.refresh()
        self.detect_devices()

    def button(self, label, action, primary=False):
        button = QPushButton(tr(label))
        button.clicked.connect(action)
        if primary:
            button.setObjectName("primary")
        return button

    def refresh_segmenter(self):
        path = self.component_store.active("background") or self.root / "components/background"
        self.segmenter = Segmenter(path, Path(self.temp.name) / "masks")

    def show_components(self):
        previous = find_engine(self.root)
        dialog = ComponentDialog(self)
        dialog.exec()
        if dialog.changed:
            self.refresh_segmenter()
            if Path(self.engine_path.text()) == previous:
                self.engine_path.setText(str(find_engine(self.root)))
            self.refresh()
        dialog.deleteLater()

    def build(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 6, 16, 10)
        title = QLabel("KC Wallpaper Scaler", objectName="title")
        header = QHBoxLayout()
        official = self.root / "assets" / "V2.png"
        if official.is_file():
            icon = QLabel()
            icon.setPixmap(QPixmap(str(official)).scaledToHeight(26, Qt.TransformationMode.SmoothTransformation))
            header.addWidget(icon)
            self.setWindowIcon(QIcon(str(official)))
        header.addWidget(title)
        header.addStretch()
        self.contribution_button = QPushButton()
        contribution_icon = Path(__file__).resolve().parents[1] / "assets/controls/contribution.svg"
        self.contribution_button.setIcon(QIcon(str(contribution_icon)))
        self.contribution_button.setIconSize(QSize(26, 26))
        self.contribution_button.clicked.connect(self.show_contribution)
        self.contribution_button.setObjectName("contributionEntry")
        header.addWidget(self.button(DOWNLOAD_LABEL, self.show_components))
        header.addWidget(self.contribution_button)
        self.device = QLabel(objectName="hint")
        self.statusBar().addPermanentWidget(self.device)
        layout.addLayout(header)

        splitter = QSplitter()
        layout.addWidget(splitter, 1)
        queue_panel = QWidget()
        left = QVBoxLayout(queue_panel)
        left.setContentsMargins(0, 0, 6, 0)
        actions = QHBoxLayout()
        self.import_button = self.button("Abrir imagens", self.select_images, True)
        self.remove_button = self.button("Remover", self.remove)
        actions.addWidget(self.import_button)
        actions.addWidget(self.remove_button)
        left.addLayout(actions)
        selection_bar = QHBoxLayout()
        self.select_all = QCheckBox(tr("Selecionar todas"))
        self.select_all.setTristate(True)
        self.select_all.clicked.connect(self.toggle_select_all)
        self.selection_count = QLabel(objectName="hint", wordWrap=True)
        selection_bar.addWidget(self.select_all)
        selection_bar.addStretch()
        selection_bar.addWidget(self.selection_count)
        left.addLayout(selection_bar)
        self.import_activity = ImportActivity()
        left.addWidget(self.import_activity)
        self.queue = QListWidget()
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.queue.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.queue.setIconSize(QSize(52, 52))
        self.queue.currentRowChanged.connect(self.selection)
        self.queue.itemSelectionChanged.connect(self.selection)
        left.addWidget(self.queue)
        queue_panel.setMinimumWidth(210)
        splitter.addWidget(queue_panel)

        center = QWidget()
        middle = QVBoxLayout(center)
        middle.setContentsMargins(4, 0, 4, 0)
        tools = QHBoxLayout()
        self.mode = combo((("Recorte", "crop"), ("Comparar antes/depois", "compare"),
                           ("Prévia final", "final")))
        self.mode.currentIndexChanged.connect(self.refresh)
        tools.addWidget(self.mode)
        tools.addStretch()
        self.zoom_label = QLabel("100%")
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(100, 500)
        self.zoom.setMaximumWidth(122)
        self.zoom.valueChanged.connect(self.change_zoom)
        tools.addWidget(QLabel(tr("Zoom")))
        tools.addWidget(self.zoom)
        tools.addWidget(self.zoom_label)
        middle.addLayout(tools)
        self.canvas = Canvas()
        self.canvas.wheel_zoom.connect(self.zoom_by_wheel)
        self.canvas.setToolTip(tr("Use o botão direito ou o botão do meio para mover a imagem com zoom."))
        self.canvas.changed.connect(self.crop_changed)
        middle.addWidget(self.canvas, 1)
        self.dimensions = QLabel(objectName="hint", wordWrap=True)
        self.warning = QLabel(objectName="warning")
        self.warning.setWordWrap(True)
        middle.addWidget(self.dimensions)
        middle.addWidget(self.warning)
        splitter.addWidget(center)

        self.tabs = QTabWidget()
        self.tabs.setMinimumWidth(335)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([245, 680, 365])
        self.build_upscale()
        self.build_crop()
        self.build_background()
        self.build_stamp()
        self.build_export()
        self.tabs.currentChanged.connect(self.follow_edit_tab)

        bottom = QHBoxLayout()
        self.individual = QProgressBar()
        self.total = QProgressBar()
        self.individual.setValue(0)
        self.total.setValue(0)
        self.individual.setFormat(tr("Imagem · %p%"))
        self.total.setFormat(tr("Total · %p%"))
        self.cancel_button = self.button("Cancelar", self.cancel)
        self.cancel_button.setEnabled(False)
        self.batch = self.button("Exportar seleção", lambda: self.start("final", True))
        self.batch.setObjectName("exportSelection")
        self.batch.setToolTip(tr("Exporta apenas as imagens selecionadas. Use Ctrl+A para selecionar a fila inteira."))
        self.remove_button.setToolTip(tr("Remove da fila os itens selecionados."))
        bottom.addWidget(self.individual, 1)
        bottom.addWidget(self.total, 1)
        bottom.addWidget(self.cancel_button)
        bottom.addWidget(self.batch)
        layout.addLayout(bottom)
        self.show_status("Pronto")

    def follow_edit_tab(self, index):
        page = self.tabs.widget(index)
        if page is self.tab_pages["Recorte"]:
            self.mode.setCurrentIndex(0)
        elif page is self.tab_pages["Fundo"]:
            self.refresh_background()
        elif page is self.tab_pages["Carimbo"]:
            self.auto_stamp_preview()

    def tab(self, title):
        panel = QWidget()
        form = QFormLayout(panel)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(panel)
        self.tab_pages[title] = scroll
        self.tabs.addTab(scroll, tr(title))
        return form

    def build_upscale(self):
        form = self.tab("Upscale")
        self.factor = combo([("Pular", 1), *((f"{factor}×", factor) for factor in (2, 4, 6, 8))])
        self.model = combo(MODELS.items())
        self.engine_path = QLineEdit(self)
        self.engine_path.setReadOnly(True)
        self.engine_path.hide()
        self.tile = combo((("Automático", 0), *((str(n), n) for n in (32, 64, 96, 128, 192, 256, 512))))
        self.tile.setParent(self)
        self.tile.hide()
        form.addRow(tr("Ampliação"), self.factor)
        form.addRow(tr("Modelo de IA"), self.model)
        generate = self.button("Gerar imagem", lambda: self.start("preview"), True)
        generate.setToolTip(tr("Guarda o resultado para comparar, recortar, carimbar e exportar."))
        form.addRow(generate)
        self.factor.currentIndexChanged.connect(self.refresh)
        self.model.currentIndexChanged.connect(self.refresh)
        self.engine_path.textChanged.connect(self.engine_changed)
        self.tile.currentIndexChanged.connect(self.save_preferences)

    def build_crop(self):
        form = self.tab("Recorte")
        self.crop_enabled = QCheckBox(tr("Ativar recorte"))
        self.crop_mode = combo((("Recorte exato", "exact"), ("Recorte proporcional", "proportional")))
        self.crop_mode.setToolTip(tr("No modo exato, arraste o quadro fixo. Use o modo proporcional para redimensionar com as alças."))
        self.ratio = RatioGrid(RATIOS, RATIO_HINTS)
        self.rw, self.rh = spin(1, 10000, 16), spin(1, 10000, 9)
        self.resolution = combo((("Original", 0), ("1080p", 1080), ("2K", 1440), ("4K", 2160),
                                 ("Personalizada em pixels", "custom")))
        self.ow, self.oh = spin(1, 30000, 3840), spin(1, 30000, 2160)
        form.addRow(self.crop_enabled)
        form.addRow(tr("Modo de recorte"), self.crop_mode)
        form.addRow(self.ratio)
        form.addRow(tr("Largura da proporção"), self.rw)
        form.addRow(tr("Altura da proporção"), self.rh)
        form.addRow(tr("Resolução"), self.resolution)
        form.addRow(tr("Largura (px)"), self.ow)
        form.addRow(tr("Altura (px)"), self.oh)
        form.addRow(self.button("Centralizar recorte", self.reset_crop))
        self.crop_form = form
        self.crop_enabled.toggled.connect(self.refresh_crop)
        self.crop_mode.currentIndexChanged.connect(self.refresh_crop)
        self.ratio.currentIndexChanged.connect(self.choose_crop)
        self.resolution.currentIndexChanged.connect(self.refresh_crop)
        for control in (self.rw, self.rh, self.ow, self.oh):
            control.valueChanged.connect(self.refresh_crop)

    def build_background(self):
        form = self.tab("Fundo")
        self.background_form = form
        self.background_mode = combo((("Preservar fundo original", "original"), ("Remover fundo", "remove"),
                                      ("Substituir por cor sólida", "solid")))
        self.background_color = QLineEdit("#FFFFFF")
        self.background_color.setMaxLength(7)
        self.background_color.setToolTip(tr("Código hexadecimal no formato #RRGGBB."))
        self.solid_row = QWidget()
        line = QHBoxLayout(self.solid_row)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(self.background_color, 1)
        line.addWidget(self.button("Branco", lambda: self.set_background_color("#FFFFFF")))
        line.addWidget(self.button("Preto", lambda: self.set_background_color("#000000")))
        self.background_picker = self.button("Selecionar cor…", self.pick_background_color)
        self.background_apply = self.button("Aplicar fundo", self.apply_background, True)
        self.background_status = QLabel(wordWrap=True, objectName="hint")
        form.addRow(tr("Modo"), self.background_mode)
        form.addRow(tr("Cor"), self.solid_row)
        form.addRow(self.background_picker)
        form.addRow(self.background_apply)
        form.addRow(self.button("Restaurar fundo original", self.restore_background))
        form.addRow(self.background_status)
        self.background_mode.currentIndexChanged.connect(self.background_changed)
        self.background_color.textEdited.connect(self.background_color_edited)
        self.background_color.editingFinished.connect(self.finish_background_color)

    def background_hex(self):
        value = self.background_color.text().strip().upper()
        return value if len(value) == 7 and value.startswith("#") and QColor(value).isValid() else None

    def set_background_color(self, value):
        self.background_color.setText(value.upper())
        self.background_changed()

    def pick_background_color(self):
        result = QColorDialog.getColor(QColor(self.background_hex() or "#FFFFFF"), self, tr("Cor do fundo"),
                                      QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if result.isValid():
            self.set_background_color(result.name())

    def background_color_edited(self):
        if self.background_hex():
            self.background_changed()

    def finish_background_color(self):
        self.background_color.setText(self.background_hex() or self.settings.data.get("background_color", "#FFFFFF"))
        self.background_changed()

    def background_changed(self, *_):
        if getattr(self, "restoring", False):
            return
        if self.background_mode.currentData() == "original" and self.background_compare:
            self.background_compare = False
            self.mode.setCurrentIndex(2)
        self.save_preferences()
        self.refresh()

    def refresh_background(self):
        mode = self.background_mode.currentData()
        solid = mode == "solid"
        self.background_form.setRowVisible(self.solid_row, solid)
        self.background_form.setRowVisible(self.background_picker, solid)
        installed = self.segmenter.installed()
        self.background_apply.setEnabled(mode != "original" and installed and self.selected() is not None)
        if self.worker and self.worker.options.action == "background":
            text = "Processando fundo…"
        elif mode == "original":
            text = "O fundo e a transparência originais serão preservados."
        elif not installed:
            text = BACKGROUND_NEEDED
        elif self.current_background_preview(self.selected()):
            text = "Prévia pronta. Arraste o divisor para comparar."
        else:
            text = "U²-NetP · DirectML ou CPU local. Aplique o fundo para comparar antes e depois."
        self.background_status.setText(tr(text))

    def restore_background(self):
        self.background_mode.setCurrentIndex(self.background_mode.findData("original"))
        self.background_compare = False
        self.mode.setCurrentIndex(2)
        self.refresh()

    def apply_background(self):
        self.start("background")

    def background_key(self, entry):
        ratio, resolution, pixels = self.settings_geometry()
        crop = entry.crops.get(self.crop_key(ratio)) if self.crop_active() else None
        return self.job_key(entry), ratio, resolution, pixels, crop, self.exact_crop()

    def current_background_preview(self, entry):
        if (entry is not None and self.background_preview and
                self.background_preview[0] == self.background_key(entry)):
            return self.background_preview[1:]
        return None

    def background_ready(self, job, before, cutout):
        self.background_preview = job.background_key, before, cutout
        self.background_compare = True

    def build_stamp(self):
        form = self.tab("Carimbo")
        self.profile = QComboBox()
        self.profile.currentIndexChanged.connect(self.load_profile)
        form.addRow(tr("Perfil"), self.profile)
        form.addRow(self.button("Gerenciar perfis…", self.manage_profiles))
        self.stamp_enabled = QCheckBox(tr("Ativar carimbo"))
        self.stamp_name = QLineEdit()
        self.stamp_color = QLineEdit()
        self.stamp_color.setMaxLength(7)
        self.stamp_size = spin(1, 100, 20, True)
        self.opacity = spin(0, 100, 100)
        self.margin = spin(0, 49, 3, True)
        self.border = spin(0, 15, 0, True)
        form.addRow(self.stamp_enabled)
        form.addRow(tr("Nome"), self.stamp_name)
        grid = QGridLayout()
        self.positions = []
        for index, arrow in enumerate("↖↑↗←•→↙↓↘"):
            button = self.button(arrow, lambda _checked=False, i=index: self.position(i))
            button.setCheckable(True)
            grid.addWidget(button, index // 3, index % 3)
            self.positions.append(button)
        form.addRow(tr("Posição"), grid)
        form.addRow(tr("Tamanho (%)"), self.percent_control(self.stamp_size, 0))
        form.addRow(tr("Opacidade (%)"), self.percent_control(self.opacity, 0))
        form.addRow(tr("Margem (%)"), self.percent_control(self.margin, 1))
        form.addRow(tr("Contorno (%)"), self.percent_control(self.border, 1))
        form.addRow(tr("Cor hexadecimal"), self.stamp_color)
        palette = QHBoxLayout()
        for color in ("#FFFFFF", "#000000", "#65B5FF", "#3478C6"):
            button = self.button(" ", lambda _checked=False, value=color: self.set_color(value))
            button.setAccessibleName(color)
            button.setStyleSheet(f"background:{color}")
            palette.addWidget(button)
        form.addRow(palette)
        form.addRow(self.button("Selecionar cor…", self.color_dialog))
        self.stamp_enabled.toggled.connect(self.save_profile)
        self.stamp_name.editingFinished.connect(self.save_profile)
        self.stamp_color.editingFinished.connect(self.save_profile)
        self.stamp_color.textEdited.connect(lambda _: self.auto_stamp_preview())
        for control in (self.stamp_size, self.opacity, self.margin, self.border):
            control.valueChanged.connect(self.save_profile)
        self.profile.addItem(tr("Sem carimbo"))
        for stamp in self.settings.profiles:
            self.profile.addItem(stamp.name)

    def build_export(self):
        form = self.tab("Exportação")
        self.format = combo(((fmt, fmt) for fmt in ("PNG", "WebP", "JPEG")))
        self.quality = spin(1, 100, 94)
        self.folder = QLineEdit()
        self.folder.setReadOnly(True)
        form.addRow(tr("Formato"), self.format)
        form.addRow(tr("Qualidade"), self.quality)
        form.addRow(tr("Destino"), self.folder)
        self.destination_button = self.button("Selecionar pasta…", self.select_folder)
        form.addRow(self.destination_button)
        form.addRow(self.button("Exportar imagem final", lambda: self.start("final"), True))
        form.addRow(self.button("Exportar apenas ampliação", lambda: self.start("upscale")))
        self.format.currentIndexChanged.connect(self.save_preferences)
        self.export_form = form
        self.format.currentIndexChanged.connect(self.refresh_quality)
        self.quality.valueChanged.connect(self.save_preferences)
        self.folder.textChanged.connect(self.save_preferences)
        self.folder.textChanged.connect(self.folder.setToolTip)

    def refresh_quality(self, *_):
        self.export_form.setRowVisible(self.quality, self.format.currentData() != "PNG")

    def restore(self):
        self.restoring = True
        data = self.settings.data
        for field, control in (("format", self.format), ("tile", self.tile)):
            control.setCurrentIndex(max(0, control.findData(data.get(field))))
        self.quality.setValue(data.get("quality", 94))
        self.refresh_quality()
        self.background_mode.setCurrentIndex(max(0, self.background_mode.findData(data.get("background_mode"))))
        self.background_color.setText(data.get("background_color", "#FFFFFF"))
        self.gpu_index = data.get("gpu", -1)
        self.gpu_name = data.get("gpu_name", "")
        self.folder.setText(data.get("folder", ""))
        stored_engine = data.get("engine")
        engine = self.root / stored_engine if stored_engine else find_engine(self.root)
        if engine == self.root / "engine/realesrgan-ncnn-vulkan.exe":
            engine = find_engine(self.root)
        self.engine_path.setText(str(engine))
        self.profile.setCurrentIndex(min(data.get("profile", 0), self.profile.count() - 1))
        self.load_profile()
        self.restoring = False
    def save_preferences(self, *_):
        if getattr(self, "restoring", False):
            return
        engine = Path(self.engine_path.text())
        stored_engine = engine.relative_to(self.root) if engine.is_relative_to(self.root) else engine
        if engine == find_engine(self.root) and engine.is_relative_to(self.component_store.root):
            stored_engine = Path("engine/realesrgan-ncnn-vulkan.exe")
        self.settings.data.update(format=self.format.currentData(), tile=self.tile.currentData(),
                                  gpu=self.gpu_index, gpu_name=self.gpu_name, quality=self.quality.value(), folder=self.folder.text(),
                                  engine=str(stored_engine), profile=self.profile.currentIndex())
        self.settings.data["background_mode"] = self.background_mode.currentData()
        if self.background_hex():
            self.settings.data["background_color"] = self.background_hex()
        self.settings.save()

    def engine(self):
        return Engine(Path(self.engine_path.text()), self.tile.currentData(), self.gpu_index)

    def select_engine(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Selecionar motor"), self.engine_path.text(), tr("Executável (*.exe)"))
        if path:
            self.engine_path.setText(path)
            self.save_preferences()

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("Pasta de destino"), self.folder.text(),
                                                  QFileDialog.Option.ShowDirsOnly)
        if folder:
            self.folder.setText(folder)
        return bool(folder)

    def open_export_settings(self):
        self.tabs.setCurrentWidget(self.tab_pages["Exportação"])
        QTimer.singleShot(0, self.destination_button.setFocus)
        self.show_status("Ajuste o formato ou selecione a pasta de destino.", timeout=7000)

    def choose_import_folder(self):
        dialog = FolderDialog(self, FILTER)
        try:
            if dialog.exec():
                return dialog.selectedFiles()[0]
            return ""
        finally:
            dialog.deleteLater()

    def busy(self):
        return self.worker is not None or self.import_worker is not None

    def import_folder(self):
        if not self.busy() and (folder := self.choose_import_folder()):
            self.begin_import(folder=Path(folder))

    def select_images(self):
        if not self.busy():
            paths, _ = QFileDialog.getOpenFileNames(self, tr("Abrir imagens"), "", tr(FILTER))
            self.import_images(paths)

    def dragEnterEvent(self, event):
        if not self.busy() and event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if not self.busy():
            self.import_images([url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()])
            event.acceptProposedAction()

    def import_images(self, paths):
        if paths:
            self.begin_import(paths=tuple(paths))

    def begin_import(self, *, paths=(), folder=None):
        if self.busy():
            return
        self.close_after_import = False
        self.import_worker = ImportWorker(
            (entry.source for entry in self.entries), self.selected() is None, paths=paths, folder=folder)
        self.import_worker.finished.connect(self.finish_import)
        self.import_activity.start()
        self.import_button.setEnabled(False)
        self.set_menus_busy(True)
        self.tabs.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.refresh_selection_controls()
        self.show_status("Importando imagens...")
        self.import_worker.start()

    def finish_import(self):
        worker = self.import_worker
        self.import_worker = None
        worker.deleteLater()
        self.import_activity.stop()
        self.import_button.setEnabled(True)
        self.set_menus_busy(False)
        self.tabs.setEnabled(True)
        self.cancel_button.setEnabled(False)
        if self.close_after_import:
            self.close()
            return
        if worker.cancel.is_set():
            self.refresh()
            self.show_status("Importação cancelada.", timeout=12000)
            return

        result = worker.result
        self.add_imported_images(result.images)
        if result.folder_error:
            self.show_details(tr("Falha ao ler a pasta"), result.folder_error, [])
            self.show_status("Falha ao ler a pasta.", timeout=12000)
            return
        if result.errors:
            self.show_details(tr("Falhas na importação"), tr("Confira as imagens que não entraram na fila."),
                              result.errors)
        if worker.folder is not None and not (result.images or result.duplicates or result.errors):
            if not result.ignored:
                self.show_status("A pasta está vazia ou contém apenas subpastas.", timeout=12000)
            else:
                self.show_status("A pasta não contém imagens PNG, JPEG ou WebP.  ·  Ignorados %1",
                                 result.ignored, timeout=12000)
        else:
            self.show_status("Importadas %1  ·  Duplicadas %2  ·  Ignorados %3  ·  Falhas %4",
                             len(result.images), result.duplicates, result.ignored, len(result.errors), timeout=12000)

    def add_imported_images(self, images):
        first = len(self.entries)
        self.queue.setUpdatesEnabled(False)
        try:
            with QSignalBlocker(self.queue):
                for image in images:
                    icon = QIcon(pixmap(image.thumbnail, 96))
                    entry = Entry(image.path, image.size, uuid4().hex, image.signature, {}, icon)
                    self.entries.append(entry)
                    item = QListWidgetItem(icon, self.queue_text(entry))
                    item.setToolTip(str(entry.source))
                    self.queue.addItem(item)
                if images and not self.queue.selectedIndexes():
                    self.queue.setCurrentRow(first)
        finally:
            self.queue.setUpdatesEnabled(True)
        self.selection()
        if images and images[0].preview is not None and self.selected() is self.entries[first]:
            self.set_preview_images((self.job_key(self.entries[first]), False), images[0].preview)
            self.render_preview()

    def selected_rows(self):
        return sorted(index.row() for index in self.queue.selectedIndexes())

    def selected(self):
        current = self.queue.currentItem()
        if current is not None and current.isSelected():
            return self.entries[self.queue.currentRow()]
        rows = self.selected_rows()
        return self.entries[rows[0]] if rows else None

    def toggle_select_all(self):
        if self.select_all.checkState() == Qt.CheckState.Unchecked:
            self.queue.clearSelection()
        else:
            self.queue.selectAll()

    def refresh_selection_controls(self):
        count = len(self.queue.selectedIndexes())
        total = self.queue.count()
        if not count:
            state = Qt.CheckState.Unchecked
        elif count == total:
            state = Qt.CheckState.Checked
        else:
            state = Qt.CheckState.PartiallyChecked
        with QSignalBlocker(self.select_all):
            self.select_all.setCheckState(state)
        self.select_all.setEnabled(bool(total) and self.import_worker is None)
        self.selection_count.setText(tr("%Ln de %1 selecionada(s)", total, n=count) if count else
                                     tr("Nenhuma selecionada · %1 na fila", total))
        self.remove_button.setEnabled(bool(count) and not self.busy())
        can_process = bool(count) and not self.busy()
        self.batch.setEnabled(can_process)
        self.batch_action.setEnabled(can_process)

    def remove(self):
        if self.busy():
            return
        rows = self.selected_rows()
        if not rows:
            return
        with QSignalBlocker(self.queue):
            for row in reversed(rows):
                entry = self.entries.pop(row)
                self.item_status.pop(entry.token, None)
                keys = [key for key in self.cache if key[0] == entry.token]
                self.queue.takeItem(row)
                for key in keys:
                    path = self.cache.pop(key)
                    try:
                        path.unlink(missing_ok=True)
                    except OSError:
                        logging.exception("Falha ao limpar ampliação temporária %s", path)
            if self.entries:
                self.queue.setCurrentRow(min(rows[0], len(self.entries) - 1))
        self.selection()

    def selection(self, *_):
        entry = self.selected()
        token = entry.token if entry is not None else None
        if token != self.active_entry_token:
            self.active_entry_token = token
            self.preview_key = None
            self.zoom.setValue(100)
            self.canvas.set_zoom(100)
        self.refresh()

    def zoom_by_wheel(self, delta):
        # A conventional wheel notch is 120 angle units.
        step = max(1, round(abs(delta) * self.zoom.pageStep() / 120))
        self.zoom.setValue(self.zoom.value() + (step if delta > 0 else -step))

    def change_zoom(self, value):
        self.zoom_label.setText(tr("%1%", value))
        self.canvas.set_zoom(value)

    def choose_crop(self, *_):
        self.mode.setCurrentIndex(0)
        with QSignalBlocker(self.crop_enabled):
            self.crop_enabled.setChecked(True)
        self.refresh_crop()

    def refresh_crop(self, *_):
        self.canvas.drag = None
        self.refresh()
        if self.canvas.mode == "crop":
            self.render_preview()

    def settings_geometry(self):
        resolution = self.resolution.currentData()
        pixels = self.ow.value(), self.oh.value()
        name = self.ratio.currentData()
        ratio = None
        if resolution == "custom":
            ratio = pixels[0] / pixels[1]
        elif self.crop_enabled.isChecked() and name not in ("Original", "Livre"):
            width, height = ((self.rw.value(), self.rh.value()) if name == "Personalizada"
                             else map(int, name.split(":")))
            ratio = width / height
        return ratio, resolution, pixels

    def crop_active(self):
        return self.crop_enabled.isChecked() or self.resolution.currentData() == "custom"

    def exact_crop(self):
        return self.crop_active() and self.crop_mode.currentData() == "exact"

    def crop_key(self, ratio):
        shape = ratio if ratio is not None else self.ratio.currentData()
        return self.crop_mode.currentData(), shape

    def geometry(self, entry, size):
        ratio, resolution, pixels = self.settings_geometry()
        normalized = entry.crops.get(self.crop_key(ratio)) if self.crop_active() else None
        return output_geometry(size, ratio, resolution, pixels, normalized, exact=self.exact_crop())

    def crop_changed(self, box):
        entry = self.selected()
        if entry:
            ratio, _, _ = self.settings_geometry()
            entry.crops[self.crop_key(ratio)] = box
            if self.exact_crop():
                available = self.available_size(entry)
                exact_box, _ = self.geometry(entry, available)
                self.canvas.crop = normalized_box(exact_box, available)
                entry.crops[self.crop_key(ratio)] = self.canvas.crop
            self.update_dimensions(entry)

    def reset_crop(self):
        entry = self.selected()
        if entry:
            ratio, _, _ = self.settings_geometry()
            entry.crops.pop(self.crop_key(ratio), None)
            self.refresh_crop()

    def update_source(self, entry):
        try:
            stat = entry.source.stat()
        except OSError:
            return
        signature = stat.st_size, stat.st_mtime_ns
        if signature != entry.signature:
            image = open_image(entry.source)
            entry.size = image.size
            entry.signature = signature
            entry.crops.clear()
            entry.icon = QIcon(pixmap(image, 96))
            item = self.queue.item(self.entries.index(entry))
            item.setIcon(entry.icon)
            item.setText(self.queue_text(entry))

    def job_key(self, entry):
        return (entry.token, entry.signature, self.engine_path.text(),
                self.model.currentData(), self.factor.currentData())

    def planned_size(self, entry):
        factor = self.factor.currentData()
        return tuple(axis * factor for axis in entry.size)

    def available_size(self, entry):
        path = self.cache.get(self.job_key(entry))
        return self.planned_size(entry) if path is not None and path.is_file() else entry.size

    def update_dimensions(self, entry):
        available = self.available_size(entry)
        display = tr("Imagem disponível %1 × %2 px", *available)
        try:
            box, size = self.geometry(entry, available)
            crop = round(box[2] - box[0]), round(box[3] - box[1])
            output_crop = crop
            if not self.exact_crop():
                planned_box, size = self.geometry(entry, self.planned_size(entry))
                output_crop = (round(planned_box[2] - planned_box[0]), round(planned_box[3] - planned_box[1]))
            self.dimensions.setText(tr("%1  ·  Recorte %2 × %3 px  ·  Saída %4 × %5 px",
                                       display, *crop, *size))
            enlarged = size[0] > output_crop[0] or size[1] > output_crop[1]
            self.warning.setText(tr("O recorte tem menos pixels que a saída solicitada.") if enlarged else "")
        except ExactCropTooLarge as error:
            width, height = error.requested
            self.dimensions.setText(tr("%1  ·  Recorte indisponível  ·  Saída solicitada %2 × %3 px",
                                       display, width, height))
            self.warning.setText(str(error))
        except ValueError as error:
            self.dimensions.setText(display)
            self.warning.setText(str(error))

    def refresh(self, *_):
        if not hasattr(self, "format"):
            return
        self.ratio.setEnabled(self.resolution.currentData() != "custom")
        self.ratio.setToolTip(tr("Na resolução personalizada, a largura e a altura definem a proporção.")
                              if not self.ratio.isEnabled() else "")
        custom_ratio = self.ratio.isEnabled() and self.ratio.currentData() == "Personalizada"
        self.canvas.fixed_crop = self.exact_crop()
        self.canvas.free_crop = (not self.canvas.fixed_crop and self.ratio.currentData() == "Livre"
                                 and self.resolution.currentData() != "custom")
        self.crop_form.setRowVisible(self.rw, custom_ratio)
        self.crop_form.setRowVisible(self.rh, custom_ratio)
        custom_pixels = self.resolution.currentData() == "custom"
        self.crop_form.setRowVisible(self.ow, custom_pixels)
        self.crop_form.setRowVisible(self.oh, custom_pixels)
        entry = self.selected()
        self.refresh_selection_controls()
        self.canvas.mode = self.mode.currentData()
        self.refresh_background()
        if entry:
            self.update_dimensions(entry)
        else:
            self.dimensions.clear()
            self.warning.clear()
        self.preview_timer.start()

    def set_preview_images(self, key, source, image=None):
        self.preview_key = key
        self.preview_image = source if image is None else image
        self.preview_pixmap = pixmap(self.preview_image, 3200)
        self.preview_before = self.preview_pixmap if image is None else pixmap(source, 3200)

    def render_preview(self):
        if self.import_worker is not None:
            return
        entry = self.selected()
        if entry is None:
            self.canvas.images()
            return
        try:
            self.update_source(entry)
            self.refresh_background()
            key = self.job_key(entry)
            path = self.cache.get(key)
            cached = path is not None and path.is_file()
            current_key = key, cached
            if current_key != self.preview_key:
                source = open_image(entry.source)
                source.thumbnail((3200, 3200))
                image = open_image(path) if cached else None
                if image is not None:
                    image.thumbnail((3200, 3200))
                self.set_preview_images(current_key, source, image)
            self.update_dimensions(entry)
            picture = self.preview_pixmap
            before, crop = None, None
            preview = self.current_background_preview(entry)
            background_mode = self.background_mode.currentData()
            color = self.background_hex() or self.settings.data.get("background_color", "#FFFFFF")
            if self.canvas.mode == "compare":
                if self.background_compare and background_mode != "original":
                    if preview:
                        before = pixmap(preview[0])
                        picture = pixmap(compose_background(preview[1], background_mode, color))
                        self.dimensions.setText(tr("Antes à esquerda · fundo aplicado à direita"))
                    else:
                        self.warning.setText(tr("Aplique o fundo para atualizar a comparação desta imagem."))
                elif cached:
                    before = self.preview_before
                    self.dimensions.setText(tr("Antes à esquerda · ampliada à direita"))
                else:
                    self.warning.setText(tr("Gere a prévia ampliada para usar o divisor."))
            elif self.canvas.mode == "final":
                image = self.preview_image
                size = self.available_size(entry) if self.exact_crop() else self.planned_size(entry)
                box, target = self.geometry(entry, size)
                normalized = normalized_box(box, size)
                preview_box = tuple(axis * value for axis, value in zip(image.size * 2, normalized))
                factor = min(1, 1200 / max(target))
                preview_size = tuple(max(1, round(axis * factor)) for axis in target)
                if preview and background_mode != "original":
                    framed = compose_background(preview[1].resize(preview_size, LANCZOS), background_mode, color)
                else:
                    framed = frame_image(image, preview_box, preview_size)
                    if background_mode != "original":
                        self.warning.setText(tr("Aplique o fundo para incluí-lo na prévia."))
                stamp = self.current_stamp()
                if stamp and stamp.enabled:
                    framed = apply_stamp(framed, stamp, self.profile_logo(stamp))
                picture = pixmap(framed)
            elif self.crop_active():
                size = self.available_size(entry)
                box, _ = self.geometry(entry, size)
                crop = normalized_box(box, size)
            self.canvas.images(picture, before, crop)
        except ExactCropTooLarge:
            self.canvas.images(self.preview_pixmap)
        except Exception as error:
            self.warning.setText(str(error))
            self.canvas.images()

    def manage_profiles(self):
        self.save_profile()
        dialog = ProfilesDialog(self, self.settings, self.profile.currentIndex() - 1, tr(FILTER))
        dialog.exec()
        with QSignalBlocker(self.profile):
            self.profile.clear()
            self.profile.addItem(tr("Sem carimbo"))
            for stamp in self.settings.profiles:
                self.profile.addItem(stamp.name)
            self.profile.setCurrentIndex(dialog.index + 1)
        self.load_profile()
        if dialog.edit_requested:
            self.tabs.setCurrentWidget(self.tab_pages["Carimbo"])
            self.stamp_size.setFocus()

    def auto_stamp_preview(self):
        if self.selected():
            self.mode.setCurrentIndex(2)
            self.preview_timer.start()

    def percent_control(self, control, decimals):
        step = 10 ** decimals
        if isinstance(control, QDoubleSpinBox):
            control.setSingleStep(1 / step)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setAccessibleName(tr("Ajuste percentual"))
        slider.setRange(round(control.minimum() * step), round(control.maximum() * step))
        slider.setValue(round(control.value() * step))

        def sync(value):
            with QSignalBlocker(slider):
                slider.setValue(round(value * step))

        slider.valueChanged.connect(lambda value: control.setValue(value / step if step > 1 else value))
        control.valueChanged.connect(sync)
        control.setFixedWidth(84)
        field = QWidget()
        line = QHBoxLayout(field)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(slider, 1)
        line.addWidget(control)
        return field

    def current_stamp(self):
        index = self.profile.currentIndex() - 1
        if index < 0:
            return None
        base = self.settings.profiles[index]
        color = self.stamp_color.text()
        valid = len(color) == 7 and color.startswith("#") and QColor(color).isValid()
        return replace(base, name=self.stamp_name.text().strip() or base.name,
                       enabled=self.stamp_enabled.isChecked(), position=self.stamp_position,
                       size=self.stamp_size.value(), opacity=self.opacity.value(), margin=self.margin.value(),
                       border=self.border.value(), color=color.upper() if valid else base.color)

    def profile_logo(self, stamp):
        if stamp.logo != self.logo_key:
            self.logo_image = self.settings.logo(stamp)
            self.logo_key = stamp.logo
        return self.logo_image

    def position(self, index):
        self.stamp_position = index
        for i, button in enumerate(self.positions):
            button.setChecked(i == index)
        self.save_profile()

    def set_color(self, color):
        self.stamp_color.setText(color)
        self.save_profile()

    def color_dialog(self):
        color = QColorDialog.getColor(QColor(self.stamp_color.text()), self, tr("Cor do contorno"),
                                      QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if color.isValid():
            self.set_color(color.name())

    def load_profile(self, *_):
        self.updating_profile = True
        index = self.profile.currentIndex() - 1
        stamp = self.settings.profiles[index] if index >= 0 else Stamp("", "", enabled=False)
        self.stamp_enabled.setChecked(stamp.enabled)
        self.stamp_name.setText(stamp.name)
        self.stamp_color.setText(stamp.color)
        self.stamp_size.setValue(stamp.size)
        self.opacity.setValue(round(stamp.opacity))
        self.margin.setValue(stamp.margin)
        self.border.setValue(stamp.border)
        self.position(stamp.position)
        form = self.stamp_enabled.parentWidget().layout()
        for row in range(2, form.rowCount()):
            for role in (QFormLayout.ItemRole.FieldRole, QFormLayout.ItemRole.SpanningRole):
                item = form.itemAt(row, role)
                self.enable_item(item, index >= 0)
        self.updating_profile = False
        if hasattr(self, "folder"):
            self.save_preferences()
            self.auto_stamp_preview()

    @staticmethod
    def enable_item(item, enabled):
        if item is None:
            return
        if item.widget():
            item.widget().setEnabled(enabled)
        elif item.layout():
            for index in range(item.layout().count()):
                Window.enable_item(item.layout().itemAt(index), enabled)

    def save_profile(self, *_):
        if self.updating_profile:
            return
        stamp = self.current_stamp()
        if stamp:
            index = self.profile.currentIndex()
            self.settings.profiles[index - 1] = stamp
            self.profile.setItemText(index, stamp.name)
            self.stamp_color.setText(stamp.color)
            self.settings.save()
            self.auto_stamp_preview()

    def start(self, action, batch=False):
        entry = self.selected()
        selected = [self.entries[row] for row in self.selected_rows()] if batch else ([entry] if entry else [])
        if self.busy() or not selected:
            return
        factor = 1 if action == "original" else self.factor.currentData()
        model, engine = self.model.currentData(), self.engine()
        try:
            if action == "upscale" and factor == 1:
                raise ValueError(tr("Selecione uma ampliação de 2× a 8×."))
            if action == "preview" and factor == 1:
                self.mode.setCurrentIndex(0)
                self.show_status("Imagem original pronta para editar ou exportar.")
                return
            if factor != 1 and self.probe_pending and self.gpu_index >= 0:
                raise ValueError(tr("Aguarde a verificação do dispositivo Vulkan."))
            if factor != 1:
                if not engine.path.is_file():
                    raise ValueError(tr("Selecione o executável Real-ESRGAN NCNN Vulkan."))
                engine.plan(model, factor)
            if action not in ("preview", "background") and not self.folder.text() and not self.select_folder():
                return
            ratio, resolution, pixels = self.settings_geometry()
            bg_mode = self.background_mode.currentData() if action in ("background", "final") else "original"
            bg_color = self.background_hex()
            if bg_mode == "solid" and not bg_color:
                raise ValueError(tr("Informe uma cor no formato #RRGGBB."))
            if bg_mode != "original" and not self.segmenter.installed():
                raise ValueError(tr(BACKGROUND_NEEDED))
            if action == "background" and bg_mode == "original":
                return
            stamp = self.current_stamp() if action == "final" else None
            logo = self.profile_logo(stamp) if stamp and stamp.enabled else None
            jobs = []
            for item in selected:
                try:
                    self.update_source(item)
                except (OSError, ValueError):
                    logging.exception("Falha ao reler imagem da fila")
                key = self.job_key(item)
                path = self.cache.setdefault(key, Path(self.temp.name) / f"{uuid4().hex}.png")
                crop = item.crops.get(self.crop_key(ratio)) if self.crop_active() else None
                jobs.append(Job(item.source, key, path, crop, self.background_key(item)))
            options = Options(engine, model, factor, ratio, resolution, pixels, stamp, logo,
                              Path(self.folder.text()), self.format.currentData(), self.quality.value(), action,
                              exact_crop=self.exact_crop(), background_mode=bg_mode,
                              background_color=bg_color or "#FFFFFF", segmenter=self.segmenter)
        except Exception as error:
            self.show_details(tr("Confira as configurações"), str(error), [])
            return

        self.results = None
        self.jpeg_failed = False
        self.worker = Worker(jobs, options)
        self.worker.progress.connect(self.progress)
        self.worker.item.connect(self.job_result)
        self.worker.summary.connect(self.collect_results)
        self.worker.background_ready.connect(self.background_ready)
        self.worker.jpeg_conflict.connect(self.flag_jpeg_conflict)
        self.worker.finished.connect(self.finished)
        self.individual.setValue(0)
        self.total.setValue(0)
        self.set_menus_busy(True)
        self.tabs.setEnabled(False)
        self.import_button.setEnabled(False)
        self.remove_button.setEnabled(False)
        self.batch.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.show_status("Processando…")
        self.refresh_background()
        self.worker.start()

    def progress(self, index, percent, count):
        self.individual.setValue(percent)
        self.total.setValue(round((index * 100 + percent) / count))
        self.show_status("Processando imagem %1/%2", index + 1, count)

    def job_result(self, job, status, detail):
        for index, entry in enumerate(self.entries):
            if entry.source == job.source:
                item = self.queue.item(index)
                self.item_status[entry.token] = status
                item.setText(self.queue_text(entry))
                item.setToolTip(f"{entry.source}\n{detail}" if detail else str(entry.source))
                break

    def collect_results(self, results):
        self.results = results

    def finished(self):
        worker = self.worker
        self.worker = None
        worker.deleteLater()
        self.set_menus_busy(False)
        self.tabs.setEnabled(True)
        self.import_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.refresh()
        if self.results is None:
            return
        successes, failures, warnings, cancelled = self.results
        if worker.options.action in ("preview", "background") and successes:
            self.background_compare = worker.options.action == "background"
            self.mode.setCurrentIndex(1)
            self.preview_timer.start()
        summary = ("Concluídos: %1  ·  Falhas: %2  ·  Avisos: %3  ·  Cancelado" if cancelled else
                   "Concluídos: %1  ·  Falhas: %2  ·  Avisos: %3")
        counts = len(successes), len(failures), len(warnings)
        self.show_status(summary, *counts)
        message = tr(summary, *counts)
        if failures or warnings or worker.options.action not in ("preview", "background"):
            self.show_details(tr("Resumo do processamento"), message, successes + failures + warnings)
        if self.jpeg_failed:
            self.offer_jpeg_alternatives()

    def flag_jpeg_conflict(self):
        self.jpeg_failed = True

    def offer_jpeg_alternatives(self):
        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("JPEG e transparência"))
        dialog.setText(tr("JPEG não aceita transparência. Escolha uma opção e exporte novamente."))
        png = dialog.addButton("PNG", QMessageBox.ButtonRole.ActionRole)
        webp = dialog.addButton("WebP", QMessageBox.ButtonRole.ActionRole)
        solid = dialog.addButton(tr("Usar fundo sólido"), QMessageBox.ButtonRole.ActionRole)
        dialog.addButton(tr("Fechar"), QMessageBox.ButtonRole.RejectRole)
        dialog.exec()
        selected = dialog.clickedButton()
        if selected in (png, webp):
            self.format.setCurrentIndex(self.format.findData(selected.text()))
        elif selected == solid:
            self.background_mode.setCurrentIndex(self.background_mode.findData("solid"))
            self.tabs.setCurrentWidget(self.tab_pages["Fundo"])
            self.show_status("Selecione a cor e use Exportar imagem final.", timeout=10000)

    def cancel(self):
        if self.import_worker is not None:
            self.import_worker.cancel.set()
            self.cancel_button.setEnabled(False)
            self.import_activity.set_message("Cancelando importação…")
            self.show_status("Cancelando importação…")
        elif self.worker:
            self.worker.cancel.set()
            self.cancel_button.setEnabled(False)
            self.show_status("Cancelando…")

    def show_details(self, title, message, details):
        dialog = QMessageBox(self)
        dialog.setWindowTitle(title)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(message)
        if details:
            dialog.setDetailedText("\n".join(details))
        dialog.exec()

    def closeEvent(self, event):
        if self.import_worker is not None:
            self.close_after_import = True
            self.cancel()
            event.ignore()
            return
        if self.worker:
            self.cancel()
            event.ignore()
            return
        self.temp.cleanup()
        super().closeEvent(event)




    def build_menus(self):
        self.menu_actions = []
        self.menu_style = MenuStyle("Fusion")
        self.menu_style.setParent(self)
        self.menuBar().setStyle(self.menu_style)

        def add(menu, label, method, shortcut=None):
            action = QAction(tr(label), self)
            menu.addAction(action)
            action.triggered.connect(lambda _checked=False: method())
            self.menu_actions.append(action)
            if shortcut:
                action.setShortcut(QKeySequence(shortcut))
            return action

        def attach(parent, label):
            menu = QMenu(tr(label), parent)
            menu.setStyle(self.menu_style)
            parent.addMenu(menu)
            return menu

        files = attach(self.menuBar(), "&Arquivo")
        add(files, "&Abrir imagens…", self.select_images, "Ctrl+O")
        add(files, "Importar pasta…", self.import_folder, "Ctrl+Shift+O")
        exporting = attach(files, "&Exportar")
        add(exporting, "Imagem final", lambda: self.start("final"), "Ctrl+E")
        self.batch_action = add(exporting, "Itens selecionados", lambda: self.start("final", True), "Ctrl+Shift+E")
        add(exporting, "Imagem original", lambda: self.start("original"))
        add(exporting, "Imagem ampliada", lambda: self.start("upscale"))
        files.addSeparator()
        add(files, "&Sair", self.close, "Ctrl+Q")
        settings = attach(self.menuBar(), "&Configurações")
        add(settings, "Dispositivo de processamento…", self.device_dialog)
        add(settings, "Preferências de desempenho…", self.performance_dialog)
        add(settings, "Configurações avançadas do motor…", self.motor_dialog)
        add(settings, "Gerenciar perfis de carimbo…", self.manage_profiles, "Ctrl+Shift+P")
        add(settings, "Pastas e exportação", self.open_export_settings)
        help_menu = attach(self.menuBar(), "A&juda")
        self.menus = (files, exporting, settings, help_menu)
        self.language_menu = attach(settings, "Idioma")
        self.language_actions = QActionGroup(self)
        self.language_actions.setExclusive(True)
        for code, label in LANGUAGES.items():
            action = self.language_menu.addAction(label)
            action.setCheckable(True)
            action.setData(code)
            self.language_actions.addAction(action)
        self.language_actions.triggered.connect(lambda action: self.change_language(action.data()))
        add(help_menu, "Manual de utilização", lambda: self.document("README.md", "Manual de utilização"), "F1")
        add(help_menu, "Licenças e créditos", lambda: self.document("docs/licencas.md", "Licenças e créditos"))
        add(help_menu, "Criar atalho na Área de Trabalho", self.create_desktop_shortcut)
        add(help_menu, "Sobre o KC Wallpaper Scaler", self.about)
        self.contribution_action = add(help_menu, "Contribuir", self.show_contribution)

    def create_desktop_shortcut(self):
        try:
            subprocess.Popen([str(self.root / "Preparar dependencias.exe"), "--desktop-shortcut"], cwd=self.root)
        except OSError as error:
            QMessageBox.warning(self, tr("Criar atalho na Área de Trabalho"), str(error))

    def retranslate_static(self):
        contribution_label = tr("Contribuir")
        self.contribution_button.setToolTip(contribution_label)
        self.contribution_button.setAccessibleName(contribution_label)
        self.engine_path.setToolTip(tr("Use somente executáveis personalizados de sua confiança."))
        for setter, source in self.translatable_text:
            setter(tr(source))
        self.tabs.tabBar().setElideMode(Qt.TextElideMode.ElideNone)
        self.tabs.setMinimumWidth(max(335, min(490, self.tabs.tabBar().sizeHint().width() + 4)))
        locale = QLocale(self.language)
        self.setLocale(locale)
        for spinbox in self.findChildren(QAbstractSpinBox):
            spinbox.setLocale(locale)
        for action in self.language_actions.actions():
            action.setChecked(action.data() == self.language)

    def change_language(self, language):
        if language not in LANGUAGES or language == self.language:
            return
        self.language = language
        install_translations(QApplication.instance(), self.root, language)
        self.retranslate_static()
        self.settings.data["language"] = language
        self.save_preferences()
        for row, entry in enumerate(self.entries):
            self.queue.item(row).setText(self.queue_text(entry))
        self.zoom_label.setText(tr("%1%", self.zoom.value()))
        self.import_activity.retranslate()
        if self.contribution_dialog is not None:
            self.contribution_dialog.retranslate()
        self.update_device_label()
        self.refresh()
        self.canvas.update()
        self.render_status()

    def queue_text(self, entry):
        dimensions = tr("%1 × %2 px", *entry.size)
        status = self.item_status.get(entry.token)
        return f"{entry.source.name}\n{dimensions}" + (f" · {tr(status)}" if status else "")

    def set_menus_busy(self, busy):
        files, _, settings, help_menu = self.menus
        files.setEnabled(not busy)
        help_menu.setEnabled(not busy)
        for action in settings.actions():
            if action != self.language_menu.menuAction():
                action.setEnabled(not busy)

    def show_status(self, message, *values, timeout=0):
        self.status_message = (message, values, monotonic() + timeout / 1000 if timeout else None)
        self.statusBar().showMessage(tr(message, *values), timeout)

    def render_status(self):
        if self.status_message and self.statusBar().currentMessage():
            message, values, expires = self.status_message
            remaining = max(1, round((expires - monotonic()) * 1000)) if expires else 0
            self.statusBar().showMessage(tr(message, *values), remaining)

    def form_dialog(self, title):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr(title))
        dialog.resize(455, 120)
        form = QFormLayout(dialog)
        return dialog, form

    def device_dialog(self):
        dialog, form = self.form_dialog("Dispositivo de processamento")
        selector = QComboBox()
        state = QLabel(wordWrap=True)

        def update(*_):
            with QSignalBlocker(selector):
                selector.clear()
                selector.addItem(tr("Detecção automática"), -1)
                for index, name in self.devices.items():
                    selector.addItem(f"{index} · {name}", index)
                selector.setCurrentIndex(max(0, selector.findData(self.gpu_index)))
            state.setText(self.device.text())
            selector.setEnabled(not self.probe_pending)

        def select(*_):
            self.gpu_index = selector.currentData()
            self.gpu_name = self.devices.get(self.gpu_index, "")
            self.update_device_label()
            self.save_preferences()
            state.setText(self.device.text())

        def detect():
            self.detect_devices()
            update()

        form.addRow(tr("GPU Vulkan"), selector)
        form.addRow(state)
        form.addRow(self.button("Detectar novamente", detect))
        form.addRow(self.button("Fechar", dialog.accept))
        selector.currentIndexChanged.connect(select)
        self.devices_found.connect(update)
        try:
            update()
            dialog.exec()
        finally:
            self.devices_found.disconnect(update)
            dialog.deleteLater()

    def performance_dialog(self):
        dialog, form = self.form_dialog("Preferências de desempenho")
        tile = combo((self.tile.itemText(i), self.tile.itemData(i)) for i in range(self.tile.count()))
        tile.setCurrentIndex(self.tile.currentIndex())
        tile.currentIndexChanged.connect(self.tile.setCurrentIndex)
        form.addRow(tr("Tile (px)"), tile)
        form.addRow(QLabel(tr("Tiles menores reduzem o uso de VRAM e podem aumentar o tempo de processamento."),
                           wordWrap=True))
        form.addRow(self.button("Fechar", dialog.accept))
        dialog.exec()
        dialog.deleteLater()

    def motor_dialog(self):
        dialog, form = self.form_dialog("Configurações avançadas do motor")
        path = QLineEdit(readOnly=True)
        capabilities = QLabel(wordWrap=True)

        def update():
            engine = self.engine()
            path.setText(str(engine.path))
            path.setToolTip(str(engine.path))
            models = [label for label, value in MODELS.items()
                      if engine.path.is_file() and any(engine.supports(value, n) for n in (2, 3, 4))]
            capabilities.setText(", ".join(models) if models else tr("Nenhum modelo localizado em models."))

        def select():
            self.select_engine()
            update()

        def reset():
            self.engine_path.setText(str(find_engine(self.root)))
            self.save_preferences()
            update()

        form.addRow(tr("Executável Vulkan"), path)
        form.addRow(self.button("Selecionar outro executável…", select))
        form.addRow(self.button("Usar motor padrão", reset))
        form.addRow(tr("Modelos disponíveis"), capabilities)
        form.addRow(self.button("Fechar", dialog.accept))
        update()
        dialog.exec()
        dialog.deleteLater()

    def engine_changed(self):
        if not getattr(self, "restoring", False):
            self.detect_devices()
        self.refresh()

    def detect_devices(self):
        self.probe_token += 1
        token = self.probe_token
        path = Path(self.engine_path.text())
        if not path.is_file():
            self.finish_probe(token, {})
            return
        self.probe_pending = True
        self.devices = {}
        self.update_device_label()

        def run():
            try:
                detected = probe_devices(path)
            except Exception:
                logging.warning("Falha ao consultar dispositivos Vulkan")
                detected = {}
            self.devices_found.emit(token, detected)

        Thread(target=run, daemon=True).start()

    def finish_probe(self, token, devices):
        if token != self.probe_token:
            return
        self.devices = devices
        self.probe_pending = False
        index, missing = resolve_device(devices, self.gpu_index, self.gpu_name)
        self.gpu_index = index
        self.gpu_name = devices.get(index, "")
        self.device_unavailable = missing
        if missing:
            message = tr("A GPU selecionada está indisponível. Detecção automática ativada.")
            logging.warning(message)
            self.show_status("A GPU selecionada está indisponível. Detecção automática ativada.", timeout=12000)
        if missing or index >= 0:
            self.save_preferences()
        self.update_device_label()

    def update_device_label(self):
        if self.probe_pending:
            text = tr("Detectando dispositivos Vulkan…")
        elif self.gpu_index in self.devices:
            text = f"Vulkan · {self.devices[self.gpu_index]}"
        elif len(self.devices) == 1:
            text = tr("Vulkan · %1 (automática)", next(iter(self.devices.values())))
        elif self.devices:
            text = tr("Vulkan · seleção automática pelo motor")
        else:
            text = tr("Vulkan · nenhum dispositivo detectado")
        self.device.setText(text)
        self.device.setToolTip(tr("A GPU selecionada está indisponível. Detecção automática ativada.")
                               if self.device_unavailable else "")

    def document(self, relative, title):
        content = manual() if relative == "README.md" else credits()
        dialog = QDialog(self)
        dialog.setWindowTitle(tr(title))
        dialog.resize(680, 525)
        layout = QVBoxLayout(dialog)
        body = QTextBrowser()
        from PySide6.QtGui import QDesktopServices
        body.setOpenLinks(False)
        body.anchorClicked.connect(QDesktopServices.openUrl)
        body.setMarkdown(content)
        layout.addWidget(body)
        layout.addWidget(self.button("Fechar", dialog.accept))
        dialog.exec()
        dialog.deleteLater()

    def show_contribution(self):
        if self.contribution_dialog is None:
            self.contribution_dialog = ContributionDialog(self)
        self.contribution_dialog.show()
        self.contribution_dialog.raise_()
        self.contribution_dialog.activateWindow()

    def about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("Sobre o KC Wallpaper Scaler"))
        dialog.setWindowIcon(self.windowIcon())
        dialog.resize(415, 355)
        layout = QVBoxLayout(dialog)
        logo = QPixmap(str(self.root / "assets" / "V2.png"))
        if not logo.isNull():
            mark = QLabel(alignment=Qt.AlignmentFlag.AlignHCenter)
            mark.setPixmap(logo.scaledToHeight(76, Qt.TransformationMode.SmoothTransformation))
            layout.addWidget(mark)
        lines = ("KC Wallpaper Scaler", "Versão 2.0.2", "Upscale · Recorte · Identidade visual", "Kamuy Café",
                 "Desenvolvido por Urso & Rina", "Com assistência de implementação do Codex",
                 "Gratuito · Código aberto · Processamento local", "© 2026 Kamuy Café")
        for index, line in enumerate(lines):
            label = QLabel(tr(line), alignment=Qt.AlignmentFlag.AlignHCenter)
            if index == 0:
                label.setObjectName("title")
            layout.addWidget(label)
        layout.addWidget(self.button("Licenças e créditos",
                                     lambda: self.document("docs/licencas.md", "Licenças e créditos")))
        layout.addWidget(self.button("Fechar", dialog.accept))
        dialog.exec()
        dialog.deleteLater()
