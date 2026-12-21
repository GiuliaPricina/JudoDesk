"""Finestra principale: ricerca, lista delle persone e pannello di dettaglio con tutte le operazioni."""
from datetime import date

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QColor, QFont, QFontMetrics
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox, QToolButton,
    QListWidget, QListWidgetItem, QListView, QLabel, QSplitter, QFrame, QPushButton, QScrollArea,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox,
)

import config
from config import COLORI_STATO, ORDINAMENTI
from database import (
    carica_persone, carica_dettaglio, tutti_i_nomi, stagioni_disponibili, quote_possibili,
    elimina_persona, elimina_bonifico, ErroreDati,
)
from dialoghi import (
    DialogNuovaPersona, DialogScadenzaCertificato, DialogAbbonamento,
    DialogBonifico, DialogModificaBonifico, DialogModificaNome, DialogImpostazioni, DialogEsporta,
)
from pagamenti import etichetta_stagione, stagione_di, scadenza_rata
from tema import PALETTE, stile
from utils import fmt, giorni_a_scadenza
from widgets import (
    DelegatoPersona, RUOLO_CERT, RUOLO_DA_PAGARE, ICONA_DIMENSIONE,
    icona_lente, icona_piu, icona_x, icona_freccia, icona_modifica, icona_ingranaggio, icona_download,
)


RIGHE_VISIBILI = 8          # oltre questo numero di righe la tabella dei bonifici scorre


def _px(n):
    """Una misura fissa (in px) in proporzione alla dimensione dei caratteri scelta nelle impostazioni."""
    return round(n * config.fattore_font())


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JudoDesk")
        self.resize(1120, 740)

        # Stato della persona mostrata nel dettaglio
        self.nome_persona = ""
        self.cognome_persona = ""
        self.persona_id = None
        self.nome_completo = ""
        self.scadenza_iso = None
        self.pag = None       # risultato di stato_pagamento
        self.quote = []       # righe (Riga) della tabella dei pagamenti mostrata
        self.crescente = True  # direzione dell'ordinamento (la imposta la barra in alto)
        self._bottoni_modifica = []  # pulsanti taccuino+penna (si ridimensionano con i caratteri)
        self._ordine_corrente = None

        centrale = QWidget()
        self.setCentralWidget(centrale)
        root = QVBoxLayout(centrale)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._crea_header())

        corpo = QWidget()
        corpo.setObjectName("corpo")
        lay = QVBoxLayout(corpo)
        lay.setContentsMargins(20, 16, 20, 20)
        lay.setSpacing(14)

        self.split = QSplitter()
        self.split.setChildrenCollapsible(False)
        self.split.setHandleWidth(12)
        self.split.addWidget(self._crea_lista())
        self.split.addWidget(self._crea_dettaglio())
        self.split.setStretchFactor(0, 0)  # allargando la finestra cresce solo il dettaglio
        self.split.setStretchFactor(1, 1)
        lay.addWidget(self.split, 1)
        root.addWidget(corpo, 1)

        # --- Collegamenti ---
        self.btn_impostazioni.clicked.connect(self.apri_impostazioni)
        self.btn_download.clicked.connect(self.apri_esportazione)
        self.ricerca.textChanged.connect(lambda _: self.aggiorna_lista())
        self.ordinamento.activated.connect(self._scelto_ordinamento)
        self.btn_direzione.clicked.connect(self._inverti_direzione)
        self.lista.currentItemChanged.connect(self.mostra_dettaglio)

        self.btn_nuova.clicked.connect(self.nuova_persona)
        self.btn_elimina_persona.clicked.connect(self.elimina_persona_selezionata)
        self.btn_nome.clicked.connect(self.modifica_nome)
        self.btn_scadenza.clicked.connect(self.aggiorna_scadenza)
        self.btn_abbonamento.clicked.connect(self.cambia_abbonamento)
        self.combo_stagione.currentIndexChanged.connect(lambda _: self._ricarica_dettaglio())
        self.btn_aggiungi.clicked.connect(self.aggiungi_bonifico)
        self.btn_modifica.clicked.connect(self.modifica_bonifico)
        self.btn_elimina.clicked.connect(self.elimina_bonifico_selezionato)
        self.tab_bonifici.itemSelectionChanged.connect(self._aggiorna_pulsanti)

        self._applica_dimensioni()
        self.aggiorna_lista()
        # la lista parte larga quanto serve per il nome più lungo; si può comunque allargare trascinando il bordo
        self.split.setSizes([self.colonna_lista.minimumWidth(), 10000])

    # ------------------------------------------------------------------
    # Costruzione dell'interfaccia
    # ------------------------------------------------------------------
    def _bottone(self, testo, ruolo=None):
        b = QPushButton(testo)
        b.setCursor(Qt.PointingHandCursor)
        if ruolo:
            b.setProperty("ruolo", ruolo)
        return b

    def _strumento(self, icona, tooltip):
        """Pulsante con la sola icona, per la barra blu."""
        b = QToolButton()
        b.setObjectName("strumento")
        b.setIcon(icona)
        b.setIconSize(ICONA_DIMENSIONE)
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(tooltip)
        return b

    def _applica_dimensioni(self):
        """Imposta le grandezze fisse (barra, pulsanti, tabella) in proporzione ai caratteri scelti."""
        self.header.setFixedHeight(_px(76))
        for b in (self.btn_nuova, self.btn_impostazioni, self.btn_download):
            b.setFixedSize(_px(42), _px(42))
        self.btn_direzione.setFixedSize(_px(40), _px(40))
        for b in self._bottoni_modifica:
            b.setFixedSize(_px(42), _px(42))
        self.ricerca.setMinimumWidth(_px(140))
        self.ricerca.setMaximumWidth(_px(230))
        self.tab_bonifici.horizontalHeader().setFixedHeight(_px(40))
        self.tab_bonifici.verticalHeader().setDefaultSectionSize(_px(44))

    def _bottone_modifica(self, tooltip):
        """Pulsante quadrato con il disegno di un taccuino con una penna."""
        b = QToolButton()
        b.setObjectName("modifica")
        self._bottoni_modifica.append(b)
        b.setIcon(icona_modifica(PALETTE["ACCENTO"]))
        b.setIconSize(ICONA_DIMENSIONE)
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(tooltip)
        return b

    def _card(self):
        """Riquadro bianco arrotondato. Ritorna (frame, layout verticale interno)."""
        frame = QFrame()
        frame.setObjectName("card")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        return frame, lay

    def _titolo_sezione(self, testo):
        l = QLabel(testo.upper())
        l.setObjectName("titoloSezione")
        return l

    def _crea_header(self):
        """Fascia blu in alto: a sinistra gli strumenti (nuova persona, ordinamento, ricerca, impostazioni, download),
        a destra il nome dell'applicazione."""
        header = QFrame()
        self.header = header
        header.setObjectName("header")
        header.setFixedHeight(76)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(20, 0, 26, 0)
        lay.setSpacing(16)

        # + nuova persona
        self.btn_nuova = QToolButton()
        self.btn_nuova.setObjectName("cerchioPiu")
        self.btn_nuova.setFixedSize(42, 42)
        self.btn_nuova.setIcon(icona_piu(PALETTE["ACCENTO_SCURO"]))
        self.btn_nuova.setIconSize(ICONA_DIMENSIONE)
        self.btn_nuova.setCursor(Qt.PointingHandCursor)
        self.btn_nuova.setToolTip("Nuova persona")

        # ordinamento + freccia crescente/decrescente
        self.ordinamento = QComboBox()
        self.ordinamento.setObjectName("ordinamento")
        self.ordinamento.addItems(list(ORDINAMENTI))
        self.ordinamento.setToolTip("Ordina le persone per")
        self.ordinamento.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self._ordine_corrente = self.ordinamento.currentText()
        self.crescente = ORDINAMENTI[self._ordine_corrente]

        self.btn_direzione = QToolButton()
        self.btn_direzione.setObjectName("direzione")
        self.btn_direzione.setFixedSize(40, 40)
        self.btn_direzione.setIconSize(ICONA_DIMENSIONE)
        self.btn_direzione.setCursor(Qt.PointingHandCursor)
        self._aggiorna_icona_direzione()

        gruppo_ordine = QHBoxLayout()
        gruppo_ordine.setSpacing(2)
        gruppo_ordine.addWidget(self.ordinamento)
        gruppo_ordine.addWidget(self.btn_direzione)

        # ricerca: lente a sinistra, x per svuotare a destra (compare solo se c'è del testo)
        self.ricerca = QLineEdit()
        self.ricerca.setObjectName("ricerca")
        self.ricerca.setPlaceholderText("Cerca")
        self.ricerca.addAction(icona_lente("#dbe5fa"), QLineEdit.LeadingPosition)
        azione_x = self.ricerca.addAction(icona_x("#dbe5fa"), QLineEdit.TrailingPosition)
        azione_x.setVisible(False)
        azione_x.triggered.connect(self.ricerca.clear)
        self.ricerca.textChanged.connect(lambda testo: azione_x.setVisible(bool(testo)))
        self.ricerca.setMinimumWidth(140)
        self.ricerca.setMaximumWidth(230)

        # impostazioni (ingranaggio) e download del PDF
        self.btn_impostazioni = self._strumento(icona_ingranaggio("#ffffff"), "Impostazioni")
        self.btn_download = self._strumento(icona_download("#ffffff"), "Scarica un PDF")

        lay.addWidget(self.btn_nuova)
        lay.addLayout(gruppo_ordine)
        lay.addWidget(self.ricerca, 1)
        lay.addWidget(self.btn_impostazioni)
        lay.addWidget(self.btn_download)
        lay.addStretch(1)

        titolo = QLabel("JudoDesk")
        titolo.setObjectName("titoloApp")
        lay.addWidget(titolo)
        return header

    def _crea_lista(self):
        """Riquadro con la lista delle persone e il conteggio."""
        card, l = self._card()
        l.setContentsMargins(8, 10, 8, 10)
        self.lista = QListWidget()
        self.lista.setItemDelegate(DelegatoPersona(self.lista))
        self.lista.setMouseTracking(True)
        self.lista.setResizeMode(QListView.Adjust)  # le righe si adattano alla larghezza della lista, anche quando cambia
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.lista.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        l.addWidget(self.lista, 1)
        self.l_conteggio = QLabel("")
        self.l_conteggio.setObjectName("secondario")
        self.l_conteggio.setAlignment(Qt.AlignCenter)
        l.addWidget(self.l_conteggio)
        self.colonna_lista = card
        return card

    def _crea_dettaglio(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        interno = QWidget()
        interno.setObjectName("dettaglioInterno")
        v = QVBoxLayout(interno)
        v.setContentsMargins(0, 0, 6, 0)
        v.setSpacing(12)

        # --- Intestazione: nome, ultima modifica, elimina persona ---
        card, lay = self._card()
        riga = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(2)
        self.l_nome = QLabel("Nessuna persona selezionata")
        self.l_nome.setObjectName("nomeGrande")
        self.l_modifica = QLabel("")
        self.l_modifica.setObjectName("secondario")
        col.addWidget(self.l_nome)
        col.addWidget(self.l_modifica)
        self.btn_nome = self._bottone_modifica("Modifica nome e cognome")
        self.btn_elimina_persona = self._bottone("Elimina persona", "pericolo")
        riga.addLayout(col, 1)
        riga.addWidget(self.btn_nome, 0, Qt.AlignTop)
        riga.addWidget(self.btn_elimina_persona, 0, Qt.AlignTop)
        lay.addLayout(riga)
        v.addWidget(card)

        # --- Certificato medico e abbonamento, sulla stessa riga ---
        riga_card = QHBoxLayout()
        riga_card.setSpacing(12)

        card, lay = self._card()
        intest = QHBoxLayout()
        intest.addWidget(self._titolo_sezione("Certificato medico"), 1)
        self.btn_scadenza = self._bottone_modifica("Aggiorna la scadenza del certificato")
        intest.addWidget(self.btn_scadenza)
        lay.addLayout(intest)
        self.l_scadenza = QLabel("-")
        self.l_scadenza.setObjectName("valore")
        self.l_stato = QLabel("")
        lay.addWidget(self.l_scadenza)
        lay.addWidget(self.l_stato)
        lay.addStretch(1)
        riga_card.addWidget(card, 1)

        card, lay = self._card()
        intest = QHBoxLayout()
        intest.addWidget(self._titolo_sezione("Abbonamento"), 1)
        self.btn_abbonamento = self._bottone_modifica("Cambia il tipo di abbonamento")
        intest.addWidget(self.btn_abbonamento)
        lay.addLayout(intest)
        self.l_tipo = QLabel("-")
        self.l_tipo.setObjectName("valore")
        self.l_tipo_info = QLabel("")
        self.l_tipo_info.setObjectName("secondario")
        self.l_tipo_info.setWordWrap(True)
        lay.addWidget(self.l_tipo)
        lay.addWidget(self.l_tipo_info)
        lay.addStretch(1)
        riga_card.addWidget(card, 1)

        v.addLayout(riga_card)

        # --- Pagamenti ---
        card, lay = self._card()
        riga = QHBoxLayout()
        riga.addWidget(self._titolo_sezione("Pagamenti"), 1)
        lbl = QLabel("Stagione")
        lbl.setObjectName("secondario")
        self.combo_stagione = QComboBox()  # lo riempie _popola_stagioni quando si sceglie una persona
        riga.addWidget(lbl)
        riga.addWidget(self.combo_stagione)
        lay.addLayout(riga)

        self.l_pagamento = QLabel("")
        self.l_pagamento.setObjectName("valore")
        self.l_pagamento.setWordWrap(True)
        lay.addWidget(self.l_pagamento)

        self.tab_bonifici = QTableWidget(0, 5)
        self.tab_bonifici.setHorizontalHeaderLabels(["Quota", "Scadenza", "Bonifico del", "Etichetta", "Stato"])
        self.tab_bonifici.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tab_bonifici.horizontalHeader().setFixedHeight(_px(40))
        self.tab_bonifici.verticalHeader().setVisible(False)
        self.tab_bonifici.verticalHeader().setDefaultSectionSize(_px(44))
        self.tab_bonifici.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tab_bonifici.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tab_bonifici.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tab_bonifici.setShowGrid(False)
        self.tab_bonifici.setFocusPolicy(Qt.NoFocus)
        lay.addWidget(self.tab_bonifici)

        pulsanti = QHBoxLayout()
        pulsanti.setSpacing(8)
        self.btn_aggiungi = self._bottone("+  Aggiungi bonifico", "primario")
        self.btn_modifica = self._bottone("Modifica bonifico")
        self.btn_elimina = self._bottone("Elimina bonifico", "pericolo")
        pulsanti.addWidget(self.btn_aggiungi)
        pulsanti.addWidget(self.btn_modifica)
        pulsanti.addWidget(self.btn_elimina)
        pulsanti.addStretch(1)
        lay.addLayout(pulsanti)
        v.addWidget(card)

        v.addStretch(1)
        scroll.setWidget(interno)
        return scroll

    # ------------------------------------------------------------------
    # Lista
    # ------------------------------------------------------------------
    def apri_impostazioni(self):
        if DialogImpostazioni(self).exec():
            self._applica_impostazioni()

    def apri_esportazione(self):
        DialogEsporta(self).exec()

    def _applica_impostazioni(self):
        """Dopo aver cambiato le impostazioni: caratteri, grandezze, colori della lista e controlli dei pagamenti."""
        QApplication.instance().setStyleSheet(stile(config.dimensione_font()))
        self._applica_dimensioni()
        self.lista.scheduleDelayedItemsLayout()   # le righe della lista cambiano altezza con i caratteri
        self.aggiorna_lista()                     # ricalcola la larghezza, i colori (preavviso) e i ritardi (rate)
        self.split.setSizes([self.colonna_lista.minimumWidth(), 10000])

    def _aggiorna_icona_direzione(self):
        self.btn_direzione.setIcon(icona_freccia(self.crescente, "#ffffff"))
        self.btn_direzione.setToolTip(
            "Ordine crescente (clic per invertire)" if self.crescente else "Ordine decrescente (clic per invertire)")

    def _scelto_ordinamento(self, indice):
        """L'utente ha scelto una voce del menu: se è un ordinamento diverso riparte dalla sua direzione
        iniziale; in ogni caso si torna in cima alla lista."""
        nome = self.ordinamento.itemText(indice)
        if nome != self._ordine_corrente:
            self._ordine_corrente = nome
            self.crescente = ORDINAMENTI[nome]
            self._aggiorna_icona_direzione()
        self.aggiorna_lista(in_cima=True)

    def _inverti_direzione(self):
        self.crescente = not self.crescente
        self._aggiorna_icona_direzione()
        self.aggiorna_lista(in_cima=True)

    def _adatta_larghezza_lista(self):
        """La lista non può essere più stretta di quanto serve per leggere il nome più lungo del database
        (calcolato su tutte le persone, anche quelle nascoste dalla ricerca). Si può comunque allargare."""
        nomi = tutti_i_nomi()
        self.lista.ensurePolished()
        font = QFont(self.lista.font())
        font.setBold(True)  # la riga selezionata è in grassetto: è la più larga
        metrica = QFontMetrics(font)
        testo = max((metrica.horizontalAdvance(n) for n in nomi), default=0)
        # + pallino e margini della riga + margini del riquadro (8+8, bordo 2) + barra di scorrimento
        larghezza = testo + DelegatoPersona.LARGHEZZA_EXTRA + 18 + 18 + 6
        self.colonna_lista.setMinimumWidth(max(larghezza, 200))

    def aggiorna_lista(self, seleziona_id=None, in_cima=False):
        """Ricarica la lista (con ricerca, ordinamento e direzione scelti). Dopo il ricaricamento resta
        selezionata la persona 'seleziona_id' (o quella che era già selezionata), se è ancora presente.
        Con in_cima=True la lista torna a mostrare l'inizio."""
        self._adatta_larghezza_lista()
        target = seleziona_id if seleziona_id is not None else self.persona_id
        self.lista.blockSignals(True)
        self.lista.clear()
        riga_target = 0
        for i, (id_, nome, cognome, _, scadenza, stato_pag) in enumerate(
                carica_persone(self.ricerca.text(), self.ordinamento.currentText(), self.crescente)):
            item = QListWidgetItem(f"{cognome} {nome}")
            item.setData(Qt.UserRole, (id_, nome, cognome))

            # Rettangolo rosso se il certificato è scaduto o non è stato inserito, giallo se sta per scadere
            giorni = giorni_a_scadenza(scadenza)
            if giorni is None or giorni < 0:
                cert = "scaduto"
            elif giorni <= config.giorni_preavviso():
                cert = "in_scadenza"
            else:
                cert = None
            item.setData(RUOLO_CERT, cert)
            # Pallino pieno se c'è un pagamento da fare oppure se il tipo di abbonamento non è stato inserito
            item.setData(RUOLO_DA_PAGARE, stato_pag != "ok")

            info = []
            if giorni is None:
                info.append("Certificato non inserito")
            elif giorni < 0:
                info.append("Certificato scaduto")
            elif cert == "in_scadenza":
                info.append("Certificato in scadenza")
            info.append({"ok": "Pagamenti in regola", "ritardo": "Pagamenti da fare",
                         "senza_abbonamento": "Abbonamento non inserito"}[stato_pag])
            item.setToolTip("\n".join(info))

            self.lista.addItem(item)
            if id_ == target:
                riga_target = i
        self.lista.blockSignals(False)

        n = self.lista.count()
        self.l_conteggio.setText("Nessuna persona" if n == 0 else "1 persona" if n == 1 else f"{n} persone")
        if n:
            self.lista.setCurrentRow(riga_target)  # emette currentItemChanged -> mostra_dettaglio
            self.lista.scrollToItem(self.lista.currentItem())
            if in_cima:
                self.lista.scrollToTop()
        else:
            self.mostra_dettaglio(None)

    # ------------------------------------------------------------------
    # Dettaglio
    # ------------------------------------------------------------------
    def mostra_dettaglio(self, item, _prev=None):
        nuovo = item.data(Qt.UserRole)[0] if item is not None else None
        cambiata = nuovo != self.persona_id
        self.persona_id = nuovo
        # Cambiando persona si torna alla stagione corrente; dopo una modifica resta quella che si stava guardando
        self._popola_stagioni(mantieni=not cambiata)
        self._ricarica_dettaglio()

    def _popola_stagioni(self, mantieni):
        """Riempie il menu delle stagioni: dalla corrente fino a quella in cui la persona è stata creata."""
        precedente = self.combo_stagione.currentData() if mantieni else None
        corrente = stagione_di(date.today())
        self.combo_stagione.blockSignals(True)
        self.combo_stagione.clear()
        if self.persona_id is not None:
            for st in stagioni_disponibili(self.persona_id):
                self.combo_stagione.addItem(etichetta_stagione(st) + (" (corrente)" if st == corrente else ""), st)
            indice = self.combo_stagione.findData(precedente) if precedente is not None else -1
            self.combo_stagione.setCurrentIndex(max(indice, 0))
        self.combo_stagione.blockSignals(False)

    def _stagione_scelta(self):
        return self.combo_stagione.currentData()

    def _ricarica_dettaglio(self):
        if self.persona_id is None:
            self.nome_completo = ""
            self.nome_persona = ""
            self.cognome_persona = ""
            self.scadenza_iso = None
            self.pag = None
            self.quote = []
            self.l_nome.setText("Nessuna persona selezionata")
            self.l_modifica.setText("")
            self.l_scadenza.setText("-")
            self.l_stato.setText("")
            self.l_tipo.setText("-")
            self.l_tipo_info.setText("")
            self.l_pagamento.setText("")
            self.tab_bonifici.setRowCount(0)
            self.tab_bonifici.setVisible(False)
            self._aggiorna_pulsanti()
            return

        nome, cognome, creazione, modifica, scadenza, pag = carica_dettaglio(self.persona_id, self._stagione_scelta())
        self.nome_completo = f"{nome} {cognome}"
        self.nome_persona, self.cognome_persona = nome, cognome
        self.scadenza_iso = scadenza
        self.pag = pag
        self.l_nome.setText(self.nome_completo)
        self.l_modifica.setText(f"Creata il {fmt(creazione)}   ·   Ultima modifica: {fmt(modifica)}")
        self.l_scadenza.setText(fmt(scadenza) if scadenza else "Non inserito")
        self._mostra_stato_certificato(scadenza)
        # La scheda "Abbonamento" mostra sempre il tipo attuale, qualunque stagione si stia guardando
        self.l_tipo.setText(pag["tipo_attuale"] or "Non inserito")
        self.l_tipo_info.setText(self._info_abbonamento(pag["tipo_attuale"]))
        self._mostra_pagamenti(pag)
        self._aggiorna_pulsanti()

    def _info_abbonamento(self, tipo):
        """Riga di spiegazione sotto il tipo di abbonamento (con le scadenze della stagione corrente)."""
        if tipo is None:
            return "Imposta il tipo per poter controllare i pagamenti"
        corrente = stagione_di(date.today())
        scadenze = [scadenza_rata(corrente, n).strftime("%d/%m") for n in (1, 2, 3)]
        if tipo == "Annuale":
            return f"Un solo bonifico, entro il {scadenza_rata(corrente, 0).strftime('%d/%m')}"
        return "3 rate: " + " · ".join(scadenze)

    def _mostra_stato_certificato(self, scadenza):
        giorni = giorni_a_scadenza(scadenza)
        if giorni is None:
            self._colora(self.l_stato, "Certificato non inserito", PALETTE["ERRORE"])
        elif giorni < 0:
            self._colora(self.l_stato, "Certificato scaduto", PALETTE["ERRORE"])
        elif giorni <= config.giorni_preavviso():
            quando = "Scade oggi" if giorni == 0 else "Scade domani" if giorni == 1 else f"In scadenza tra {giorni} giorni"
            self._colora(self.l_stato, quando, PALETTE["ATTENZIONE"])
        else:
            self._colora(self.l_stato, "Certificato valido", PALETTE["OK"])

    def _colora(self, label, testo, colore):
        label.setText(testo)
        label.setStyleSheet(f"color:{colore}; font-weight:700;")

    def _mostra_pagamenti(self, pag):
        """Tabella dei bonifici della stagione scelta. Stagione corrente: quote dovute (con stato) e bonifici
        'altro'. Stagioni passate: solo l'elenco dei bonifici registrati."""
        if not pag["corrente"]:
            colore = PALETTE["TESTO2"]
        elif pag["tipo_attuale"] is None:
            colore = PALETTE["ATTENZIONE"]
        else:
            colore = PALETTE["ERRORE"] if pag["in_ritardo"] else PALETTE["OK"]
        self._colora(self.l_pagamento, pag["messaggio"], colore)

        self.quote = list(pag["righe"])
        self.tab_bonifici.clearSelection()
        self.tab_bonifici.setRowCount(len(self.quote))
        self.tab_bonifici.setVisible(bool(self.quote))
        for r, riga in enumerate(self.quote):
            celle = [
                riga.quota,
                riga.scadenza.strftime("%d/%m/%Y") if riga.scadenza else "-",
                fmt(riga.data),
                riga.etichetta or "-",
                riga.stato,
            ]
            for c, testo in enumerate(celle):
                cella = QTableWidgetItem(testo)
                if c == 4:
                    cella.setForeground(QColor(COLORI_STATO[riga.stato]))
                    f = cella.font()
                    f.setBold(True)
                    cella.setFont(f)
                self.tab_bonifici.setItem(r, c, cella)
        visibili = min(len(self.quote), RIGHE_VISIBILI)
        self.tab_bonifici.setFixedHeight(_px(40) + _px(44) * visibili + 4)

    def _quota_selezionata(self):
        """La Riga selezionata nella tabella dei pagamenti, oppure None."""
        righe = self.tab_bonifici.selectionModel().selectedRows()
        if not righe or righe[0].row() >= len(self.quote):
            return None
        return self.quote[righe[0].row()]

    def _aggiorna_pulsanti(self):
        ha_persona = self.persona_id is not None
        ha_abbonamento = ha_persona and self.pag is not None and self.pag["tipo_attuale"] is not None
        riga = self._quota_selezionata() if ha_persona else None
        self.btn_elimina_persona.setEnabled(ha_persona)
        self.btn_nome.setEnabled(ha_persona)
        self.btn_scadenza.setEnabled(ha_persona)
        self.btn_abbonamento.setEnabled(ha_persona)
        self.btn_abbonamento.setToolTip("Cambia il tipo di abbonamento" if ha_abbonamento else "Imposta l'abbonamento")
        self.combo_stagione.setEnabled(ha_persona)
        self.btn_aggiungi.setEnabled(ha_persona)  # "Altro" si può sempre registrare
        self.btn_modifica.setEnabled(bool(riga and riga.id is not None))
        self.btn_elimina.setEnabled(bool(riga and riga.id is not None))

    # ------------------------------------------------------------------
    # Azioni dell'utente
    # ------------------------------------------------------------------
    def _dopo_modifica(self):
        """Ricarica lista e dettaglio (l'ultima modifica e gli stati si aggiornano)."""
        self.aggiorna_lista(seleziona_id=self.persona_id)

    def _conferma(self, titolo, testo, etichetta_ok):
        box = QMessageBox(QMessageBox.Question, titolo, testo, parent=self)
        ok = box.addButton(etichetta_ok, QMessageBox.DestructiveRole)
        annulla = box.addButton("Annulla", QMessageBox.RejectRole)
        box.setDefaultButton(annulla)
        box.exec()
        return box.clickedButton() is ok

    def nuova_persona(self):
        dlg = DialogNuovaPersona(self)
        if dlg.exec():
            # azzera la ricerca, così la nuova persona è sicuramente visibile
            self.ricerca.blockSignals(True)
            self.ricerca.clear()
            self.ricerca.blockSignals(False)
            self.aggiorna_lista(seleziona_id=dlg.nuovo_id)

    def elimina_persona_selezionata(self):
        if self.persona_id is None:
            return
        if not self._conferma(
            "Elimina persona",
            f"Eliminare definitivamente {self.nome_completo}?\n\n"
            "Verranno eliminati anche tutti i suoi bonifici. L'operazione non si può annullare.",
            "Elimina",
        ):
            return
        try:
            elimina_persona(self.persona_id)
        except ErroreDati as e:
            QMessageBox.warning(self, "Operazione non consentita", str(e))
            return
        self.persona_id = None
        self.aggiorna_lista()

    def modifica_nome(self):
        if self.persona_id is None:
            return
        if DialogModificaNome(self, self.persona_id, self.nome_persona, self.cognome_persona).exec():
            self._dopo_modifica()

    def aggiorna_scadenza(self):
        if self.persona_id is None:
            return
        if DialogScadenzaCertificato(self, self.persona_id, self.nome_completo, self.scadenza_iso).exec():
            self._dopo_modifica()

    def cambia_abbonamento(self):
        if self.persona_id is None:
            return
        tipo = self.pag["tipo"] if self.pag else None
        attuale = None if tipo is None else (tipo == "Annuale")
        if DialogAbbonamento(self, self.persona_id, self.nome_completo, attuale).exec():
            self._dopo_modifica()

    def aggiungi_bonifico(self):
        if self.persona_id is None:
            return
        stagione = self._stagione_scelta()
        quote = quote_possibili(self.persona_id, stagione)
        riga = self._quota_selezionata()
        proposta = riga.rata if riga is not None and riga.id is None else None  # una quota non ancora pagata selezionata
        if DialogBonifico(self, self.persona_id, self.nome_completo, stagione, quote, proposta).exec():
            self._dopo_modifica()

    def modifica_bonifico(self):
        riga = self._quota_selezionata()
        if self.persona_id is None or riga is None or riga.id is None:
            return
        dlg = DialogModificaBonifico(self, riga.id, riga.quota, self._stagione_scelta(), riga.data, riga.etichetta)
        if dlg.exec():
            self._dopo_modifica()

    def elimina_bonifico_selezionato(self):
        riga = self._quota_selezionata()
        if self.persona_id is None or riga is None or riga.id is None:
            return
        descrizione = f"{riga.quota.lower()} del {fmt(riga.data)}"
        if riga.etichetta:
            descrizione += f" («{riga.etichetta}»)"
        if not self._conferma(
            "Elimina bonifico",
            f"Eliminare il bonifico {descrizione} di {self.nome_completo}?",
            "Elimina",
        ):
            return
        try:
            elimina_bonifico(riga.id)
        except ErroreDati as e:
            QMessageBox.warning(self, "Operazione non consentita", str(e))
            return
        self._dopo_modifica()