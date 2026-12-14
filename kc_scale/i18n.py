"""Application catalogs and native Qt translations."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
import re

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QTranslator
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QAbstractButton, QAbstractSpinBox, QComboBox, QLabel, QProgressBar, QWidget

LANGUAGES = {
    "pt_BR": "Português", "en_US": "English", "es_ES": "Español",
    "ja_JP": "日本語", "ru_RU": "Русский", "it_IT": "Italiano",
    "ko_KR": "한국어", "zh_CN": "简体中文", "de_DE": "Deutsch",
}
CATALOGS = Path(__file__).resolve().parents[1] / "translations"
_source = ContextVar("untranslated_ui", default=False)


def detect_language(preferred=None):
    if preferred is None:
        preferred = QLocale.system().uiLanguages()
    first = next(iter(preferred), "en").replace("-", "_").lower()
    code, *variants = first.split("_")
    if code == "zh" and "hans" not in variants and {"hant", "tw", "hk", "mo"}.intersection(variants):
        return "en_US"
    return next((language for language in LANGUAGES if language.startswith(code + "_")), "en_US")


@contextmanager
def source_text():
    token = _source.set(True)
    try:
        yield
    finally:
        _source.reset(token)


def number(value):
    return QLocale().toString(value) if isinstance(value, (int, float)) else str(value)


def tr(message, *values, n=-1):
    text = message if _source.get() else QCoreApplication.translate("KCScale", message, None, n)
    if values:
        text = re.sub(r"%([1-9]\d*)", lambda match: number(values[int(match[1]) - 1]), text)
    return text


def install_translations(app, root, language=None):
    language = language if language in LANGUAGES else detect_language()
    for translator in getattr(app, "kc_translators", ()):
        app.removeTranslator(translator)
        translator.deleteLater()
    locale = QLocale(language)
    QLocale.setDefault(locale)
    local = Path(root) / "translations"
    if not (local / f"kc_scale_{language}.qm").is_file():
        local = CATALOGS
    qt_name = language if language in ("pt_BR", "zh_CN") else language.split("_")[0]
    qt_path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    translators = (QTranslator(app), QTranslator(app))
    if translators[0].load(f"qtbase_{qt_name}", qt_path):
        app.installTranslator(translators[0])
    if translators[1].load(f"kc_scale_{language}", str(local)):
        app.installTranslator(translators[1])
    app.kc_translators = translators
    return translators


def capture_text(window):
    """Record initial labels before user data or live state enter those fields."""
    bindings = []
    for widget in window.findChildren(QLabel) + window.findChildren(QAbstractButton) + window.findChildren(QAction):
        if text := widget.text():
            bindings.append((widget.setText, text))
    for widget in window.findChildren(QComboBox):
        count = 1 if widget is window.profile else widget.count()
        for index in range(count):
            bindings.append((lambda text, w=widget, i=index: w.setItemText(i, text), widget.itemText(index)))
    for widget in window.findChildren(QProgressBar):
        bindings.append((widget.setFormat, widget.format()))
    for widget in window.findChildren(QAbstractSpinBox):
        if text := widget.specialValueText():
            bindings.append((widget.setSpecialValueText, text))
    for widget in window.findChildren(QWidget) + window.findChildren(QAction):
        if text := widget.toolTip():
            bindings.append((widget.setToolTip, text))
        if hasattr(widget, "accessibleName") and (text := widget.accessibleName()):
            bindings.append((widget.setAccessibleName, text))
    for index in range(window.tabs.count()):
        bindings.append((lambda text, i=index: window.tabs.setTabText(i, text), window.tabs.tabText(index)))
    return bindings
