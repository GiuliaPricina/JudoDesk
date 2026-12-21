"""Creazione dei PDF (elenchi da stampare o archiviare).

Si usa Qt (QPdfWriter + QTextDocument), quindi non serve installare altro.
  - pdf_bonifici(...)    tutti i bonifici di una stagione; per la stagione corrente si può aggiungere
                         l'elenco delle persone in ritardo con i pagamenti
  - pdf_certificati(...) persone con il certificato medico scaduto e persone con il certificato in scadenza
"""
from datetime import date
from html import escape

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QFont, QPageLayout, QPageSize, QPdfWriter, QTextDocument

import config
from database import bonifici_stagione, certificati_da_segnalare, persone_in_ritardo
from pagamenti import etichetta_stagione
from tema import PALETTE
from utils import testo_data

RISOLUZIONE = 300  # punti per pollice del PDF


# --- Pezzi di HTML (Qt capisce un sottoinsieme semplice di HTML/CSS) ---
def _intestazione(titolo, sottotitolo):
    oggi = testo_data(date.today())
    return (
        f'<h1 style="color:{PALETTE["TESTO"]}; font-size:22pt; margin-bottom:0;">JudoDesk</h1>'
        f'<h2 style="color:{PALETTE["ACCENTO_SCURO"]}; font-size:15pt; margin-top:2px; margin-bottom:2px;">{escape(titolo)}</h2>'
        f'<p style="color:{PALETTE["TESTO2"]}; font-size:10pt; margin-top:0;">{escape(sottotitolo)} &nbsp;·&nbsp; generato il {oggi}</p>'
    )


def _sezione(titolo, nuova_pagina=False):
    salto = " page-break-before:always;" if nuova_pagina else ""
    return (f'<h3 style="color:{PALETTE["TESTO"]}; font-size:13pt; margin-top:18px; margin-bottom:6px;{salto}">'
            f'{escape(titolo)}</h3>')


def _vuoto(testo):
    return f'<p style="color:{PALETTE["TESTO2"]}; font-size:10pt;">{escape(testo)}</p>'


def _tabella(intestazioni, righe, larghezze):
    """Tabella con intestazione colorata e righe separate da una linea chiara."""
    celle_testata = "".join(
        f'<th align="left" width="{w}%" style="background-color:{PALETTE["ACCENTO_CHIARO"]}; color:{PALETTE["TESTO"]}; '
        f'border-bottom:1px solid {PALETTE["ACCENTO"]}; padding:5px;">{escape(t)}</th>'
        for t, w in zip(intestazioni, larghezze)
    )
    corpo = []
    for i, riga in enumerate(righe):
        sfondo = "#ffffff" if i % 2 == 0 else "#f6f8fc"
        celle = "".join(
            f'<td style="background-color:{sfondo}; border-bottom:1px solid {PALETTE["BORDO"]}; padding:5px;">'
            f'{escape(str(c))}</td>'
            for c in riga
        )
        corpo.append(f"<tr>{celle}</tr>")
    return (f'<table width="100%" cellspacing="0" cellpadding="0" style="font-size:10pt; border-collapse:collapse;">'
            f"<thead><tr>{celle_testata}</tr></thead>{''.join(corpo)}</table>")


def _persona(cognome, nome):
    return f"{cognome} {nome}"


def _scrivi_pdf(percorso, corpo_html, titolo):
    """Scrive il documento HTML in un PDF A4."""
    writer = QPdfWriter(percorso)
    writer.setResolution(RISOLUZIONE)
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageMargins(QMarginsF(16, 16, 16, 16), QPageLayout.Millimeter)
    writer.setTitle(titolo)
    writer.setCreator("JudoDesk")

    doc = QTextDocument()
    doc.setDefaultFont(QFont("Arial", 10))
    doc.setHtml(f'<html><body style="color:{PALETTE["TESTO"]};">{corpo_html}</body></html>')
    # Il documento ragiona in "pixel da schermo" (96 per pollice) e Qt li ingrandisce da solo alla
    # risoluzione del PDF: la pagina va quindi espressa in quelle unità.
    area = writer.pageLayout().paintRect(QPageLayout.Millimeter)
    doc.setPageSize(QSizeF(area.width() / 25.4 * 96, area.height() / 25.4 * 96))
    doc.print_(writer)


# --- I PDF ---
def pdf_bonifici(percorso, stagione, con_ritardi=False, ordine="persona"):
    """Tutti i bonifici della stagione: persona, quota, data ed etichetta (senza scadenze).
    ordine="persona" li elenca in ordine alfabetico di persona; ordine="data" dal più vecchio al più recente
    (in questo caso la data è la prima colonna).
    Con con_ritardi=True (ha senso solo per la stagione corrente) aggiunge, su una pagina a parte,
    l'elenco delle persone in ritardo con i pagamenti e di cosa."""
    nome_stagione = etichetta_stagione(stagione)
    bonifici = bonifici_stagione(stagione, ordine)

    html = _intestazione(f"Bonifici della stagione {nome_stagione}",
                         f"{len(bonifici)} bonifici registrati, ordinati per {'data' if ordine == 'data' else 'persona'}")
    if bonifici:
        html += _sezione("Bonifici registrati")
        if ordine == "data":
            righe = [(testo_data(date.fromisoformat(d)), _persona(c, n), quota, et or "-")
                     for c, n, quota, d, et in bonifici]
            html += _tabella(["Data", "Persona", "Quota", "Etichetta"], righe, [16, 34, 14, 36])
        else:
            righe = [(_persona(c, n), quota, testo_data(date.fromisoformat(d)), et or "-")
                     for c, n, quota, d, et in bonifici]
            html += _tabella(["Persona", "Quota", "Data", "Etichetta"], righe, [34, 14, 16, 36])
    else:
        html += _vuoto("Nessun bonifico registrato in questa stagione.")

    if con_ritardi:
        in_ritardo = persone_in_ritardo()
        html += _sezione(f"Persone in ritardo con i pagamenti ({len(in_ritardo)})", nuova_pagina=True)
        if in_ritardo:
            righe = [(_persona(c, n), ", ".join("Abbonamento annuale" if q == "Annuale" else q for q in quote))
                     for c, n, quote in in_ritardo]
            html += _tabella(["Persona", "In ritardo con"], righe, [40, 60])
        else:
            html += _vuoto("Nessuna persona è in ritardo con i pagamenti.")
    _scrivi_pdf(percorso, html, f"Bonifici {nome_stagione}")


def pdf_certificati(percorso):
    """Persone con il certificato medico scaduto (con la data) e persone con il certificato in scadenza
    (con la data e i giorni che mancano)."""
    scaduti, in_scadenza = certificati_da_segnalare()
    preavviso = config.giorni_preavviso()

    html = _intestazione("Certificati medici", f"Situazione al {testo_data(date.today())}")

    html += _sezione(f"Certificati scaduti ({len(scaduti)})")
    if scaduti:
        html += _tabella(["Persona", "Scaduto il"], [(_persona(c, n), testo_data(d)) for c, n, d in scaduti], [60, 40])
    else:
        html += _vuoto("Nessun certificato scaduto.")

    html += _sezione(f"Certificati in scadenza entro {preavviso} giorni ({len(in_scadenza)})")
    if in_scadenza:
        def quando(g):
            return "oggi" if g == 0 else "domani" if g == 1 else f"tra {g} giorni"
        html += _tabella(["Persona", "Scade il", "Scade"],
                         [(_persona(c, n), testo_data(d), quando(g)) for c, n, d, g in in_scadenza], [50, 25, 25])
    else:
        html += _vuoto("Nessun certificato in scadenza.")
    _scrivi_pdf(percorso, html, "Certificati medici")