# Tutto ciò che riguarda il database SQLite: due sole tabelle, persone e bonifici
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta

from config import DB_PATH, GIORNI_PREAVVISO
from pagamenti import stagione_di, etichetta_stagione, scadenza_rata, stato_pagamento

# annuale: 1 = abbonamento annuale, 0 = a 3 rate, NULL = nessun abbonamento registrato
SQL_PERSONE = """
    CREATE TABLE IF NOT EXISTS persone (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        cognome TEXT NOT NULL,
        ultima_modifica TEXT,
        scadenza_certificato TEXT,
        annuale INTEGER CHECK (annuale IN (0, 1))
    )"""

# Un record per ogni bonifico fatto
# stagione = anno di inizio stagione; rata = 0 per l'annuale, 1..3 per le rate
SQL_BONIFICI = """
    CREATE TABLE IF NOT EXISTS bonifici (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        persona_id INTEGER NOT NULL REFERENCES persone(id),
        stagione INTEGER NOT NULL,
        rata INTEGER NOT NULL CHECK (rata BETWEEN 0 AND 3),
        data TEXT NOT NULL,
        UNIQUE (persona_id, stagione, rata)
    )"""


# --- Creazione, migrazione e dati d'esempio ---
def init_db():
    con = sqlite3.connect(DB_PATH)
    con.execute(SQL_PERSONE)
    con.execute(SQL_BONIFICI)

    # Gli abbonamenti d'esempio vanno solo alle persone d'esempio appena inserite:
    # una persona creata dall'utente senza abbonamento deve restare senza.
    if _inserisci_persone_esempio(con):
        _inserisci_pagamenti_esempio(con)
    con.commit()
    con.close()


def _inserisci_persone_esempio(con):  # inserisce gli esempi solo se non ci sono persone; ritorna True se li ha inseriti
    if con.execute("SELECT COUNT(*) FROM persone").fetchone()[0] != 0:
        return False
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
        ("Mario2", "Rossi", oggi - timedelta(days=3), oggi + timedelta(days=200)),
        ("Giulia2", "Bianchi", oggi - timedelta(days=10), oggi + timedelta(days=15)),
        ("Luca2", "Verdi", oggi - timedelta(days=40), oggi - timedelta(days=20)),
        ("Anna2", "Neri", oggi - timedelta(days=1), oggi + timedelta(days=365)),
        ("Paolo2", "Ferrari", oggi - timedelta(days=7), oggi + timedelta(days=90)),
        ("Sara2", "Russo", oggi - timedelta(days=22), oggi + timedelta(days=25)),
        ("Marco2", "Esposito", oggi - timedelta(days=60), oggi - timedelta(days=100)),
        ("Elena2", "Romano", oggi - timedelta(days=2), oggi + timedelta(days=310)),
        ("Davide2", "Colombo", oggi - timedelta(days=15), oggi + timedelta(days=5)),
        ("Chiara2", "Ricci", oggi - timedelta(days=5), oggi + timedelta(days=150)),
        ("Francesco2", "Marino", oggi - timedelta(days=30), oggi - timedelta(days=3)),
        ("Valentina2", "Greco", oggi - timedelta(days=9), oggi + timedelta(days=240)),
        ("Alessandro2", "Bruno", oggi - timedelta(days=12), oggi + timedelta(days=28)),
        ("Martina2", "Gallo", oggi - timedelta(days=4), oggi + timedelta(days=400)),
        ("Mario3", "Rossi", oggi - timedelta(days=3), oggi + timedelta(days=200)),
        ("Giulia3", "Bianchi", oggi - timedelta(days=10), oggi + timedelta(days=15)),
        ("Luca3", "Verdi", oggi - timedelta(days=40), oggi - timedelta(days=20)),
        ("Anna3", "Neri", oggi - timedelta(days=1), oggi + timedelta(days=365)),
        ("Paolo3", "Ferrari", oggi - timedelta(days=7), oggi + timedelta(days=90)),
        ("Sara3", "Russo", oggi - timedelta(days=22), oggi + timedelta(days=25)),
        ("Marco3", "Esposito", oggi - timedelta(days=60), oggi - timedelta(days=100)),
        ("Elena3", "Romano", oggi - timedelta(days=2), oggi + timedelta(days=310)),
        ("Davide3", "Colombo", oggi - timedelta(days=15), oggi + timedelta(days=5)),
        ("Chiara3", "Ricci", oggi - timedelta(days=5), oggi + timedelta(days=150)),
        ("Francesco3", "Marino", oggi - timedelta(days=30), oggi - timedelta(days=3)),
        ("Valentina3", "Greco", oggi - timedelta(days=9), oggi + timedelta(days=240)),
        ("Alessandro3", "Bruno", oggi - timedelta(days=12), oggi + timedelta(days=28)),
        ("Martina3", "Gallo", oggi - timedelta(days=4), oggi + timedelta(days=400)),
    ]
    con.executemany(
        "INSERT INTO persone (nome, cognome, ultima_modifica, scadenza_certificato) VALUES (?,?,?,?)",
        [(n, c, m.isoformat(), s.isoformat()) for n, c, m, s in esempi],
    )
    return True


def _inserisci_pagamenti_esempio(con):  # Assegna un abbonamento (e dei bonifici d'esempio) alle persone che non ne hanno uno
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

    ids = [r[0] for r in con.execute("SELECT id FROM persone WHERE annuale IS NULL ORDER BY id")]
    for i, pid in enumerate(ids):
        annuale, pagati = scenari[i % len(scenari)]  # a tutti gli id da uno scenario in sequenza
        con.execute("UPDATE persone SET annuale=? WHERE id=?", (int(annuale), pid))
        ritardo_giorni = timedelta(days=(i * 2) % 6)  # il bonifico arriva qualche giorno dopo la scadenza

        if annuale:
            for off in pagati:
                stag = s + off
                data = min(scadenza_rata(stag, 1) + ritardo_giorni, oggi)
                con.execute(
                    "INSERT OR IGNORE INTO bonifici (persona_id, stagione, rata, data) VALUES (?,?,?,?)",
                    (pid, stag, 0, data.isoformat()),
                )
        else:
            for n in sorted(pagati):
                scad = scadenza_rata(s, n)
                if scad > oggi:
                    continue  # rata non ancora scaduta: niente bonifico d'esempio
                data = min(scad + ritardo_giorni, oggi)
                con.execute(
                    "INSERT OR IGNORE INTO bonifici (persona_id, stagione, rata, data) VALUES (?,?,?,?)",
                    (pid, s, n, data.isoformat()),
                )


# --- Scritture ---
class ErroreDati(Exception):
    """Operazione non consentita: il messaggio è scritto per essere mostrato all'utente
    (per esempio in una finestra di avviso). Quando viene sollevata, nulla è stato modificato."""


@contextmanager
def _transazione():
    """Apre il database; se tutto va bene salva, se c'è un errore annulla ogni modifica."""
    con = sqlite3.connect(DB_PATH)
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def _pulisci(testo):
    """Toglie gli spazi in eccesso: '  Mario   Rossi ' -> 'Mario Rossi'."""
    return " ".join((testo or "").split())


def _nome_quota(rata):
    return "annuale" if rata == 0 else f"rata {rata}"


def _controlla_data(d):
    if not isinstance(d, date):
        raise ErroreDati("Data non valida.")


def _tocca(con, persona_id):
    """Aggiorna la data di ultima modifica della persona a oggi."""
    con.execute("UPDATE persone SET ultima_modifica=? WHERE id=?", (date.today().isoformat(), persona_id))


def _tipo_abbonamento(con, persona_id):
    """Ritorna 1 (annuale), 0 (a rate) o None (nessun abbonamento). Errore se la persona non esiste."""
    riga = con.execute("SELECT annuale FROM persone WHERE id=?", (persona_id,)).fetchone()
    if riga is None:
        raise ErroreDati("Persona non trovata.")
    return riga[0]


# -- Persone --
def aggiungi_persona(nome, cognome):
    """Crea una persona (senza abbonamento né certificato). La coppia nome-cognome deve essere unica,
    senza distinguere maiuscole/minuscole. Ritorna l'id della nuova persona."""
    nome, cognome = _pulisci(nome), _pulisci(cognome)
    if not nome or not cognome:
        raise ErroreDati("Nome e cognome sono obbligatori.")
    with _transazione() as con:
        for n, c in con.execute("SELECT nome, cognome FROM persone"):
            if n.casefold() == nome.casefold() and c.casefold() == cognome.casefold():
                raise ErroreDati(f"Esiste già una persona chiamata {nome} {cognome}.")
        cur = con.execute(
            "INSERT INTO persone (nome, cognome, ultima_modifica) VALUES (?,?,?)",
            (nome, cognome, date.today().isoformat()),
        )
        return cur.lastrowid


def modifica_nome_persona(persona_id, nome, cognome):
    """Cambia nome e cognome. La coppia deve restare unica (senza distinguere maiuscole/minuscole,
    ma ignorando la persona stessa). Ritorna True se è cambiato qualcosa."""
    nome, cognome = _pulisci(nome), _pulisci(cognome)
    if not nome or not cognome:
        raise ErroreDati("Nome e cognome sono obbligatori.")
    with _transazione() as con:
        riga = con.execute("SELECT nome, cognome FROM persone WHERE id=?", (persona_id,)).fetchone()
        if riga is None:
            raise ErroreDati("Persona non trovata.")
        if (riga[0], riga[1]) == (nome, cognome):
            return False
        for n, c in con.execute("SELECT nome, cognome FROM persone WHERE id<>?", (persona_id,)):
            if n.casefold() == nome.casefold() and c.casefold() == cognome.casefold():
                raise ErroreDati(f"Esiste già una persona chiamata {nome} {cognome}.")
        con.execute("UPDATE persone SET nome=?, cognome=? WHERE id=?", (nome, cognome, persona_id))
        _tocca(con, persona_id)
        return True


def elimina_persona(persona_id):
    """Elimina la persona e tutti i suoi bonifici."""
    with _transazione() as con:
        _tipo_abbonamento(con, persona_id)  # solo per controllare che esista
        con.execute("DELETE FROM bonifici WHERE persona_id=?", (persona_id,))
        con.execute("DELETE FROM persone WHERE id=?", (persona_id,))


def aggiorna_scadenza_certificato(persona_id, data):
    """Imposta la nuova scadenza del certificato medico (data = oggetto date)."""
    _controlla_data(data)
    with _transazione() as con:
        _tipo_abbonamento(con, persona_id)
        con.execute("UPDATE persone SET scadenza_certificato=? WHERE id=?", (data.isoformat(), persona_id))
        _tocca(con, persona_id)


def imposta_abbonamento(persona_id, annuale):
    """Imposta il tipo di abbonamento (True = annuale, False = a rate).
    Se la persona ha già bonifici nella stagione corrente non si può cambiare: solleva ErroreDati
    con l'avviso di sistemare prima i bonifici. Ritorna True se è cambiato qualcosa."""
    nuovo = int(bool(annuale))
    with _transazione() as con:
        attuale = _tipo_abbonamento(con, persona_id)
        if attuale == nuovo:
            return False
        if attuale is not None:  # la prima volta (nessun abbonamento) non c'è nulla da controllare
            s = stagione_di(date.today())
            presenti = [r for (r,) in con.execute(
                "SELECT rata FROM bonifici WHERE persona_id=? AND stagione=? ORDER BY rata", (persona_id, s))]
            if presenti:
                da, a = ("annuale", "a rate") if attuale else ("a rate", "annuale")
                quote = ", ".join(_nome_quota(r) for r in presenti)
                raise ErroreDati(
                    f"Per passare dall'abbonamento {da} a quello {a} devi prima modificare i bonifici "
                    f"della stagione {etichetta_stagione(s)} (registrati: {quote}). "
                    "Elimina o correggi i bonifici e poi ripeti il cambio."
                )
        con.execute("UPDATE persone SET annuale=? WHERE id=?", (nuovo, persona_id))
        _tocca(con, persona_id)
        return True


# -- Bonifici --
def aggiungi_bonifico(persona_id, stagione, rata, data):
    """Registra un bonifico (rata = 0 per l'annuale, 1..3 per le rate).
    Regole: un solo bonifico per persona-stagione-rata; l'annuale ne ha uno solo (rata 0);
    a rate vanno registrati in ordine 1, 2, 3 e non oltre."""
    _controlla_data(data)
    with _transazione() as con:
        annuale = _tipo_abbonamento(con, persona_id)
        if annuale is None:
            raise ErroreDati("Imposta prima il tipo di abbonamento della persona.")
        etichetta = etichetta_stagione(stagione)

        if annuale:
            if rata != 0:
                raise ErroreDati("L'abbonamento annuale prevede un solo bonifico (annuale) per stagione.")
        elif rata not in (1, 2, 3):
            raise ErroreDati("L'abbonamento a rate prevede 3 rate: il numero di rata deve essere 1, 2 o 3.")

        presenti = {r for (r,) in con.execute(
            "SELECT rata FROM bonifici WHERE persona_id=? AND stagione=?", (persona_id, stagione))}
        if rata in presenti:
            raise ErroreDati(f"Il bonifico ({_nome_quota(rata)}) della stagione {etichetta} è già registrato.")
        if not annuale:
            prossima = next((n for n in (1, 2, 3) if n not in presenti), None)
            if prossima is None:
                raise ErroreDati(f"Tutte e 3 le rate della stagione {etichetta} sono già registrate.")
            if rata != prossima:
                raise ErroreDati(f"Le rate vanno registrate in ordine: prima va registrata la rata {prossima}.")

        con.execute(
            "INSERT INTO bonifici (persona_id, stagione, rata, data) VALUES (?,?,?,?)",
            (persona_id, stagione, rata, data.isoformat()),
        )
        _tocca(con, persona_id)


def modifica_data_bonifico(persona_id, stagione, rata, nuova_data):
    """Cambia la data di un bonifico già registrato."""
    _controlla_data(nuova_data)
    with _transazione() as con:
        cur = con.execute(
            "UPDATE bonifici SET data=? WHERE persona_id=? AND stagione=? AND rata=?",
            (nuova_data.isoformat(), persona_id, stagione, rata),
        )
        if cur.rowcount == 0:
            raise ErroreDati("Bonifico non trovato.")
        _tocca(con, persona_id)


def elimina_bonifico(persona_id, stagione, rata):
    """Elimina un bonifico. Per tenere valido l'ordine delle rate si può eliminare solo
    l'ultima rata registrata della stagione."""
    with _transazione() as con:
        esiste = con.execute(
            "SELECT 1 FROM bonifici WHERE persona_id=? AND stagione=? AND rata=?", (persona_id, stagione, rata)
        ).fetchone()
        if not esiste:
            raise ErroreDati("Bonifico non trovato.")
        successive = [r for (r,) in con.execute(
            "SELECT rata FROM bonifici WHERE persona_id=? AND stagione=? AND rata>? ORDER BY rata",
            (persona_id, stagione, rata))]
        if successive:
            raise ErroreDati(
                f"Per mantenere l'ordine delle rate, elimina prima la rata {successive[-1]}."
            )
        con.execute(
            "DELETE FROM bonifici WHERE persona_id=? AND stagione=? AND rata=?", (persona_id, stagione, rata)
        )
        _tocca(con, persona_id)


# --- Letture usate dall'interfaccia ---
def carica_persone(testo="", ordine="Alfabetico", crescente=True):  # Ritorna (id, nome, cognome, ultima_modifica, scadenza_certificato, pagamento_in_ritardo)
    """Persone il cui nome o cognome contiene 'testo', nell'ordine richiesto (vedi config.ORDINAMENTI).
    crescente=False inverte l'ordine. L'ordinamento cambia solo la sequenza: le persone elencate sono sempre le stesse."""
    oggi = date.today()
    sql = "SELECT id, nome, cognome, ultima_modifica, scadenza_certificato FROM persone WHERE (nome LIKE ? OR cognome LIKE ?)"
    params = [f"%{testo}%", f"%{testo}%"]

    con = sqlite3.connect(DB_PATH)
    righe = []
    for riga in con.execute(sql, params).fetchall():
        pag = stato_pagamento(con, riga[0], oggi)
        # prossima scadenza di un bonifico ancora da fare nella stagione corrente (None se non ce ne sono)
        da_fare = [scad for _, scad, data, _ in pag["righe"] if data is None]
        prossima = min(da_fare).isoformat() if da_fare else None
        righe.append((*riga, pag["in_ritardo"], prossima))
    con.close()

    # Si parte dall'ordine alfabetico: a parità di valore resta quello (l'ordinamento di Python è stabile,
    # anche con reverse=True).
    alfabetico = lambda r: (r[2].casefold(), r[1].casefold())
    righe.sort(key=alfabetico)
    chiavi = {
        "Scadenza certificato": lambda r: (r[4] is None, r[4] or ""),   # senza data in fondo (se crescente)
        "Ultima modifica": lambda r: r[3] or "",
        "Scadenza bonifico": lambda r: (r[6] is None, r[6] or ""),      # in regola in fondo (se crescente)
    }
    righe.sort(key=chiavi.get(ordine, alfabetico), reverse=not crescente)
    return [r[:6] for r in righe]


def tutti_i_nomi():
    """'Cognome Nome' di tutte le persone: serve all'interfaccia per calcolare la larghezza della lista."""
    con = sqlite3.connect(DB_PATH)
    nomi = [f"{c} {n}" for c, n in con.execute("SELECT cognome, nome FROM persone")]
    con.close()
    return nomi


def carica_dettaglio(persona_id, stagione=None):  # Ritorna (nome, cognome, ultima_modifica, scadenza_certificato, stato_pagamento)
    con = sqlite3.connect(DB_PATH)
    nome, cognome, modifica, scadenza = con.execute(
        "SELECT nome, cognome, ultima_modifica, scadenza_certificato FROM persone WHERE id=?", (persona_id,)
    ).fetchone()
    pag = stato_pagamento(con, persona_id, stagione=stagione)
    con.close()
    return nome, cognome, modifica, scadenza, pag