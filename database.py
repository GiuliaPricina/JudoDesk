# Tutto ciò che riguarda il database SQLite: creazione tabelle, dati d'esempio e letture.
import sqlite3
from datetime import date, timedelta

from config import DB_PATH, GIORNI_PREAVVISO, IMPORTO_ANNUALE, IMPORTO_RATA
from pagamenti import stagione_di, scadenza_rata, stato_pagamento


# --- Creazione e dati d'esempio ---
def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS persone (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cognome TEXT NOT NULL,
            ultima_modifica TEXT,
            scadenza_certificato TEXT
        )""")
    # Un record per persona: annuale = 1 (abbonamento annuale) oppure 0 (a 3 rate)
    con.execute("""
        CREATE TABLE IF NOT EXISTS pagamenti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            persona_id INTEGER NOT NULL UNIQUE REFERENCES persone(id),
            annuale INTEGER NOT NULL CHECK (annuale IN (0, 1))
        )""")
    # Un record per ogni bonifico fatto.
    # stagione = anno di inizio stagione; rata = 0 per l'annuale, 1..3 per le rate
    con.execute("""
        CREATE TABLE IF NOT EXISTS bonifici (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            persona_id INTEGER NOT NULL REFERENCES persone(id),
            stagione INTEGER NOT NULL,
            rata INTEGER NOT NULL CHECK (rata BETWEEN 0 AND 3),
            data TEXT NOT NULL,
            importo REAL NOT NULL,
            UNIQUE (persona_id, stagione, rata)
        )""")

    _inserisci_persone_esempio(con)
    _inserisci_pagamenti_esempio(con)
    con.commit()
    con.close()


def _inserisci_persone_esempio(con):
    if con.execute("SELECT COUNT(*) FROM persone").fetchone()[0] != 0:
        return
    oggi = date.today()
    esempi = [
        ("Mario", "Rossi", oggi - timedelta(days=3), oggi + timedelta(days=200)),
        ("Giulia", "Bianchi", oggi - timedelta(days=10), oggi + timedelta(days=15)),
        ("Luca", "Verdi", oggi - timedelta(days=40), oggi - timedelta(days=20)),
        ("Anna", "Neri", oggi - timedelta(days=1), oggi + timedelta(days=365)),
        ("Paolo", "Ferrari", oggi - timedelta(days=7), oggi + timedelta(days=90)),
        ("Sara", "Russo", oggi - timedelta(days=22), oggi + timedelta(days=25)),
        ("Marco", "Esposito", oggi - timedelta(days=60), oggi - timedelta(days=100)),
        ("Elena", "Romano", oggi - timedelta(days=2), oggi + timedelta(days=310)),
        ("Davide", "Colombo", oggi - timedelta(days=15), oggi + timedelta(days=5)),
        ("Chiara", "Ricci", oggi - timedelta(days=5), oggi + timedelta(days=150)),
        ("Francesco", "Marino", oggi - timedelta(days=30), oggi - timedelta(days=3)),
        ("Valentina", "Greco", oggi - timedelta(days=9), oggi + timedelta(days=240)),
        ("Alessandro", "Bruno", oggi - timedelta(days=12), oggi + timedelta(days=28)),
        ("Martina", "Gallo", oggi - timedelta(days=4), oggi + timedelta(days=400)),
    ]
    con.executemany(
        "INSERT INTO persone (nome, cognome, ultima_modifica, scadenza_certificato) VALUES (?,?,?,?)",
        [(n, c, m.isoformat(), s.isoformat()) for n, c, m, s in esempi],
    )


def _inserisci_pagamenti_esempio(con):
    """Assegna un abbonamento (e dei bonifici d'esempio) alle persone che non ne hanno uno."""
    oggi = date.today()
    s = stagione_di(oggi)

    # (annuale?, bonifici fatti)
    #  - annuale: insieme di scostamenti di stagione pagati (0 = stagione corrente, -1 = precedente)
    #  - a rate:  insieme dei numeri di rata pagati nella stagione corrente
    scenari = [
        (True, {-1, 0}),     # annuale in regola
        (False, {1, 2, 3}),  # rate: paga tutto quello che è scaduto
        (True, {-1}),        # annuale scaduto (manca la stagione corrente)
        (False, {1}),        # rate: in ritardo con la rata 2
        (False, {2}),        # rate: in ritardo con la rata 1
        (True, {0}),         # annuale in regola
        (False, set()),      # rate: nessuna rata pagata
        (False, {1, 2}),     # rate in regola
        (True, set()),       # annuale mai pagato
    ]

    ids = [r[0] for r in con.execute("SELECT id FROM persone ORDER BY id")]
    for i, pid in enumerate(ids):
        if con.execute("SELECT 1 FROM pagamenti WHERE persona_id=?", (pid,)).fetchone():
            continue
        annuale, pagati = scenari[i % len(scenari)]
        con.execute("INSERT INTO pagamenti (persona_id, annuale) VALUES (?,?)", (pid, int(annuale)))
        ritardo_giorni = timedelta(days=(i * 2) % 6)  # il bonifico arriva qualche giorno dopo la scadenza

        if annuale:
            for off in pagati:
                stag = s + off
                data = min(scadenza_rata(stag, 1) + ritardo_giorni, oggi)
                con.execute(
                    "INSERT INTO bonifici (persona_id, stagione, rata, data, importo) VALUES (?,?,?,?,?)",
                    (pid, stag, 0, data.isoformat(), IMPORTO_ANNUALE),
                )
        else:
            for n in sorted(pagati):
                scad = scadenza_rata(s, n)
                if scad > oggi:
                    continue  # rata non ancora scaduta: niente bonifico d'esempio
                data = min(scad + ritardo_giorni, oggi)
                con.execute(
                    "INSERT INTO bonifici (persona_id, stagione, rata, data, importo) VALUES (?,?,?,?,?)",
                    (pid, s, n, data.isoformat(), IMPORTO_RATA),
                )


# --- Letture usate dall'interfaccia ---
def carica_persone(testo="", filtro="Tutti"): # Ritorna (id, nome, cognome, ultima_modifica, scadenza_certificato, pagamento_in_ritardo).
    oggi = date.today()
    limite = oggi + timedelta(days=GIORNI_PREAVVISO)
    sql = "SELECT id, nome, cognome, ultima_modifica, scadenza_certificato FROM persone WHERE (nome LIKE ? OR cognome LIKE ?)"
    params = [f"%{testo}%", f"%{testo}%"]
    if filtro == "Certificato valido":
        sql += " AND scadenza_certificato >= ?"
        params.append(oggi.isoformat())
    elif filtro == "In scadenza":
        sql += " AND scadenza_certificato BETWEEN ? AND ?"
        params += [oggi.isoformat(), limite.isoformat()]
    elif filtro == "Scaduto":
        sql += " AND scadenza_certificato < ?"
        params.append(oggi.isoformat())
    sql += " ORDER BY cognome, nome"

    con = sqlite3.connect(DB_PATH)
    risultato = []
    for riga in con.execute(sql, params).fetchall():
        ritardo = stato_pagamento(con, riga[0], oggi)["in_ritardo"]
        if filtro == "Pagamento in ritardo" and not ritardo:
            continue
        risultato.append((*riga, ritardo))
    con.close()
    return risultato


def carica_dettaglio(persona_id): # Ritorna (nome, cognome, ultima_modifica, scadenza_certificato, stato_pagamento).
    con = sqlite3.connect(DB_PATH)
    nome, cognome, modifica, scadenza = con.execute(
        "SELECT nome, cognome, ultima_modifica, scadenza_certificato FROM persone WHERE id=?", (persona_id,)
    ).fetchone()
    pag = stato_pagamento(con, persona_id)
    con.close()
    return nome, cognome, modifica, scadenza, pag