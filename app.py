# Punto di avvio: esegui questo file con  "python app.py"
import sys
from PySide6.QtWidgets import QApplication 

from database import init_db
from finestra import MainWindow
import config
from tema import stile


def main():
    init_db()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # aspetto uguale su tutti i sistemi
    app.setStyleSheet(stile(config.dimensione_font()))
    w = MainWindow()
    w.showMaximized()  # la finestra si apre a schermo intero
    sys.exit(app.exec())


if __name__ == "__main__":
    main()