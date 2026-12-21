"""Piccole funzioni di formattazione per mostrare le date."""
import re
from datetime import date


def fmt(iso):
    """Da '2026-12-01' a '01/12/2026' ('-' se la data manca o non è valida)."""
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return "-"


def giorni_a_scadenza(iso):
    """Giorni da oggi alla data (negativi se è passata). None se la data manca o non è valida."""
    try:
        return (date.fromisoformat(iso) - date.today()).days
    except (TypeError, ValueError):
        return None


def testo_data(d):
    """Da un oggetto date a 'gg/mm/aaaa'."""
    return d.strftime("%d/%m/%Y")


def leggi_data(testo):
    """Legge una data scritta a mano e ritorna un oggetto date, oppure None se non è valida.
    Accetta gg/mm/aaaa con qualsiasi separatore (/ - . spazio), anni a 2 o 4 cifre, cifre attaccate
    (15032027, 150327) e anche il formato aaaa-mm-gg."""
    parti = [p for p in re.split(r"\D+", (testo or "").strip()) if p]
    if len(parti) == 1 and len(parti[0]) in (6, 8):  # cifre attaccate
        s = parti[0]
        parti = [s[:2], s[2:4], s[4:]]
    if len(parti) != 3:
        return None
    try:
        if len(parti[0]) == 4:                       # aaaa-mm-gg
            anno, mese, giorno = (int(p) for p in parti)
        else:                                        # gg/mm/aaaa
            giorno, mese, anno = (int(p) for p in parti)
            if len(parti[2]) <= 2:                   # anno a 2 cifre: 27 -> 2027
                anno += 2000
            elif len(parti[2]) != 4:
                return None
        if not 1900 <= anno <= 2100:
            return None
        return date(anno, mese, giorno)
    except ValueError:
        return None


def leggi_giorno_mese(testo):
    """Legge 'gg/mm' scritto a mano (anche 1/9, 01-09, 1.9, 0109) e ritorna (mese, giorno), oppure None.
    Il 29 febbraio non è ammesso: non esiste ogni anno."""
    parti = [p for p in re.split(r"\D+", (testo or "").strip()) if p]
    if len(parti) == 1 and len(parti[0]) in (3, 4):  # cifre attaccate: 0109, 109
        s = parti[0]
        parti = [s[:-2], s[-2:]]
    if len(parti) != 2 or not all(len(p) <= 2 for p in parti):
        return None
    giorno, mese = int(parti[0]), int(parti[1])
    try:
        date(2001, mese, giorno)  # 2001 non è bisestile
    except ValueError:
        return None
    return mese, giorno