"""Finestre di dialogo per inserire e modificare i dati.

Ogni dialogo esegue la sua operazione sul database quando si preme "Salva".
Se l'operazione non è consentita (ErroreDati) mostra l'avviso e resta aperto,
così l'utente può correggere senza ricominciare.
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLabel, QLineEdit, QComboBox, QDialogButtonBox, QMessageBox,
)

from database import (
    ErroreDati, aggiungi_persona, modifica_nome_persona, aggiorna_scadenza_certificato,
    imposta_abbonamento, aggiungi_bonifico, modifica_bonifico,
)
from pagamenti import etichetta_stagione
from widgets import CampoData


class _Dialogo(QDialog):
    """Base comune: titolo, descrizione, un form per i campi e i pulsanti Salva/Annulla."""

    def __init__(self, parent, titolo, descrizione=""):
        super().__init__(parent)
        self.setWindowTitle(titolo)
        self.setModal(True)
        self.setMinimumWidth(560)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(30, 28, 30, 24)
        lay.setSpacing(18)

        t = QLabel(titolo)
        t.setObjectName("titoloDialogo")
        lay.addWidget(t)
        if descrizione:
            d = QLabel(descrizione)
            d.setObjectName("secondario")
            d.setWordWrap(True)
            lay.addWidget(d)

        self.form = QFormLayout()
        self.form.setSpacing(14)
        self.form.setVerticalSpacing(16)
        lay.addLayout(self.form)

        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        salva = box.button(QDialogButtonBox.Save)
        salva.setText("Salva")
        salva.setProperty("ruolo", "primario")
        box.button(QDialogButtonBox.Cancel).setText("Annulla")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        lay.addSpacing(6)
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
        self.nome.setFocus()

    def esegui(self):
        self.nuovo_id = aggiungi_persona(self.nome.text(), self.cognome.text())


class DialogModificaNome(_Dialogo):
    def __init__(self, parent, persona_id, nome, cognome):
        super().__init__(parent, "Modifica nome e cognome",
                         "La coppia nome-cognome deve restare unica tra tutte le persone.")
        self.persona_id = persona_id
        self.nome = QLineEdit(nome)
        self.cognome = QLineEdit(cognome)
        self.form.addRow("Nome", self.nome)
        self.form.addRow("Cognome", self.cognome)
        self.nome.setFocus()
        self.nome.selectAll()

    def esegui(self):
        modifica_nome_persona(self.persona_id, self.nome.text(), self.cognome.text())


class DialogScadenzaCertificato(_Dialogo):
    def __init__(self, parent, persona_id, nome, scadenza_attuale):
        super().__init__(parent, "Scadenza certificato",
                         f"Scrivi la nuova scadenza del certificato medico di {nome}, "
                         "oppure sceglila dal calendario.")
        self.persona_id = persona_id
        self.data = CampoData(scadenza_attuale)
        self.form.addRow("Scade il", self.data)
        self.data.metti_a_fuoco()

    def esegui(self):
        aggiorna_scadenza_certificato(self.persona_id, self.data.valore())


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
    def __init__(self, parent, persona_id, nome, stagione, quote, rata_proposta=None):
        """quote: lista di (numero rata, nome) che si possono registrare ora (la fornisce quote_possibili)."""
        super().__init__(
            parent, "Nuovo bonifico",
            f"Bonifico di {nome} per la stagione {etichetta_stagione(stagione)}. Le rate vanno registrate in ordine. "
            "«Altro» serve per un pagamento non dovuto all'abbonamento che vuoi solo ricordare: se ne possono "
            "registrare quanti si vuole.",
        )
        self.persona_id = persona_id
        self.stagione = stagione
        self.rata = QComboBox()
        for numero, testo in quote:
            self.rata.addItem(testo, numero)
        indice = self.rata.findData(rata_proposta) if rata_proposta is not None else -1
        self.rata.setCurrentIndex(max(indice, 0))
        self.data = CampoData(None)  # oggi
        self.etichetta = QLineEdit()
        self.etichetta.setPlaceholderText("Facoltativa, per riconoscere il bonifico")
        self.form.addRow("Quota", self.rata)
        self.form.addRow("Data del bonifico", self.data)
        self.form.addRow("Etichetta", self.etichetta)
        self.data.metti_a_fuoco()

    def esegui(self):
        aggiungi_bonifico(self.persona_id, self.stagione, self.rata.currentData(), self.data.valore(),
                          self.etichetta.text())


class DialogModificaBonifico(_Dialogo):
    def __init__(self, parent, bonifico_id, quota, stagione, data_attuale, etichetta_attuale):
        super().__init__(
            parent, "Modifica bonifico",
            f"{quota} della stagione {etichetta_stagione(stagione)}.",
        )
        self.bonifico_id = bonifico_id
        self.data = CampoData(data_attuale)
        self.etichetta = QLineEdit(etichetta_attuale or "")
        self.etichetta.setPlaceholderText("Facoltativa, per riconoscere il bonifico")
        self.form.addRow("Data del bonifico", self.data)
        self.form.addRow("Etichetta", self.etichetta)
        self.data.metti_a_fuoco()

    def esegui(self):
        modifica_bonifico(self.bonifico_id, self.data.valore(), self.etichetta.text())