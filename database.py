# Tutto ciò che riguarda il database SQLite: due sole tabelle, persone e bonifici
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta

import config
from config import DB_PATH
from pagamenti import (
    stagione_di, etichetta_stagione, scadenza_rata, stato_pagamento, nome_quota, RATA_ANNUALE, RATA_ALTRO,
)

# persone: una riga per persona. La coppia nome-cognome è unica in tutto il database (senza distinguere maiuscole).
#   data_creazione  = giorno in cui la persona è stata inserita (da qui si ricavano le stagioni da mostrare)
#   annuale         = tipo di abbonamento: 1 = annuale, 0 = a 3 rate, NULL = non ancora inserito
SQL_PERSONE = """
    CREATE TABLE IF NOT EXISTS {t} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        cognome TEXT NOT NULL,
        data_creazione TEXT NOT NULL,
        ultima_modifica TEXT,
        scadenza_certificato TEXT,
        annuale INTEGER CHECK (annuale IN (0, 1)),
        UNIQUE (nome COLLATE NOCASE, cognome COLLATE NOCASE)
    )"""

# bonifici: un record per ogni bonifico fatto. Solo l'id è unico in assoluto.
#   stagione  = anno di inizio stagione
#   data      = data del bonifico
#   etichetta = testo facoltativo per distinguere il bonifico
#   rata      = 0 annuale, 1/2/3 prima/seconda/terza rata, 4 "altro" (pagamento non dovuto all'abbonamento)
SQL_BONIFICI = """
    CREATE TABLE IF NOT EXISTS {t} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        persona_id INTEGER NOT NULL REFERENCES persone(id),
        stagione INTEGER NOT NULL,
        data TEXT NOT NULL,
        etichetta TEXT,
        rata INTEGER NOT NULL CHECK (rata BETWEEN 0 AND 4)
    )"""

# Per ogni persona e stagione la rata 0, 1, 2 e 3 può esserci una sola volta; la 4 ("altro") quante volte si vuole.
SQL_INDICE_BONIFICI = """
    CREATE UNIQUE INDEX IF NOT EXISTS ux_bonifici_quota
    ON bonifici (persona_id, stagione, rata) WHERE rata <> 4"""


# --- Creazione, migrazione e dati d'esempio ---
def init_db():
    con = sqlite3.connect(DB_PATH)
    _migra_schema(con)
    con.execute(SQL_PERSONE.format(t="persone"))
    con.execute(SQL_BONIFICI.format(t="bonifici"))
    con.execute(SQL_INDICE_BONIFICI)

    # Gli abbonamenti d'esempio vanno solo alle persone d'esempio appena inserite:
    # una persona creata dall'utente senza abbonamento deve restare senza.
    if _inserisci_persone_esempio(con):
        _inserisci_pagamenti_esempio(con)
    con.commit()
    con.close()


def _colonne(con, tabella):
    return [r[1] for r in con.execute(f"PRAGMA table_info({tabella})")]


def _migra_schema(con):
    """Porta un database creato con una versione precedente al formato attuale, conservando i dati."""
    persone_vecchie = _colonne(con, "persone") and "data_creazione" not in _colonne(con, "persone")
    bonifici_vecchi = _colonne(con, "bonifici") and "etichetta" not in _colonne(con, "bonifici")
    if not (persone_vecchie or bonifici_vecchi):
        return
    con.execute("BEGIN")
    try:
        if persone_vecchie:
            _migra_persone(con)
        if bonifici_vecchi:
            _migra_bonifici(con)
        con.commit()
    except Exception:
        con.rollback()
        raise


def _migra_persone(con):
    """Aggiunge data_creazione e rende unica la coppia nome-cognome."""
    colonne = _colonne(con, "persone")
    col_annuale = "annuale" if "annuale" in colonne else "NULL"
    oggi = date.today().isoformat()
    righe = con.execute(
        f"SELECT id, nome, cognome, ultima_modifica, scadenza_certificato, {col_annuale} FROM persone ORDER BY id"
    ).fetchall()
    primo_bonifico = {}
    if _colonne(con, "bonifici"):
        primo_bonifico = dict(con.execute("SELECT persona_id, MIN(data) FROM bonifici GROUP BY persona_id"))

    con.execute(SQL_PERSONE.format(t="persone_nuova"))
    usati = set()
    for id_, nome, cognome, modifica, scadenza, annuale in righe:
        # Se esistessero due persone con lo stesso nome e cognome, la seconda viene distinta con (2), (3)...
        base, k = nome, 1
        while (nome.casefold(), cognome.casefold()) in usati:
            k += 1
            nome = f"{base} ({k})"
        usati.add((nome.casefold(), cognome.casefold()))
        # La data di creazione non era registrata: si usa la più antica tra quelle note
        note = [d for d in (primo_bonifico.get(id_), modifica) if d]
        creazione = min(note) if note else oggi
        con.execute(
            "INSERT INTO persone_nuova (id, nome, cognome, data_creazione, ultima_modifica, scadenza_certificato, annuale) "
            "VALUES (?,?,?,?,?,?,?)",
            (id_, nome, cognome, creazione, modifica, scadenza, annuale),
        )
    con.execute("DROP TABLE persone")
    con.execute("ALTER TABLE persone_nuova RENAME TO persone")


def _migra_bonifici(con):
    """Aggiunge l'etichetta e permette la rata 4 ("altro"), anche più volte."""
    con.execute(SQL_BONIFICI.format(t="bonifici_nuova"))
    con.execute(
        "INSERT INTO bonifici_nuova (id, persona_id, stagione, data, etichetta, rata) "
        "SELECT id, persona_id, stagione, data, NULL, rata FROM bonifici"
    )
    con.execute("DROP TABLE bonifici")
    con.execute("ALTER TABLE bonifici_nuova RENAME TO bonifici")


def _inserisci_persone_esempio(con):  # inserisce gli esempi solo se non ci sono persone; ritorna True se li ha inseriti
    if con.execute("SELECT COUNT(*) FROM persone").fetchone()[0] != 0:
        return False
    oggi = date.today()
    # (nome, cognome, giorni dall'ultima modifica, giorni alla scadenza del certificato: negativo = già scaduto)
    base = [
        ("Mario", "Rossi", 3, 200), ("Giulia", "Bianchi", 10, 15), ("Luca", "Verdi", 40, -20),
        ("Anna", "Neri", 1, 365), ("Paolo", "Ferrari", 7, 90), ("Sara", "Russo", 22, 25),
        ("Marco", "Esposito", 60, -100), ("Elena", "Romano", 2, 310), ("Davide", "Colombo", 15, 5),
        ("Chiara", "Ricci", 5, 150), ("Francesco", "Marino", 30, -3), ("Valentina", "Greco", 9, 240),
        ("Alessandro", "Bruno", 12, 28), ("Martina", "Gallo", 4, 400),
    ]
    # Da quanti giorni esistono le persone (data di creazione): serve ad avere stagioni passate diverse
    anzianita = [30, 420, 800, 1200, 90, 600, 1000, 150, 500, 240, 750, 330, 1100, 60]
    senza_certificato = {19, 33}  # due persone d'esempio senza certificato inserito

    righe = []
    i = 0
    for suffisso in ("", "2", "3"):  # 14 nomi x 3 = 42 persone (Mario, Mario2, Mario3, ...)
        for nome, cognome, m, s in base:
            modifica = oggi - timedelta(days=m)
            creazione = min(oggi - timedelta(days=anzianita[(i * 3) % len(anzianita)]), modifica)
            scadenza = None if i in senza_certificato else (oggi + timedelta(days=s)).isoformat()
            righe.append((nome + suffisso, cognome, creazione.isoformat(), modifica.isoformat(), scadenza))
            i += 1
    con.executemany(
        "INSERT INTO persone (nome, cognome, data_creazione, ultima_modifica, scadenza_certificato) VALUES (?,?,?,?,?)",
        righe,
    )
    return True


def _inserisci_pagamenti_esempio(con):  # Assegna un abbonamento e dei bonifici d'esempio (anche di stagioni passate)
    oggi = date.today()
    s = stagione_di(oggi)

    # (tipo di abbonamento, quote pagate nella stagione corrente)
    #  - tipo: True = annuale, False = a rate, None = abbonamento non ancora inserito
    #  - quote: 0 = annuale, 1-3 = rate (si registrano solo quelle già scadute)
    scenari = [
        (True, {0}),         # annuale in regola
        (False, {1, 2, 3}),  # rate: pagato tutto quello che è dovuto
        (True, set()),       # annuale non pagato
        (False, {1}),        # rate: in ritardo con la rata 2
        (None, set()),       # abbonamento non ancora inserito
        (False, set()),      # rate: nessuna rata pagata
        (True, {0}),         # annuale in regola
        (False, {1, 2}),     # rate in regola
    ]
    etichette = ["Iscrizione", "Judogi (divisa)", "Gara", "Esame di cintura", "Campus estivo", "Assicurazione"]

    persone = con.execute("SELECT id, data_creazione FROM persone WHERE annuale IS NULL ORDER BY id").fetchall()
    for i, (pid, creazione_iso) in enumerate(persone):
        creazione = date.fromisoformat(creazione_iso)
        annuale, pagati = scenari[i % len(scenari)]
        if annuale is not None:  # a tutti gli id da uno scenario in sequenza
            con.execute("UPDATE persone SET annuale=? WHERE id=?", (int(annuale), pid))
        ritardo = timedelta(days=(i * 2) % 6)  # il bonifico arriva qualche giorno dopo la scadenza

        def inserisci(stagione, rata, data, etichetta=None):
            data = min(max(data, creazione), oggi)  # mai prima della creazione della persona né nel futuro
            con.execute(
                "INSERT INTO bonifici (persona_id, stagione, data, etichetta, rata) VALUES (?,?,?,?,?)",
                (pid, stagione, data.isoformat(), etichetta, rata),
            )

        # stagione corrente
        if annuale is not None:
            for n in sorted(pagati):
                scad = scadenza_rata(s, n)
                if scad <= oggi:  # quota non ancora scaduta: niente bonifico d'esempio
                    inserisci(s, n, scad + ritardo)

        # stagioni passate (dalla creazione): il tipo di abbonamento cambia da una stagione all'altra
        for st in range(stagione_di(creazione), s):
            if (i + st) % 2 == 0:
                inserisci(st, RATA_ANNUALE, scadenza_rata(st, RATA_ANNUALE) + ritardo)
            else:
                for n in (1, 2, 3):
                    inserisci(st, n, scadenza_rata(st, n) + ritardo)

        # bonifici "altro": pagamenti non dovuti all'abbonamento, anche più di uno nella stessa stagione
        if i % 3 == 0:
            inserisci(s, RATA_ALTRO, oggi - timedelta(days=3 + i % 20), etichette[i % len(etichette)])
        if i % 7 == 0:
            inserisci(s, RATA_ALTRO, oggi - timedelta(days=1 + i % 9), etichette[(i + 3) % len(etichette)])
        if i % 5 == 0 and stagione_di(creazione) < s:
            inserisci(s - 1, RATA_ALTRO, scadenza_rata(s - 1, 2), etichette[(i + 2) % len(etichette)])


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


def _quote_presenti(con, persona_id, stagione):
    """Numeri di rata (0-3) già registrati in una stagione. I bonifici 'altro' non contano."""
    return {r for (r,) in con.execute(
        "SELECT rata FROM bonifici WHERE persona_id=? AND stagione=? AND rata<?", (persona_id, stagione, RATA_ALTRO))}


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
        oggi = date.today().isoformat()
        cur = con.execute(
            "INSERT INTO persone (nome, cognome, data_creazione, ultima_modifica) VALUES (?,?,?,?)",
            (nome, cognome, oggi, oggi),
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
    """Imposta il tipo di abbonamento (True = annuale, False = a rate) per la stagione corrente e le prossime.
    Le stagioni passate non cambiano: sono solo storico. Se nella stagione corrente ci sono già bonifici
    dell'abbonamento (annuale o rate) non si può cambiare: solleva ErroreDati con l'avviso di sistemare
    prima i bonifici. I bonifici 'altro' non contano. Ritorna True se è cambiato qualcosa."""
    nuovo = int(bool(annuale))
    with _transazione() as con:
        attuale = _tipo_abbonamento(con, persona_id)
        if attuale == nuovo:
            return False
        if attuale is not None:  # la prima volta (nessun abbonamento) non c'è nulla da controllare
            s = stagione_di(date.today())
            presenti = sorted(_quote_presenti(con, persona_id, s))
            if presenti:
                da, a = ("annuale", "a rate") if attuale else ("a rate", "annuale")
                quote = ", ".join(nome_quota(r).lower() for r in presenti)
                raise ErroreDati(
                    f"Per passare dall'abbonamento {da} a quello {a} devi prima modificare i bonifici "
                    f"della stagione {etichetta_stagione(s)} (registrati: {quote}). "
                    "Elimina o correggi i bonifici e poi ripeti il cambio."
                )
        con.execute("UPDATE persone SET annuale=? WHERE id=?", (nuovo, persona_id))
        _tocca(con, persona_id)
        return True


# -- Bonifici --
def aggiungi_bonifico(persona_id, stagione, rata, data, etichetta=None):
    """Registra un bonifico. rata: 0 = annuale, 1/2/3 = rate, 4 = altro (pagamento non dovuto all'abbonamento).
    Regole: la rata 0, 1, 2, 3 può esserci una sola volta per persona e stagione; in una stagione o c'è
    l'annuale o ci sono le rate; le rate vanno registrate in ordine 1, 2, 3 e non oltre; 'altro' si può
    registrare quante volte si vuole. Nella stagione corrente la quota deve corrispondere al tipo di
    abbonamento della persona. Ritorna l'id del nuovo bonifico."""
    _controlla_data(data)
    if rata not in (0, 1, 2, 3, 4):
        raise ErroreDati("Numero di rata non valido.")
    etichetta = _pulisci(etichetta) or None
    with _transazione() as con:
        annuale = _tipo_abbonamento(con, persona_id)
        nome_stagione = etichetta_stagione(stagione)

        if rata != RATA_ALTRO:
            if stagione >= stagione_di(date.today()):  # stagione corrente: vale il tipo di abbonamento attuale
                if annuale is None:
                    raise ErroreDati("Imposta prima il tipo di abbonamento della persona "
                                     "(oppure registra il bonifico come «Altro»).")
                if annuale and rata != RATA_ANNUALE:
                    raise ErroreDati("L'abbonamento annuale prevede un solo bonifico (annuale) per stagione.")
                if not annuale and rata == RATA_ANNUALE:
                    raise ErroreDati("L'abbonamento a rate prevede le rate 1, 2 e 3, non il bonifico annuale.")

            presenti = _quote_presenti(con, persona_id, stagione)
            if rata in presenti:
                raise ErroreDati(f"Il bonifico ({nome_quota(rata).lower()}) della stagione {nome_stagione} è già registrato.")
            if rata == RATA_ANNUALE and presenti:
                raise ErroreDati(f"Nella stagione {nome_stagione} sono già registrate delle rate: "
                                 "non si può registrare anche l'abbonamento annuale.")
            if rata != RATA_ANNUALE:
                if RATA_ANNUALE in presenti:
                    raise ErroreDati(f"Nella stagione {nome_stagione} è già registrato l'abbonamento annuale: "
                                     "non si possono registrare delle rate.")
                prossima = next((n for n in (1, 2, 3) if n not in presenti), None)
                if prossima is None:
                    raise ErroreDati(f"Tutte e 3 le rate della stagione {nome_stagione} sono già registrate.")
                if rata != prossima:
                    raise ErroreDati(f"Le rate vanno registrate in ordine: prima va registrata la rata {prossima}.")

        cur = con.execute(
            "INSERT INTO bonifici (persona_id, stagione, data, etichetta, rata) VALUES (?,?,?,?,?)",
            (persona_id, stagione, data.isoformat(), etichetta, rata),
        )
        _tocca(con, persona_id)
        return cur.lastrowid


def modifica_bonifico(bonifico_id, nuova_data, etichetta=None):
    """Cambia la data e l'etichetta di un bonifico già registrato (il numero di rata non cambia)."""
    _controlla_data(nuova_data)
    etichetta = _pulisci(etichetta) or None
    with _transazione() as con:
        riga = con.execute("SELECT persona_id FROM bonifici WHERE id=?", (bonifico_id,)).fetchone()
        if riga is None:
            raise ErroreDati("Bonifico non trovato.")
        con.execute("UPDATE bonifici SET data=?, etichetta=? WHERE id=?", (nuova_data.isoformat(), etichetta, bonifico_id))
        _tocca(con, riga[0])


def elimina_bonifico(bonifico_id):
    """Elimina un bonifico. Per tenere valido l'ordine delle rate si può eliminare una rata solo se è
    l'ultima registrata della stagione. L'annuale e i bonifici 'altro' si possono eliminare sempre."""
    with _transazione() as con:
        riga = con.execute("SELECT persona_id, stagione, rata FROM bonifici WHERE id=?", (bonifico_id,)).fetchone()
        if riga is None:
            raise ErroreDati("Bonifico non trovato.")
        persona_id, stagione, rata = riga
        if rata in (1, 2, 3):
            successive = [r for (r,) in con.execute(
                "SELECT rata FROM bonifici WHERE persona_id=? AND stagione=? AND rata>? AND rata<? ORDER BY rata",
                (persona_id, stagione, rata, RATA_ALTRO))]
            if successive:
                raise ErroreDati(f"Per mantenere l'ordine delle rate, elimina prima la rata {successive[-1]}.")
        con.execute("DELETE FROM bonifici WHERE id=?", (bonifico_id,))
        _tocca(con, persona_id)


# --- Letture usate dall'interfaccia ---
def carica_persone(testo="", ordine="Alfabetico", crescente=True):
    """Ritorna (id, nome, cognome, ultima_modifica, scadenza_certificato, stato_pagamenti) per le persone il cui
    nome o cognome contiene 'testo', nell'ordine richiesto (vedi config.ORDINAMENTI). crescente=False inverte
    l'ordine. L'ordinamento cambia solo la sequenza: le persone elencate sono sempre le stesse.
    stato_pagamenti: "ok" (in regola), "ritardo" (c'è un pagamento già dovuto non fatto)
    oppure "senza_abbonamento" (tipo di abbonamento non inserito): negli ultimi due casi il pallino è pieno."""
    oggi = date.today()
    sql = "SELECT id, nome, cognome, ultima_modifica, scadenza_certificato FROM persone WHERE (nome LIKE ? OR cognome LIKE ?)"
    params = [f"%{testo}%", f"%{testo}%"]

    con = sqlite3.connect(DB_PATH)
    righe = []
    for riga in con.execute(sql, params).fetchall():
        pag = stato_pagamento(con, riga[0], oggi)
        if pag["tipo_attuale"] is None:
            stato = "senza_abbonamento"
        elif pag["in_ritardo"]:
            stato = "ritardo"
        else:
            stato = "ok"
        righe.append((*riga, stato, pag["prossima"]))
    con.close()

    # Si parte dall'ordine alfabetico: a parità di valore resta quello (l'ordinamento di Python è stabile,
    # anche con reverse=True).
    alfabetico = lambda r: (r[2].casefold(), r[1].casefold())
    righe.sort(key=alfabetico)
    chiavi = {
        "Scadenza certificato": lambda r: (r[4] is None, r[4] or ""),               # senza data in fondo (se crescente)
        "Ultima modifica": lambda r: r[3] or "",
        "Scadenza bonifico": lambda r: (r[6] is None, r[6] or date.min),           # in regola in fondo (se crescente)
    }
    righe.sort(key=chiavi.get(ordine, alfabetico), reverse=not crescente)
    return [r[:6] for r in righe]


def tutti_i_nomi():
    """'Cognome Nome' di tutte le persone: serve all'interfaccia per calcolare la larghezza della lista."""
    con = sqlite3.connect(DB_PATH)
    nomi = [f"{c} {n}" for c, n in con.execute("SELECT cognome, nome FROM persone")]
    con.close()
    return nomi


def carica_dettaglio(persona_id, stagione=None):
    """Ritorna (nome, cognome, data_creazione, ultima_modifica, scadenza_certificato, stato_pagamento)
    dove stato_pagamento è la situazione della stagione richiesta (di default la corrente)."""
    con = sqlite3.connect(DB_PATH)
    nome, cognome, creazione, modifica, scadenza = con.execute(
        "SELECT nome, cognome, data_creazione, ultima_modifica, scadenza_certificato FROM persone WHERE id=?",
        (persona_id,),
    ).fetchone()
    pag = stato_pagamento(con, persona_id, stagione=stagione)
    con.close()
    return nome, cognome, creazione, modifica, scadenza, pag


def stagioni_disponibili(persona_id):
    """Stagioni (anno di inizio) da mostrare per la persona: dalla corrente fino a quella in cui è stata creata
    (o a quella del bonifico più vecchio, se precedente). La più recente per prima."""
    con = sqlite3.connect(DB_PATH)
    creazione = con.execute("SELECT data_creazione FROM persone WHERE id=?", (persona_id,)).fetchone()[0]
    piu_vecchia = con.execute("SELECT MIN(stagione) FROM bonifici WHERE persona_id=?", (persona_id,)).fetchone()[0]
    con.close()
    corrente = stagione_di(date.today())
    prima = stagione_di(date.fromisoformat(creazione))
    if piu_vecchia is not None:
        prima = min(prima, piu_vecchia)
    return list(range(corrente, min(prima, corrente) - 1, -1))


def quote_possibili(persona_id, stagione):
    """Quote che si possono registrare ora in una stagione, come lista di (numero rata, nome).
    Segue le stesse regole di aggiungi_bonifico: 'Altro' c'è sempre."""
    con = sqlite3.connect(DB_PATH)
    annuale = con.execute("SELECT annuale FROM persone WHERE id=?", (persona_id,)).fetchone()[0]
    presenti = _quote_presenti(con, persona_id, stagione)
    con.close()

    if RATA_ANNUALE in presenti:
        tipo = "annuale"
    elif presenti:
        tipo = "rate"
    elif stagione >= stagione_di(date.today()):
        tipo = None if annuale is None else ("annuale" if annuale else "rate")
    else:
        tipo = "libero"  # stagione passata senza bonifici: si può inserire l'uno o l'altro tipo

    quote = []
    if tipo in ("annuale", "libero") and not presenti:
        quote.append((RATA_ANNUALE, nome_quota(RATA_ANNUALE)))
    if tipo in ("rate", "libero") and RATA_ANNUALE not in presenti:
        prossima = next((n for n in (1, 2, 3) if n not in presenti), None)
        if prossima:
            quote.append((prossima, nome_quota(prossima)))
    quote.append((RATA_ALTRO, nome_quota(RATA_ALTRO)))
    return quote


# --- Letture per i PDF ---
def stagioni_con_dati():
    """Stagioni (anno di inizio) per cui può esserci qualcosa da scaricare, dalla corrente alla più vecchia
    (quella della persona creata per prima o del bonifico più vecchio)."""
    con = sqlite3.connect(DB_PATH)
    creazione = con.execute("SELECT MIN(data_creazione) FROM persone").fetchone()[0]
    piu_vecchia = con.execute("SELECT MIN(stagione) FROM bonifici").fetchone()[0]
    con.close()
    corrente = stagione_di(date.today())
    prima = corrente
    if creazione:
        prima = min(prima, stagione_di(date.fromisoformat(creazione)))
    if piu_vecchia is not None:
        prima = min(prima, piu_vecchia)
    return list(range(corrente, prima - 1, -1))


def bonifici_stagione(stagione, ordine="persona"):
    """Tutti i bonifici di una stagione come (cognome, nome, quota, data, etichetta).
    ordine="persona": in ordine alfabetico di persona e poi per quota e data.
    ordine="data": dal bonifico più vecchio al più recente (a parità di data, in ordine alfabetico)."""
    if ordine not in ("persona", "data"):
        raise ValueError(f"Ordine non valido: {ordine}")
    persona = "p.cognome COLLATE NOCASE, p.nome COLLATE NOCASE"
    ordinamento = f"b.data, {persona}, b.rata, b.id" if ordine == "data" else f"{persona}, b.rata, b.data, b.id"
    con = sqlite3.connect(DB_PATH)
    righe = con.execute(
        "SELECT p.cognome, p.nome, b.rata, b.data, b.etichetta FROM bonifici b "
        f"JOIN persone p ON p.id = b.persona_id WHERE b.stagione=? ORDER BY {ordinamento}", (stagione,),
    ).fetchall()
    con.close()
    return [(c, n, nome_quota(r), d, e or "") for c, n, r, d, e in righe]


def certificati_da_segnalare():
    """Ritorna (scaduti, in_scadenza):
      scaduti     -> [(cognome, nome, data di scadenza)], dal più scaduto al meno scaduto
      in_scadenza -> [(cognome, nome, data di scadenza, giorni mancanti)], dal più vicino al più lontano
    'In scadenza' = scade entro i giorni di preavviso impostati (oggi compreso). Chi non ha il certificato
    inserito non compare in nessuno dei due elenchi."""
    oggi = date.today()
    soglia = config.giorni_preavviso()
    con = sqlite3.connect(DB_PATH)
    righe = con.execute(
        "SELECT cognome, nome, scadenza_certificato FROM persone WHERE scadenza_certificato IS NOT NULL").fetchall()
    con.close()
    scaduti, in_scadenza = [], []
    for cognome, nome, iso in righe:
        d = date.fromisoformat(iso)
        giorni = (d - oggi).days
        if giorni < 0:
            scaduti.append((cognome, nome, d))
        elif giorni <= soglia:
            in_scadenza.append((cognome, nome, d, giorni))
    chiave = lambda r: (r[2], r[0].casefold(), r[1].casefold())
    return sorted(scaduti, key=chiave), sorted(in_scadenza, key=chiave)


def persone_in_ritardo():
    """Persone con un pagamento già dovuto e non fatto nella stagione corrente:
    [(cognome, nome, [quote mancanti])], in ordine alfabetico. Es. ('Rossi', 'Mario', ['Rata 1', 'Rata 2'])."""
    oggi = date.today()
    con = sqlite3.connect(DB_PATH)
    risultato = []
    for id_, nome, cognome in con.execute("SELECT id, nome, cognome FROM persone").fetchall():
        pag = stato_pagamento(con, id_, oggi)
        if pag["in_ritardo"]:
            mancanti = [r.quota for r in pag["righe"] if r.stato in ("In ritardo", "Scaduto")]
            risultato.append((cognome, nome, mancanti))
    con.close()
    return sorted(risultato, key=lambda r: (r[0].casefold(), r[1].casefold()))