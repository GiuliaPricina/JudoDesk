"""Logica dei pagamenti: stagioni, scadenze delle rate e controllo dei bonifici.

Numero rata di un bonifico:
  0 = abbonamento annuale     1, 2, 3 = prima, seconda, terza rata
  4 = "altro": pagamento non dovuto all'abbonamento che si vuole solo ricordare (se ne possono avere quanti si vuole)
"""
from datetime import date
from typing import NamedTuple, Optional

import config

RATA_ANNUALE = 0
RATA_ALTRO = 4


def stagione_di(d):
    """Anno di inizio della stagione a cui appartiene la data d."""
    return d.year if d.month >= 9 else d.year - 1


def etichetta_stagione(s):
    return f"{s}/{s + 1}"


def scadenza_rata(stagione, n):
    """Data di scadenza della rata n (1..3) della stagione, secondo le cadenze impostate dall'utente.
    Per n = 0 (abbonamento annuale) è l'inizio della stagione, il 1° settembre."""
    if n == RATA_ANNUALE:
        return date(stagione, 9, 1)
    mese, giorno = config.scadenze_rate()[n - 1]
    anno = stagione if mese >= 9 else stagione + 1
    return date(anno, mese, giorno)


def nome_quota(rata):
    """Nome mostrato per il numero di rata: 'Annuale', 'Rata 1', ..., 'Altro'."""
    if rata == RATA_ANNUALE:
        return "Annuale"
    if rata == RATA_ALTRO:
        return "Altro"
    return f"Rata {rata}"


class Riga(NamedTuple):
    """Una riga della tabella dei pagamenti di una stagione."""
    id: Optional[int]          # id del bonifico (None se la quota non è ancora stata pagata)
    rata: int                  # 0 annuale, 1-3 rate, 4 altro
    quota: str                 # nome mostrato ("Annuale", "Rata 1", "Altro")
    scadenza: Optional[date]   # scadenza della quota (None per "Altro")
    data: Optional[str]        # data del bonifico (ISO) oppure None se non ancora pagata
    etichetta: str             # testo libero facoltativo ("" se manca)
    stato: str                 # "Pagato", "Da pagare", "In ritardo", "Scaduto"


def stato_pagamento(con, persona_id, oggi=None, stagione=None):
    """Situazione dei pagamenti di una persona in una stagione (di default quella corrente).

    Stagione corrente: si controlla che i bonifici dovuti siano stati fatti.
      - annuale: se manca il bonifico annuale è sempre "Scaduto" (la scadenza è l'inizio della stagione)
      - a rate: se oggi > data3 devono esserci le rate 1, 2 e 3; altrimenti se oggi > data2 le rate 1 e 2;
        altrimenti se oggi > data1 la rata 1
    Stagioni passate: sono solo uno storico, si mostrano i bonifici registrati senza controlli
    (il tipo di abbonamento può essere cambiato da una stagione all'altra).
    I bonifici "altro" sono sempre solo mostrati, non influiscono sui ritardi.

    Ritorna un dizionario con:
      tipo         -> tipo della stagione mostrata: "Annuale", "A rate" o None
                      (stagione corrente: quello impostato sulla persona; passate: dedotto dai bonifici)
      tipo_attuale -> tipo di abbonamento impostato ora sulla persona ("Annuale", "A rate" o None)
      stagione     -> anno di inizio della stagione mostrata
      corrente     -> True se è la stagione corrente
      righe        -> lista di Riga
      in_ritardo   -> True se manca almeno un pagamento già dovuto (solo stagione corrente)
      prossima     -> scadenza (date) del primo pagamento ancora da fare, oppure None
      messaggio    -> testo riassuntivo
    """
    oggi = oggi or date.today()
    corrente = stagione_di(oggi)
    s = stagione if stagione is not None else corrente

    p = con.execute("SELECT annuale FROM persone WHERE id=?", (persona_id,)).fetchone()
    annuale = None if p is None else p[0]
    tipo_attuale = None if annuale is None else ("Annuale" if annuale else "A rate")

    registrati = con.execute(
        "SELECT id, rata, data, etichetta FROM bonifici WHERE persona_id=? AND stagione=? ORDER BY rata, data, id",
        (persona_id, s),
    ).fetchall()

    if s < corrente:
        return _storico(s, tipo_attuale, registrati)
    return _corrente(s, tipo_attuale, annuale, registrati, oggi)


def _riga_registrata(id_, rata, data, etichetta, scadenza=None):
    return Riga(id_, rata, nome_quota(rata), scadenza, data, etichetta or "", "Pagato")


def _storico(s, tipo_attuale, registrati):
    """Stagione passata: elenco dei bonifici registrati."""
    # nello storico non si mostrano le scadenze: le cadenze possono essere cambiate nel tempo
    righe = [_riga_registrata(i, r, d, e) for i, r, d, e in registrati]
    rate_presenti = {r for _, r, _, _ in registrati if r != RATA_ALTRO}
    if RATA_ANNUALE in rate_presenti:
        tipo = "Annuale"
    elif rate_presenti:
        tipo = "A rate"
    else:
        tipo = None

    if not righe:
        msg = f"Nessun bonifico registrato nella stagione {etichetta_stagione(s)}"
    elif tipo == "Annuale":
        msg = f"Stagione {etichetta_stagione(s)}: abbonamento annuale"
    elif tipo == "A rate":
        msg = f"Stagione {etichetta_stagione(s)}: abbonamento a rate"
    else:
        msg = f"Stagione {etichetta_stagione(s)}: solo altri pagamenti"
    return {"tipo": tipo, "tipo_attuale": tipo_attuale, "stagione": s, "corrente": False, "righe": righe,
            "in_ritardo": False, "prossima": None, "messaggio": msg}


def _corrente(s, tipo_attuale, annuale, registrati, oggi):
    """Stagione corrente: controllo dei bonifici dovuti."""
    per_rata = {r: (i, d, e) for i, r, d, e in registrati if r != RATA_ALTRO}
    altri = [_riga_registrata(i, r, d, e) for i, r, d, e in registrati if r == RATA_ALTRO]
    risultato = {"tipo": tipo_attuale, "tipo_attuale": tipo_attuale, "stagione": s, "corrente": True}

    if annuale is None:
        # nessun abbonamento: si mostrano solo i bonifici registrati
        righe = [_riga_registrata(i, r, d, e, None if r == RATA_ALTRO else scadenza_rata(s, r)) for i, r, d, e in registrati]
        return {**risultato, "righe": righe, "in_ritardo": False, "prossima": None,
                "messaggio": "Nessun abbonamento registrato"}

    righe = []
    in_ritardo_rate = []
    prossima = None

    if annuale:
        scad = scadenza_rata(s, RATA_ANNUALE)  # inizio della stagione
        id_, data, et = per_rata.get(RATA_ANNUALE, (None, None, ""))
        if data:
            stato = "Pagato"
        elif scad <= oggi:   # all'inizio della stagione l'annuale non pagato è già "scaduto"
            stato = "Scaduto"
        else:
            stato = "Da pagare"
        righe.append(Riga(id_, RATA_ANNUALE, "Annuale", scad, data, et or "", stato))
        in_ritardo = stato == "Scaduto"
        if not data:
            prossima = scad
        if in_ritardo:
            msg = f"Abbonamento annuale SCADUTO: manca il bonifico per la stagione {etichetta_stagione(s)}"
        else:
            msg = f"Abbonamento annuale in regola (stagione {etichetta_stagione(s)})"
    else:
        for n in (1, 2, 3):
            scad = scadenza_rata(s, n)
            id_, data, et = per_rata.get(n, (None, None, ""))
            if data:
                stato = "Pagato"
            elif oggi > scad:    # la rata n è dovuta se oggi > data della rata n
                stato = "In ritardo"
                in_ritardo_rate.append(n)
            else:
                stato = "Da pagare"
            if not data and prossima is None:
                prossima = scad
            righe.append(Riga(id_, n, f"Rata {n}", scad, data, et or "", stato))
        in_ritardo = bool(in_ritardo_rate)
        if in_ritardo_rate:
            if len(in_ritardo_rate) == 1:
                msg = f"IN RITARDO con la rata {in_ritardo_rate[0]}"
            else:
                msg = "IN RITARDO con le rate " + ", ".join(str(n) for n in in_ritardo_rate)
        else:
            prossima_rata = next((r for r in righe if r.data is None), None)
            if prossima_rata:
                msg = f"In regola (prossima: {prossima_rata.quota.lower()} entro il {prossima_rata.scadenza.strftime('%d/%m/%Y')})"
            else:
                msg = "Tutte le rate pagate"

    return {**risultato, "righe": righe + altri, "in_ritardo": in_ritardo, "prossima": prossima, "messaggio": msg}