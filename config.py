"""Impostazioni e costanti dell'applicazione.

Le impostazioni che l'utente può cambiare dall'ingranaggio nella barra blu (cadenze delle rate,
dimensione dei caratteri, giorni di preavviso) sono salvate in 'impostazioni.json' accanto al database.
Il resto del programma le legge con le funzioni scadenze_rate(), dimensione_font() e giorni_preavviso():
così un cambiamento vale subito, senza riavviare.
"""
import json
import os
import sys

# Il database e le impostazioni stanno accanto al programma (o all'.exe una volta impacchettato)
BASE_DIR = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "persone.db")
IMPOSTAZIONI_PATH = os.path.join(BASE_DIR, "impostazioni.json")

# --- Impostazioni modificabili ---
FONT_BASE = 15  # dimensione dei caratteri su cui è disegnata l'interfaccia (px)

PREDEFINITE = {
    # Scadenze delle 3 rate come (mese, giorno): settembre, dicembre, marzo (dell'anno solare successivo).
    # La "stagione" inizia sempre il 1° settembre: dal 1/9/2026 al 31/8/2027 è la stagione 2026/2027.
    "scadenze_rate": [[9, 1], [12, 1], [3, 1]],
    "dimensione_font": FONT_BASE,   # px del testo normale
    "giorni_preavviso": 30,         # giorni prima della scadenza in cui il certificato risulta "in scadenza"
}

LIMITI_FONT = (11, 26)
LIMITI_PREAVVISO = (0, 365)

_impostazioni = {k: (list(map(list, v)) if isinstance(v, list) else v) for k, v in PREDEFINITE.items()} # copia di PREDEFINITE che può essere modificata senza toccare PREDEFINITE


def ordine_nella_stagione(mese, giorno):
    # se mese oltre agosto allora restituisce 0 (altrimenti  +1)
    return (0 if mese >= 9 else 1, mese, giorno)


def scadenze_valide(scadenze):
    """controllo sulle 3 coppie di scadenze: ordinate e nei limiti del calendario.
    Il 29 febbraio non è ammesso (non esiste ogni anno)."""
    giorni_nel_mese = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    try:
        if len(scadenze) != 3:
            return False
        for mese, giorno in scadenze:
            if not (isinstance(mese, int) and isinstance(giorno, int)):
                return False
            if not (1 <= mese <= 12 and 1 <= giorno <= giorni_nel_mese[mese - 1]):
                return False
        ordine = [ordine_nella_stagione(m, g) for m, g in scadenze]
        return ordine[0] < ordine[1] < ordine[2]
    except (TypeError, ValueError):
        return False


def _valide(dati):
    """Controlla un dizionario di impostazioni: ritorna solo i valori accettabili."""
    buone = {}
    if scadenze_valide(dati.get("scadenze_rate", [])):
        buone["scadenze_rate"] = [[int(m), int(g)] for m, g in dati["scadenze_rate"]]
    f = dati.get("dimensione_font")
    if isinstance(f, int) and not isinstance(f, bool) and LIMITI_FONT[0] <= f <= LIMITI_FONT[1]:
        buone["dimensione_font"] = f
    p = dati.get("giorni_preavviso")
    if isinstance(p, int) and not isinstance(p, bool) and LIMITI_PREAVVISO[0] <= p <= LIMITI_PREAVVISO[1]:
        buone["giorni_preavviso"] = p
    return buone


def carica_impostazioni():
    """Legge impostazioni.json (se manca o è rovinato si usano i valori predefiniti)."""
    _impostazioni.update({k: (list(map(list, v)) if isinstance(v, list) else v) for k, v in PREDEFINITE.items()}) # ripristino dati
    try:
        with open(IMPOSTAZIONI_PATH, encoding="utf-8") as f:
            dati = json.load(f) # apre json
        if isinstance(dati, dict):
            _impostazioni.update(_valide(dati)) # aggiorna
    except (OSError, ValueError):
        pass


def salva_impostazioni():
    with open(IMPOSTAZIONI_PATH, "w", encoding="utf-8") as f:
        json.dump(_impostazioni, f, indent=2, ensure_ascii=False)


def imposta(scadenze_rate=None, dimensione_font=None, giorni_preavviso=None):
    """I tre parametri hanno valore predefinito None: questo permette di modificare anche una sola impostazione senza dover specificare le altre."""
    nuove = {}
    if scadenze_rate is not None:
        nuove["scadenze_rate"] = [list(x) for x in scadenze_rate]
    if dimensione_font is not None:
        nuove["dimensione_font"] = dimensione_font
    if giorni_preavviso is not None:
        nuove["giorni_preavviso"] = giorni_preavviso
    _impostazioni.update(_valide(nuove))
    salva_impostazioni()


def scadenze_rate():
    """[(mese, giorno), ...] delle 3 rate."""
    return [tuple(x) for x in _impostazioni["scadenze_rate"]]


def dimensione_font():
    return _impostazioni["dimensione_font"]


def fattore_font():
    """Di quanto sono ingranditi (o ridotti) i caratteri rispetto al disegno originale."""
    return _impostazioni["dimensione_font"] / FONT_BASE


def giorni_preavviso():
    return _impostazioni["giorni_preavviso"]


carica_impostazioni()

# --- Interfaccia ---
COLORI_STATO = {
    "Pagato": "#1e8449",
    "Da pagare": "#7f8c8d",
    "In ritardo": "#c0392b",
    "Scaduto": "#c0392b",
}

# Modi in cui si può ordinare la lista delle persone, con la direzione iniziale di ciascuno.
# Crescente = A-Z / scadenza più vicina prima / modifica più vecchia prima.
# Il pulsante freccia nella barra inverte la direzione.
ORDINAMENTI = {
    "Alfabetico": True,
    "Scadenza certificato": True,
    "Ultima modifica": False,   # all'inizio si vedono le modifiche più recenti
    "Scadenza bonifico": True,
}