# Logica dei pagamenti: stagioni, scadenze delle rate e calcolo dei ritardi.
from datetime import date
from config import SCADENZE_RATE


def stagione_di(d): # Anno di inizio della stagione a cui appartiene la data d.
    return d.year if d.month >= 9 else d.year - 1


def etichetta_stagione(s):
    return f"{s}/{s + 1}"


def scadenza_rata(stagione, n): # Data di scadenza della rata n (1..3) della stagione. Per l'annuale si usa la rata 1.
    mese, giorno = SCADENZE_RATE[n - 1]
    anno = stagione if mese >= 9 else stagione + 1
    return date(anno, mese, giorno)


def stato_pagamento(con, persona_id, oggi=None):
    """Calcola la situazione dei pagamenti della stagione corrente.

    Ritorna un dizionario con:
      tipo       -> "Annuale", "A rate" oppure None se non c'è nessun abbonamento
      stagione   -> anno di inizio della stagione corrente
      righe      -> lista di (etichetta, scadenza, (data, importo) o None, stato)
      in_ritardo -> True se manca almeno un pagamento già scaduto
      messaggio  -> testo riassuntivo
    """
    oggi = oggi or date.today()
    s = stagione_di(oggi)
    p = con.execute("SELECT annuale FROM pagamenti WHERE persona_id=?", (persona_id,)).fetchone()
    if p is None:
        return {"tipo": None, "stagione": s, "righe": [], "in_ritardo": False,
                "messaggio": "Nessun abbonamento registrato"}

    annuale = bool(p[0])
    pagati = {
        rata: (data, importo)
        for rata, data, importo in con.execute(
            "SELECT rata, data, importo FROM bonifici WHERE persona_id=? AND stagione=?", (persona_id, s)
        )
    }

    # differenzia i due casi: annuale o a rate
    if annuale:
        return _stato_annuale(s, pagati, oggi)
    return _stato_a_rate(s, pagati, oggi)


def _stato_annuale(s, pagati, oggi):
    scad = scadenza_rata(s, 1)
    b = pagati.get(0)
    if b:
        stato = "Pagato"
    elif scad <= oggi:
        stato = "Scaduto"
    else:
        stato = "Da pagare"

    in_ritardo = stato == "Scaduto"
    if in_ritardo:
        msg = f"Abbonamento annuale SCADUTO: manca il bonifico per la stagione {etichetta_stagione(s)}"
    else:
        msg = f"Abbonamento annuale in regola (stagione {etichetta_stagione(s)})"
    return {"tipo": "Annuale", "stagione": s, "righe": [("Annuale", scad, b, stato)],
            "in_ritardo": in_ritardo, "messaggio": msg}


def _stato_a_rate(s, pagati, oggi):
    righe = []
    in_ritardo_rate = []
    prossima = None
    for n in (1, 2, 3):
        scad = scadenza_rata(s, n)
        b = pagati.get(n)
        if b:
            stato = "Pagato"
        elif scad <= oggi:
            stato = "In ritardo"
            in_ritardo_rate.append(n)
        else:
            stato = "Da pagare"
            if prossima is None:
                prossima = (n, scad)
        righe.append((f"Rata {n}", scad, b, stato))

    if in_ritardo_rate:
        if len(in_ritardo_rate) == 1:
            msg = f"IN RITARDO con la rata {in_ritardo_rate[0]}"
        else:
            msg = "IN RITARDO con le rate " + ", ".join(str(n) for n in in_ritardo_rate)
    elif prossima:
        msg = f"In regola (prossima: rata {prossima[0]} entro il {prossima[1].strftime('%d/%m/%Y')})"
    else:
        msg = "Tutte le rate pagate"
    return {"tipo": "A rate", "stagione": s, "righe": righe,
            "in_ritardo": bool(in_ritardo_rate), "messaggio": msg}