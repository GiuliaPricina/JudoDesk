"""Finestre di dialogo per inserire e modificare i dati.

Ogni dialogo esegue la sua operazione sul database quando si preme "Salva".
Se l'operazione non è consentita (ErroreDati) mostra l'avviso e resta aperto,
così l'utente può correggere senza ricominciare.
"""
from datetime import date

from PySide6.QtCore import QDate, QLocale
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLabel, QLineEdit, QComboBox, QDateEdit,
    QDialogButtonBox, QMessageBox,
)

from database import (
    ErroreDati, aggiungi_persona, aggiorna_scadenza_certificato, imposta_abbonamento,
    aggiungi_bonifico, modifica_data_bonifico,
)
from pagamenti import etichetta_stagione


def _qdate(d):
    """date o stringa ISO -> QDate (oggi se manca o non è valida)."""
    if isinstance(d, str):
        try:
            d = date.fromisoformat(d)
        except ValueError:
            d = None
    if d is None:
        return QDate.currentDate()
    return QDate(d.year, d.month, d.day)


def _campo_data(d=None):
    campo = QDateEdit(_qdate(d))
    campo.setCalendarPopup(True)
    campo.setDisplayFormat("dd/MM/yyyy")
    campo.setLocale(QLocale(QLocale.Italian))
    return campo


def _nome_quota(rata):
    return "Annuale" if rata == 0 else f"Rata {rata}"


class _Dialogo(QDialog):
    """Base comune: titolo, descrizione, un form per i campi e i pulsanti Salva/Annulla."""

    def __init__(self, parent, titolo, descrizione=""):
        super().__init__(parent)
        self.setWindowTitle(titolo)
        self.setModal(True)
        self.setMinimumWidth(400)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 18)
        lay.setSpacing(14)

        t = QLabel(titolo)
        t.setObjectName("titoloDialogo")
        lay.addWidget(t)
        if descrizione:
            d = QLabel(descrizione)
            d.setObjectName("secondario")
            d.setWordWrap(True)
            lay.addWidget(d)

        self.form = QFormLayout()
        self.form.setSpacing(10)
        lay.addLayout(self.form)

        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        salva = box.button(QDialogButtonBox.Save)
        salva.setText("Salva")
        salva.setProperty("ruolo", "primario")
        box.button(QDialogButtonBox.Cancel).setText("Annulla")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        lay.addWidget(box)

    def esegui(self):
        raise NotImplementedError

    def accept(self):
        try:
            self.esegui()
        except ErroreDati as e:
            QMessageBox.warning(self, "Operazione non consentita", str(e))
            return  # il dialogo resta aperto
        super().accept()


class DialogNuovaPersona(_Dialogo):
    def __init__(self, parent):
        super().__init__(parent, "Nuova persona",
                         "Inserisci nome e cognome. La coppia nome-cognome deve essere unica.")
        self.nome = QLineEdit()
        self.cognome = QLineEdit()
        self.form.addRow("Nome", self.nome)
        self.form.addRow("Cognome", self.cognome)
        self.nuovo_id = None

    def esegui(self):
        self.nuovo_id = aggiungi_persona(self.nome.text(), self.cognome.text())


class DialogScadenzaCertificato(_Dialogo):
    def __init__(self, parent, persona_id, nome, scadenza_attuale):
        super().__init__(parent, "Scadenza certificato", f"Nuova scadenza del certificato medico di {nome}.")
        self.persona_id = persona_id
        self.data = _campo_data(scadenza_attuale)
        self.form.addRow("Scade il", self.data)

    def esegui(self):
        aggiorna_scadenza_certificato(self.persona_id, self.data.date().toPython())


class DialogAbbonamento(_Dialogo):
    def __init__(self, parent, persona_id, nome, annuale_attuale):
        """annuale_attuale: True (annuale), False (a rate) oppure None (nessun abbonamento)."""
        super().__init__(
            parent, "Tipo di abbonamento",
            f"Abbonamento di {nome}. Se nella stagione corrente ci sono già bonifici registrati "
            "dovrai prima modificarli o eliminarli.",
        )
        self.persona_id = persona_id
        self.tipo = QComboBox()
        self.tipo.addItem("Annuale (un solo bonifico)", 1)
        self.tipo.addItem("A rate (3 rate: settembre, dicembre, marzo)", 0)
        if annuale_attuale is False:
            self.tipo.setCurrentIndex(1)
        self.form.addRow("Tipo", self.tipo)

    def esegui(self):
        imposta_abbonamento(self.persona_id, bool(self.tipo.currentData()))


class DialogBonifico(_Dialogo):
    def __init__(self, parent, persona_id, nome, stagione, annuale, rata_proposta):
        super().__init__(
            parent, "Nuovo bonifico",
            f"Bonifico di {nome} per la stagione {etichetta_stagione(stagione)}. "
            "Le rate vanno registrate in ordine: prima la 1, poi la 2, poi la 3.",
        )
        self.persona_id = persona_id
        self.stagione = stagione
        self.rata = QComboBox()
        if annuale:
            self.rata.addItem("Annuale", 0)
        else:
            for n in (1, 2, 3):
                self.rata.addItem(f"Rata {n}", n)
        indice = self.rata.findData(rata_proposta)
        if indice >= 0:
            self.rata.setCurrentIndex(indice)
        self.data = _campo_data()
        self.form.addRow("Quota", self.rata)
        self.form.addRow("Data del bonifico", self.data)

    def esegui(self):
        aggiungi_bonifico(self.persona_id, self.stagione, self.rata.currentData(),
                          self.data.date().toPython())


class DialogModificaBonifico(_Dialogo):
    def __init__(self, parent, persona_id, stagione, rata, data_attuale):
        super().__init__(
            parent, "Modifica data bonifico",
            f"{_nome_quota(rata)} della stagione {etichetta_stagione(stagione)}.",
        )
        self.persona_id = persona_id
        self.stagione = stagione
        self.rata = rata
        self.data = _campo_data(data_attuale)
        self.form.addRow("Data del bonifico", self.data)

    def esegui(self):
        modifica_data_bonifico(self.persona_id, self.stagione, self.rata, self.data.date().toPython())