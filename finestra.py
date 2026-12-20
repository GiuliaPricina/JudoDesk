"""Finestra principale: ricerca, lista delle persone e pannello di dettaglio con tutte le operazioni."""
from datetime import date

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QColor, QFont, QFontMetrics
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox, QToolButton,
    QListWidget, QListWidgetItem, QListView, QLabel, QSplitter, QFrame, QPushButton, QScrollArea,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox,
)

from config import COLORI_STATO, ORDINAMENTI, GIORNI_PREAVVISO
from database import carica_persone, carica_dettaglio, tutti_i_nomi, elimina_persona, elimina_bonifico, ErroreDati
from dialoghi import (
    DialogNuovaPersona, DialogScadenzaCertificato, DialogAbbonamento,
    DialogBonifico, DialogModificaBonifico, DialogModificaNome,
)
from pagamenti import etichetta_stagione, stagione_di
from tema import PALETTE
from utils import fmt, giorni_a_scadenza
from widgets import (
    PopupMenu, DelegatoPersona, RUOLO_CERT, RUOLO_DA_PAGARE, ICONA_DIMENSIONE,
    icona_lente, icona_piu, icona_x, icona_freccia, icona_modifica,
)


ALTEZZA_INTESTAZIONE = 40   # tabella dei bonifici
ALTEZZA_RIGA = 44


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
        self.quote = []       # [(rata, data_bonifico o None)] delle righe della tabella
        self.crescente = True  # direzione dell'ordinamento (la imposta la barra in alto)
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
        self.popup = PopupMenu(self)
        self.cerchio.clicked.connect(self.mostra_popup)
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

    def _bottone_modifica(self, tooltip):
        """Pulsante quadrato con il disegno di un taccuino con una penna."""
        b = QToolButton()
        b.setObjectName("modifica")
        b.setFixedSize(42, 42)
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
        """Fascia blu in alto: a sinistra gli strumenti (nuova persona, ordinamento, ricerca, cerchio),
        a destra il nome dell'applicazione."""
        header = QFrame()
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

        # cerchio con i pulsanti
        self.cerchio = QToolButton()
        self.cerchio.setObjectName("cerchio")
        self.cerchio.setFixedSize(42, 42)
        self.cerchio.setCursor(Qt.PointingHandCursor)

        lay.addWidget(self.btn_nuova)
        lay.addLayout(gruppo_ordine)
        lay.addWidget(self.ricerca, 1)
        lay.addWidget(self.cerchio)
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
        self.combo_stagione = QComboBox()
        corrente = stagione_di(date.today())
        for off, extra in ((0, " (corrente)"), (-1, ""), (-2, "")):
            self.combo_stagione.addItem(etichetta_stagione(corrente + off) + extra, corrente + off)
        riga.addWidget(lbl)
        riga.addWidget(self.combo_stagione)
        lay.addLayout(riga)

        self.l_pagamento = QLabel("")
        self.l_pagamento.setObjectName("valore")
        self.l_pagamento.setWordWrap(True)
        lay.addWidget(self.l_pagamento)

        self.tab_bonifici = QTableWidget(0, 4)
        self.tab_bonifici.setHorizontalHeaderLabels(["Quota", "Scadenza", "Bonifico del", "Stato"])
        self.tab_bonifici.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tab_bonifici.horizontalHeader().setFixedHeight(ALTEZZA_INTESTAZIONE)
        self.tab_bonifici.verticalHeader().setVisible(False)
        self.tab_bonifici.verticalHeader().setDefaultSectionSize(ALTEZZA_RIGA)
        self.tab_bonifici.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tab_bonifici.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tab_bonifici.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tab_bonifici.setShowGrid(False)
        self.tab_bonifici.setFocusPolicy(Qt.NoFocus)
        lay.addWidget(self.tab_bonifici)

        pulsanti = QHBoxLayout()
        pulsanti.setSpacing(8)
        self.btn_aggiungi = self._bottone("+  Aggiungi bonifico", "primario")
        self.btn_modifica = self._bottone("Modifica data")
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
    def mostra_popup(self):
        self.popup.adjustSize()
        pos = self.cerchio.mapToGlobal(QPoint(self.cerchio.width() - self.popup.width(), self.cerchio.height() + 4))
        self.popup.move(pos)
        self.popup.show()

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
        for i, (id_, nome, cognome, _, scadenza, da_pagare) in enumerate(
                carica_persone(self.ricerca.text(), self.ordinamento.currentText(), self.crescente)):
            item = QListWidgetItem(f"{cognome} {nome}")
            item.setData(Qt.UserRole, (id_, nome, cognome))

            giorni = giorni_a_scadenza(scadenza)
            if giorni is None:
                cert = None
            elif giorni < 0:
                cert = "scaduto"
            elif giorni <= GIORNI_PREAVVISO:
                cert = "in_scadenza"
            else:
                cert = None
            item.setData(RUOLO_CERT, cert)
            item.setData(RUOLO_DA_PAGARE, bool(da_pagare))

            info = []
            if cert == "scaduto":
                info.append("Certificato scaduto")
            elif cert == "in_scadenza":
                info.append("Certificato in scadenza")
            info.append("Pagamenti da fare" if da_pagare else "Pagamenti in regola")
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
        self.persona_id = item.data(Qt.UserRole)[0] if item is not None else None
        self._ricarica_dettaglio()

    def _stagione_scelta(self):
        return self.combo_stagione.currentData()

    def _ricarica_dettaglio(self):
        if self.persona_id is None:
            self.nome_completo = ""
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
            self._aggiorna_pulsanti()
            return

        nome, cognome, modifica, scadenza, pag = carica_dettaglio(self.persona_id, self._stagione_scelta())
        self.nome_completo = f"{nome} {cognome}"
        self.nome_persona, self.cognome_persona = nome, cognome
        self.scadenza_iso = scadenza
        self.pag = pag
        self.l_nome.setText(self.nome_completo)
        self.l_modifica.setText(f"Ultima modifica: {fmt(modifica)}")
        self.l_scadenza.setText(fmt(scadenza) if scadenza else "Non impostata")
        self._mostra_stato_certificato(scadenza)
        self.l_tipo.setText(pag["tipo"] or "Nessun abbonamento")
        self.l_tipo_info.setText(self._info_abbonamento(pag))
        self._mostra_pagamenti(pag)
        self._aggiorna_pulsanti()

    def _info_abbonamento(self, pag):
        """Riga di spiegazione sotto il tipo di abbonamento."""
        if pag["tipo"] is None:
            return "Imposta il tipo per poter registrare i bonifici"
        scadenze = [scad.strftime("%d/%m") for _, scad, _, _ in pag["righe"]]
        if pag["tipo"] == "Annuale":
            return f"Un solo bonifico, entro il {scadenze[0]}"
        return "3 rate: " + " · ".join(scadenze)

    def _mostra_stato_certificato(self, scadenza):
        giorni = giorni_a_scadenza(scadenza)
        if giorni is None:
            self._colora(self.l_stato, "Nessun certificato registrato", PALETTE["TESTO2"])
        elif giorni < 0:
            self._colora(self.l_stato, "Certificato scaduto", PALETTE["ERRORE"])
        elif giorni <= GIORNI_PREAVVISO:
            quando = "Scade oggi" if giorni == 0 else "Scade domani" if giorni == 1 else f"In scadenza tra {giorni} giorni"
            self._colora(self.l_stato, quando, PALETTE["ATTENZIONE"])
        else:
            self._colora(self.l_stato, "Certificato valido", PALETTE["OK"])

    def _colora(self, label, testo, colore):
        label.setText(testo)
        label.setStyleSheet(f"color:{colore}; font-weight:700;")

    def _mostra_pagamenti(self, pag):
        self.tab_bonifici.setRowCount(0)
        self.quote = []
        if pag["tipo"] is None:
            self._colora(self.l_pagamento, pag["messaggio"], PALETTE["TESTO2"])
            return
        self._colora(self.l_pagamento, pag["messaggio"],
                     PALETTE["ERRORE"] if pag["in_ritardo"] else PALETTE["OK"])

        righe = pag["righe"]
        self.tab_bonifici.setRowCount(len(righe))
        for r, (etichetta, scad, data_bonifico, stato) in enumerate(righe):
            rata = 0 if pag["tipo"] == "Annuale" else r + 1
            self.quote.append((rata, data_bonifico))
            celle = [etichetta, scad.strftime("%d/%m/%Y"), fmt(data_bonifico), stato]
            for c, testo in enumerate(celle):
                cella = QTableWidgetItem(testo)
                if c == 3:
                    cella.setForeground(QColor(COLORI_STATO[stato]))
                    f = cella.font()
                    f.setBold(True)
                    cella.setFont(f)
                self.tab_bonifici.setItem(r, c, cella)
        self.tab_bonifici.setFixedHeight(ALTEZZA_INTESTAZIONE + ALTEZZA_RIGA * len(righe) + 4)

    def _quota_selezionata(self):
        """(rata, data_bonifico o None) della riga selezionata nella tabella, oppure None."""
        righe = self.tab_bonifici.selectionModel().selectedRows()
        if not righe or righe[0].row() >= len(self.quote):
            return None
        return self.quote[righe[0].row()]

    def _aggiorna_pulsanti(self):
        ha_persona = self.persona_id is not None
        ha_abbonamento = ha_persona and self.pag is not None and self.pag["tipo"] is not None
        sel = self._quota_selezionata() if ha_persona else None
        self.btn_elimina_persona.setEnabled(ha_persona)
        self.btn_nome.setEnabled(ha_persona)
        self.btn_scadenza.setEnabled(ha_persona)
        self.btn_abbonamento.setEnabled(ha_persona)
        self.btn_abbonamento.setToolTip("Cambia il tipo di abbonamento" if ha_abbonamento else "Imposta l'abbonamento")
        self.combo_stagione.setEnabled(ha_persona)
        self.btn_aggiungi.setEnabled(ha_abbonamento)
        self.btn_modifica.setEnabled(bool(sel and sel[1]))
        self.btn_elimina.setEnabled(bool(sel and sel[1]))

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
        if self.persona_id is None or self.pag is None or self.pag["tipo"] is None:
            return
        # propone la prima quota ancora senza bonifico
        proposta = next((rata for rata, data in self.quote if data is None), self.quote[0][0])
        dlg = DialogBonifico(self, self.persona_id, self.nome_completo, self._stagione_scelta(),
                             self.pag["tipo"] == "Annuale", proposta)
        if dlg.exec():
            self._dopo_modifica()

    def modifica_bonifico(self):
        sel = self._quota_selezionata()
        if self.persona_id is None or not sel or not sel[1]:
            return
        rata, data = sel
        if DialogModificaBonifico(self, self.persona_id, self._stagione_scelta(), rata, data).exec():
            self._dopo_modifica()

    def elimina_bonifico_selezionato(self):
        sel = self._quota_selezionata()
        if self.persona_id is None or not sel or not sel[1]:
            return
        rata, data = sel
        nome_quota = "annuale" if rata == 0 else f"della rata {rata}"
        if not self._conferma(
            "Elimina bonifico",
            f"Eliminare il bonifico {nome_quota} del {fmt(data)} di {self.nome_completo}?",
            "Elimina",
        ):
            return
        try:
            elimina_bonifico(self.persona_id, self._stagione_scelta(), rata)
        except ErroreDati as e:
            QMessageBox.warning(self, "Operazione non consentita", str(e))
            return
        self._dopo_modifica()