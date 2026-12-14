from logging.handlers import RotatingFileHandler
import logging
import os
from pathlib import Path
import sys

def startup_error(exc_type, error, tb):
    import ctypes
    import traceback
    detail = "".join(traceback.format_exception(exc_type, error, tb))
    logging.error(detail)
    ctypes.windll.user32.MessageBoxW(None, detail, "KC Wallpaper Scaler", 0x10)


if sys.platform == "win32" and sys.stderr is None:
    sys.excepthook = startup_error


import PySide6
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication, QMessageBox

from .i18n import install_translations, tr
from .window import STYLE, Window


def main():
    root = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
    if sys.platform == "win32":
        plugin_path = str(Path(PySide6.__file__).resolve().parent / "plugins")
        os.environ["QT_PLUGIN_PATH"] = plugin_path
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(Path(plugin_path) / "platforms")
        QCoreApplication.setLibraryPaths([plugin_path])
    app = QApplication(sys.argv)
    app.setApplicationName("KC Wallpaper Scaler")
    app.setApplicationVersion("2.0.2")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    install_translations(app, root)
    try:
        data = root / "data"
        data.mkdir(exist_ok=True)
        handler = RotatingFileHandler(data / "kc-scale.log", encoding="utf-8", maxBytes=1_000_000, backupCount=2)
        logging.basicConfig(level=logging.INFO, handlers=[handler],
                            format="%(asctime)s %(levelname)s %(message)s")
        window = Window(root)
    except Exception as error:
        logging.exception("Falha na inicialização")
        QMessageBox.critical(None, "KC Wallpaper Scaler", tr("Falha na inicialização.\n%1", error))
        return 1
    from .notice import startup_notice
    from PySide6.QtCore import QTimer
    window.show()
    QTimer.singleShot(0, window, lambda: startup_notice(window))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
