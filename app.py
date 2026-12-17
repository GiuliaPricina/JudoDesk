# Punto di avvio: esegui questo file con  "python app.py"
import sys
from PySide6.QtWidgets import QApplication 

from database import init_db
from finestra import MainWindow


def main():
    init_db()
    app = QApplication(sys.argv) # gestione parte grafica
    w = MainWindow() # crea un istanza dela classe mainwindow
    w.show() # la visualizza
    sys.exit(app.exec()) # termina il programma


if __name__ == "__main__":
    main()