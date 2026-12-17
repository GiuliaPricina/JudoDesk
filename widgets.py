# Widget riutilizzabili dell'interfaccia.
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QVBoxLayout, QPushButton


class PopupMenu(QFrame): #Piccolo popup sotto il cerchietto, con due pulsanti (per ora senza azione).

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Popup)
        self.setFrameShape(QFrame.StyledPanel)
        lay = QVBoxLayout(self)
        self.btn1 = QPushButton("Pulsante 1")
        self.btn2 = QPushButton("Pulsante 2")
        lay.addWidget(self.btn1)
        lay.addWidget(self.btn2)