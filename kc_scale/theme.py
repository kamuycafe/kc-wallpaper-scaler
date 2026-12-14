from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle
from pathlib import Path

ASSETS = (Path(__file__).resolve().parents[1] / "assets" / "controls").as_posix()

CONTRAST = """
QMenuBar, QMenu, QToolTip, QStatusBar { background: #192638; color: #E4EDF7; }
QPushButton#contributionEntry { background: #192638; padding: 1px 5px; }
QPushButton#contributionEntry:hover { background: #253B55; border-color: #65B5FF; }
QPushButton#contributionEntry:pressed { background: #101722; border-color: #65B5FF; }
QPushButton#exportSelection:enabled { background: #2865A5; color: #FFFFFF; }
QPushButton#exportSelection:enabled:hover { background: #2F6DAF; border-color: #65B5FF; }
QPushButton#exportSelection:enabled:pressed { background: #204F84; border-color: #65B5FF; }
QPushButton#exportSelection:disabled { background: #192638; color: #A6B5C7; border-color: #344357; }
QPushButton#paypalContribution {
    background: #FFFFFF; color: #003087; border: 2px solid #A9C8E6;
    border-radius: 8px; padding: 3px 14px; min-height: 34px; font-weight: 600;
}
QPushButton#paypalContribution:hover, QPushButton#paypalContribution:focus {
    background: #E4EDF7; border-color: #65B5FF;
}
QFrame#contributionSeparator { color: #355572; }
QMenuBar::item { padding: 3px 10px; }
QMenu::item { padding: 6px 30px 6px 12px; }
QMenu::item:selected, QMenuBar::item:selected, QAbstractItemView::item:selected { background: #3478C6; color: #FFFFFF; }
QMenu::separator { height: 1px; background: #355572; margin: 3px 7px; }
QDialog#folderImport QToolButton {
    background: #253B55; color: #E4EDF7; border: 1px solid #557292; border-radius: 4px; padding: 3px;
}
QDialog#folderImport QToolButton:hover, QDialog#folderImport QToolButton:checked { background: #3478C6; }
QDialog#folderImport QToolButton:disabled { background: #192638; border-color: #445871; }
QToolTip { border: 1px solid #65B5FF; padding: 5px; }
QAbstractItemView { background: #192638; selection-background-color: #3478C6; }
QPushButton:focus, QComboBox:focus, QLineEdit:focus, QAbstractSpinBox:focus { border: 1px solid #65B5FF; }
QCheckBox:focus, QSlider:focus { outline: 1px solid #65B5FF; }
QPushButton:hover, QComboBox:hover { background: #2D4967; }
QPushButton:checked:hover, QPushButton#primary:hover { background: #438BDB; }
QPushButton:disabled, QComboBox:disabled, QAbstractSpinBox:disabled, QLineEdit:disabled {
    background: #192638; color: #A6B5C7; border-color: #344357;
}
QSpinBox, QDoubleSpinBox, QComboBox { padding-right: 22px; }
QSpinBox::up-button, QDoubleSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::down-button,
QComboBox::drop-down { width: 21px; background: #192638; border-left: 1px solid #557292; }
QSpinBox::up-button, QDoubleSpinBox::up-button { subcontrol-position: top right; }
QSpinBox::down-button, QDoubleSpinBox::down-button { subcontrol-position: bottom right; }
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::down-button:hover, QComboBox::drop-down:hover { background: #3478C6; }
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { image: url("@/plus.png"); width: 10px; height: 10px; }
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: url("@/minus.png"); width: 10px; height: 10px; }
QSpinBox::up-arrow:off, QDoubleSpinBox::up-arrow:off { image: url("@/plus-disabled.png"); }
QSpinBox::down-arrow:off, QDoubleSpinBox::down-arrow:off { image: url("@/minus-disabled.png"); }
QComboBox::down-arrow { image: url("@/down.png"); width: 12px; height: 12px; }
QCheckBox::indicator { width: 15px; height: 15px; background: #253B55; border: 1px solid #7497BC; border-radius: 3px; }
QCheckBox::indicator:checked { background: #3478C6; image: url("@/check.png"); }
QCheckBox::indicator:indeterminate { background: #3478C6; image: url("@/minus.png"); }
QCheckBox::indicator:hover { border-color: #65B5FF; }
QCheckBox::indicator:disabled { background: #192638; border-color: #445871; }
QSlider::groove:horizontal { height: 5px; background: #253B55; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #3478C6; border-radius: 2px; }
QSlider::handle:horizontal { background: #65B5FF; border: 1px solid #E4EDF7; width: 13px; margin: -5px 0; border-radius: 6px; }
QSlider::handle:horizontal:hover { background: #E4EDF7; }
QSlider::handle:horizontal:disabled { background: #6A829B; border-color: #8799AA; }
QScrollBar:vertical { background: #101722; width: 12px; margin: 0; }
QScrollBar:horizontal { background: #101722; height: 12px; margin: 0; }
QScrollBar::handle { background: #557292; border: 2px solid #101722; border-radius: 5px; min-height: 25px; min-width: 25px; }
QScrollBar::handle:hover { background: #65B5FF; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
""".replace("@/", ASSETS + "/")


class MenuStyle(QProxyStyle):
    def styleHint(self, hint, option=None, widget=None, return_data=None):
        if hint == QStyle.StyleHint.SH_UnderlineShortcut:
            return int(bool(QApplication.keyboardModifiers() & Qt.KeyboardModifier.AltModifier))
        return super().styleHint(hint, option, widget, return_data)
