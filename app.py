#Punto di avvio: esegui questo file con  python app.py
import sys

from PySide6.QtWidgets import QApplication

from database import init_db
from finestra import MainWindow


def main():
    init_db()
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()