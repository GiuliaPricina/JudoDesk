"""Finestre di dialogo per inserire e modificare i dati.

Ogni dialogo esegue la sua operazione sul database quando si preme "Salva".
Se l'operazione non è consentita (ErroreDati) mostra l'avviso e resta aperto,
così l'utente può correggere senza ricominciare.
"""
import os
from datetime import date

from PySide6.QtCore import Qt, QSize, QStandardPaths, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QComboBox, QDialogButtonBox, QMessageBox,
    QRadioButton, QFileDialog, QPushButton, QScrollArea, QWidget, QFrame,
)

import config
import esporta

from database import (
    ErroreDati, aggiungi_persona, modifica_nome_persona, aggiorna_scadenza_certificato,
    imposta_abbonamento, aggiungi_bonifico, modifica_bonifico, stagioni_con_dati,
)
from pagamenti import etichetta_stagione, stagione_di
from utils import leggi_giorno_mese
from widgets import CampoData


class _AreaScorrevole(QScrollArea):
    """Area che si allarga quanto serve al contenuto, ma non oltre lo schermo: se non basta, scorre."""

    def __init__(self, contenuto, larghezza_minima):
        super().__init__()
        self.larghezza_minima = larghezza_minima  # larghezza che avrà il contenuto: serve a contare le righe dei testi a capo
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        contenuto.setObjectName("dettaglioInterno")  # sfondo trasparente (vedi tema.py)
        self.setWidget(contenuto)

    def sizeHint(self):
        contenuto = self.widget()
        barra = self.verticalScrollBar().sizeHint().width()
        larghezza = max(self.larghezza_minima, contenuto.minimumSizeHint().width() + barra)
        if contenuto.hasHeightForWidth():
            altezza = contenuto.heightForWidth(larghezza - barra)
        else:
            altezza = contenuto.sizeHint().height()
        schermo = (self.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        # il resto della finestra (titolo, testo, pulsanti, margini) occupa circa 210 px con i caratteri normali
        # e un po' di più con quelli grandi
        massimo = int(schermo.height() * 0.92) - round(135 + 80 * config.fattore_font())
        altezza = max(220, min(altezza, massimo))
        return QSize(larghezza, altezza)


class _Dialogo(QDialog):
    """Base comune: titolo, descrizione, un form per i campi e i pulsanti Salva/Annulla.
    Con colonne=2 i campi sono su due colonne affiancate (self.form e self.form2), per le finestre alte."""

    def __init__(self, parent, titolo, descrizione="", colonne=1, proporzioni=(1, 1)):
        super().__init__(parent)
        self.setWindowTitle(titolo)
        self.setModal(True)
        self.setMinimumWidth(560 if colonne == 1 else 800)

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
        if colonne == 1:
            lay.addLayout(self.form)
        else:
            self.form2 = QFormLayout()
            self.form2.setSpacing(14)
            self.form2.setVerticalSpacing(16)
            # se non c'è abbastanza spazio (caratteri molto grandi) l'etichetta passa sopra al suo campo
            self.form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            self.form2.setRowWrapPolicy(QFormLayout.WrapLongRows)
            contenuto = QWidget()
            riga = QHBoxLayout(contenuto)
            riga.setContentsMargins(0, 0, 0, 0)
            riga.setSpacing(48)
            riga.addLayout(self.form, proporzioni[0])
            riga.addLayout(self.form2, proporzioni[1])
            riga.setAlignment(self.form, Qt.AlignTop)
            riga.setAlignment(self.form2, Qt.AlignTop)
            lay.addWidget(_AreaScorrevole(contenuto, 800 - 60))  # 60 = margini a destra e a sinistra

        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        salva = box.button(QDialogButtonBox.Save)
        salva.setText("Salva")
        salva.setProperty("ruolo", "primario")
        self.pulsante_salva = salva
        box.button(QDialogButtonBox.Cancel).setText("Annulla")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        lay.addSpacing(6)
        lay.addWidget(box)

    def showEvent(self, evento):
        super().showEvent(evento)
        self._adatta()  # ricalcola l'altezza dei testi su più righe
        self._dentro_lo_schermo(centra=True)

    def riadatta(self):
        """Ricalcola la dimensione dopo che righe o testi sono cambiati, restando dentro lo schermo."""
        self._adatta()
        self._dentro_lo_schermo(centra=False)

    def _adatta(self):
        """Dà alla finestra la dimensione che serve al contenuto (adjustSize di Qt la limiterebbe a 2/3 dello schermo)."""
        misure = self.sizeHint().expandedTo(self.minimumSizeHint())
        if self.layout() is not None and self.layout().hasHeightForWidth():
            misure.setHeight(self.layout().totalHeightForWidth(misure.width()))
        schermo = (self.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        self.resize(misure.boundedTo(QSize(schermo.width() - 40, schermo.height() - 40)))

    def _dentro_lo_schermo(self, centra):
        """Centra la finestra su quella principale (se richiesto) e la tiene tutta dentro lo schermo."""
        schermo = (self.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        g = self.frameGeometry()
        if centra and self.parentWidget() is not None:
            g.moveCenter(self.parentWidget().frameGeometry().center())
        g.moveLeft(max(schermo.left(), min(g.left(), schermo.right() - g.width() + 1)))
        g.moveTop(max(schermo.top(), min(g.top(), schermo.bottom() - g.height() + 1)))
        self.move(g.topLeft())

    def esegui(self):
        raise NotImplementedError

    def accept(self):
        try:
            if self.esegui() is False:  # l'operazione è stata annullata dall'utente: il dialogo resta aperto
                return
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


class DialogImpostazioni(_Dialogo):
    """Cadenze delle rate, dimensione dei caratteri e giorni di preavviso del certificato."""

    DIMENSIONI = [("Piccola", 13), ("Normale", 15), ("Grande", 17), ("Molto grande", 20), ("Enorme", 24)]

    def __init__(self, parent):
        super().__init__(parent, "Impostazioni", "Le modifiche si applicano subito e restano salvate.",
                         colonne=2, proporzioni=(2, 3))

        # colonna di sinistra: scadenza delle rate
        self.form.addRow(self._sezione("Scadenza delle rate"))
        self.rate = []
        for n, (mese, giorno) in enumerate(config.scadenze_rate(), start=1):
            campo = QLineEdit()
            campo.setPlaceholderText("gg/mm")
            self.rate.append(campo)
            self.form.addRow(f"Rata {n}", campo)
        self.form.addRow(self._nota("Scrivi giorno e mese, per esempio 01/12. Le rate vanno in ordine di data "
                                    "durante la stagione (da settembre ad agosto)."))
        self.form.addRow(self._nota("L'abbonamento annuale scade all'inizio della stagione, il 1° settembre."))

        # colonna di destra: aspetto e certificato medico
        self.form2.addRow(self._sezione("Aspetto"))
        self.font = QComboBox()
        self.font.setSizeAdjustPolicy(QComboBox.AdjustToContents)  # il testo non deve restare tagliato
        self.font.setMinimumContentsLength(16)  # spazio per «Molto grande (20 px)»: il menu non va mai ristretto
        for nome, px in self.DIMENSIONI:
            self.font.addItem(f"{nome} ({px} px)", px)
        self.form2.addRow("Caratteri", self.font)

        self.form2.addRow(self._sezione("Certificato medico"))
        self.preavviso = QLineEdit()
        self.form2.addRow("Giorni di preavviso", self.preavviso)
        self.form2.addRow(self._nota("Il certificato risulta «in scadenza» quando mancano questi giorni o meno."))

        ripristina = QPushButton("Ripristina i valori predefiniti")
        ripristina.setMinimumHeight(round(46 * config.fattore_font()))  # non farlo schiacciare dal form
        ripristina.clicked.connect(lambda: self._riempi(config.PREDEFINITE))
        self.form2.addRow(ripristina)

        self._riempi({"scadenze_rate": config.scadenze_rate(), "dimensione_font": config.dimensione_font(),
                      "giorni_preavviso": config.giorni_preavviso()})

    def _sezione(self, testo):
        l = QLabel(testo.upper())
        l.setObjectName("sezione")
        return l

    def _nota(self, testo):
        l = QLabel(testo)
        l.setObjectName("secondario")
        l.setWordWrap(True)
        return l

    def _riempi(self, valori):
        for campo, (mese, giorno) in zip(self.rate, valori["scadenze_rate"]):
            campo.setText(f"{giorno:02d}/{mese:02d}")
        px = valori["dimensione_font"]
        indice = self.font.findData(px)
        if indice < 0:  # una dimensione non tra quelle proposte (per esempio scritta a mano nel file)
            self.font.addItem(f"Personalizzata ({px} px)", px)
            indice = self.font.count() - 1
        self.font.setCurrentIndex(indice)
        self.preavviso.setText(str(valori["giorni_preavviso"]))

    def esegui(self):
        scadenze = []
        for n, campo in enumerate(self.rate, start=1):
            mese_giorno = leggi_giorno_mese(campo.text())
            if mese_giorno is None:
                raise ErroreDati(f"La scadenza della rata {n} non è valida. Scrivila come giorno/mese, per esempio 01/12.")
            scadenze.append(mese_giorno)
        if not config.scadenze_valide(scadenze):
            raise ErroreDati("Le rate devono susseguirsi in ordine di data durante la stagione (da settembre ad agosto): "
                             "la prima prima della seconda e la seconda prima della terza.")
        minimo, massimo = config.LIMITI_PREAVVISO
        try:
            giorni = int(self.preavviso.text().strip())
        except ValueError:
            giorni = None
        if giorni is None or not minimo <= giorni <= massimo:
            raise ErroreDati(f"I giorni di preavviso devono essere un numero tra {minimo} e {massimo}, per esempio 30.")
        config.imposta(scadenze_rate=scadenze, dimensione_font=self.font.currentData(), giorni_preavviso=giorni)


class DialogEsporta(_Dialogo):
    """Sceglie la stagione e cosa scaricare, poi salva un PDF."""

    def __init__(self, parent):
        super().__init__(parent, "Scarica PDF", "Scegli la stagione da scaricare.")
        self.corrente = stagione_di(date.today())
        self.pulsante_salva.setText("Scarica PDF")

        self.stagione = QComboBox()
        for st in stagioni_con_dati():
            self.stagione.addItem(etichetta_stagione(st) + (" (corrente)" if st == self.corrente else ""), st)
        self.form.addRow("Stagione", self.stagione)

        # i bonifici nel PDF si possono ordinare per persona o per data (non serve per i certificati)
        self.ordine = QComboBox()
        self.ordine.addItem("Per persona (alfabetico)", "persona")
        self.ordine.addItem("Per data (dal più vecchio)", "data")
        self.form.addRow("Ordina i bonifici", self.ordine)

        # per la stagione corrente ci sono due modalità
        self.r_certificati = QRadioButton("Certificati medici: scaduti e in scadenza")
        self.r_bonifici = QRadioButton("Bonifici della stagione e persone in ritardo")
        self.r_certificati.setChecked(True)
        self.form.addRow(self.r_certificati)
        self.form.addRow(self.r_bonifici)

        self.spiegazione = QLabel()
        self.spiegazione.setObjectName("secondario")
        self.spiegazione.setWordWrap(True)
        self.form.addRow(self.spiegazione)

        self.stagione.currentIndexChanged.connect(self._aggiorna)
        self.r_certificati.toggled.connect(self._aggiorna)
        self._aggiorna()

    def _stagione_corrente(self):
        return self.stagione.currentData() == self.corrente

    def _aggiorna(self, *_):
        corrente = self._stagione_corrente()
        self.r_certificati.setVisible(corrente)
        self.r_bonifici.setVisible(corrente)
        self.form.setRowVisible(self.ordine, not (corrente and self.r_certificati.isChecked()))
        if corrente and self.r_certificati.isChecked():
            testo = ("Due elenchi: le persone con il certificato scaduto (con la data di scadenza) e quelle con il "
                     f"certificato in scadenza entro {config.giorni_preavviso()} giorni (con la data e i giorni che mancano).")
        elif corrente:
            testo = ("Tutti i bonifici della stagione (persona, quota, data ed etichetta) e, in una pagina a parte, "
                     "le persone in ritardo con i pagamenti e di cosa.")
        else:
            testo = "Tutti i bonifici della stagione: persona, quota, data ed etichetta."
        self.spiegazione.setText(testo)
        QTimer.singleShot(0, self.riadatta)  # la finestra segue le righe mostrate o nascoste e il testo a capo

    def esegui(self):
        stagione = self.stagione.currentData()
        nome = f"{stagione}-{stagione + 1}"
        ordine = self.ordine.currentData()
        oggi = date.today().isoformat()  # nel nome del file c'è anche il giorno in cui il PDF viene creato
        if self._stagione_corrente() and self.r_certificati.isChecked():
            nome_file, crea = f"Certificati_{oggi}.pdf", esporta.pdf_certificati
        elif self._stagione_corrente():
            nome_file = f"Bonifici_e_ritardi_{nome}_{oggi}.pdf"
            crea = lambda p: esporta.pdf_bonifici(p, stagione, con_ritardi=True, ordine=ordine)
        else:
            nome_file = f"Bonifici_{nome}_{oggi}.pdf"
            crea = lambda p: esporta.pdf_bonifici(p, stagione, ordine=ordine)

        cartella = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation) or os.path.expanduser("~")
        percorso, _ = QFileDialog.getSaveFileName(self, "Salva il PDF", os.path.join(cartella, nome_file), "PDF (*.pdf)")
        if not percorso:
            return False  # annullato: il dialogo resta aperto
        if not percorso.lower().endswith(".pdf"):
            percorso += ".pdf"
        try:
            crea(percorso)
        except OSError as e:
            raise ErroreDati(f"Non è stato possibile salvare il file: {e}")
        if not os.path.exists(percorso) or os.path.getsize(percorso) == 0:
            raise ErroreDati("Non è stato possibile salvare il file. Scegli un'altra cartella.")

        box = QMessageBox(QMessageBox.Information, "PDF salvato", f"Il PDF è stato salvato in:\n{percorso}", parent=self)
        apri = box.addButton("Apri il PDF", QMessageBox.AcceptRole)
        box.addButton("Chiudi", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is apri:
            QDesktopServices.openUrl(QUrl.fromLocalFile(percorso))