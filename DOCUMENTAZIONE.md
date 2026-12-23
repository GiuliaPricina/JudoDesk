# JudoDesk — Documentazione

JudoDesk è un programma desktop (Python + PySide6/Qt) per gestire le persone iscritte a una società sportiva: anagrafica, certificato medico, tipo di abbonamento (annuale o a rate), bonifici ricevuti e relativi ritardi, con la possibilità di scaricare elenchi in PDF.

Questo documento spiega:

1. [Panoramica e avvio](#1-panoramica-e-avvio)
2. [Le funzionalità, dal punto di vista di chi usa il programma](#2-le-funzionalità)
3. [La struttura del progetto](#3-la-struttura-del-progetto)
4. [Il database](#4-il-database)
5. [Descrizione di ogni file, con tutte le funzioni e le strutture](#5-descrizione-file-per-file)

---

## 1. Panoramica e avvio

### Avvio

```
python app.py
```

La finestra si apre a schermo intero (ingrandita, con la barra del titolo di sistema).

### File che il programma crea

Tutti nella cartella del programma (o dell'eseguibile):

| File | Contenuto |
|---|---|
| `persone.db` | Il database SQLite con tutte le persone e i bonifici. Si crea al primo avvio. |
| `impostazioni.json` | Le impostazioni scelte nella sezioone impostazioni (cadenze delle rate, dimensione dei caratteri, giorni di preavviso). Si crea quando si salvano le impostazioni. |

Per fare una copia di sicurezza dei dati basta copiare `persone.db` (e, se si vuole, `impostazioni.json`).

### Primo avvio e dati d'esempio

Se `persone.db` non esiste (o non contiene persone) il programma lo crea e inserisce **42 persone d'esempio** con certificati, abbonamenti e bonifici di vari tipi (anche di stagioni passate). Per iniziare con un database vuoto basta cancellare `persone.db` e poi eliminare le persone d'esempio dall'interfaccia, oppure sostituire i dati d'esempio (vedi [8](#8-come-modificare-il-programma)).

---

## 2. Le funzionalità

### 2.1 La finestra

La finestra ha tre zone:

```
┌────────────────────────────────────────────────────────────────────┐
│ (+) [Ordinamento ▾] ↑  🔍 Cerca…   ⚙  ⬇                  JudoDesk │  ← barra blu
├───────────────────┬────────────────────────────────────────────────┤
│  Lista persone    │  Scheda della persona selezionata              │
│  (rettangoli)     │   - nome, creazione, ultima modifica           │
│                   │   - certificato medico  |  abbonamento         │
│                   │   - pagamenti (tabella dei bonifici)           │
│  42 persone       │                                                │
└───────────────────┴────────────────────────────────────────────────┘
```

### 2.2 La barra blu in alto

Da sinistra a destra:

- **(+) Nuova persona** — pulsante tondo che apre la finestra per inserire nome e cognome.
- **Ordinamento** — menu a tendina con quattro voci: *Alfabetico*, *Scadenza certificato*, *Ultima modifica*, *Scadenza bonifico*.
- **Freccia ↑ / ↓** — inverte la direzione dell'ordinamento scelto (crescente / decrescente). Ogni ordinamento parte dalla sua direzione abituale (*Ultima modifica* parte con le modifiche più recenti in alto).
- **Ricerca** — una semplice riga con la lente di ingrandimento. Mostra solo le persone che hanno quel testo nel nome o nel cognome. Compare una **x** per svuotarla.
- **⚙ Impostazioni** — apre la finestra delle impostazioni.
- **⬇ Download** — apre la finestra per scaricare i PDF.
- **JudoDesk** — il nome del programma, a destra.

Cambiando ordinamento o direzione la lista cambia solo **la sequenza**: le persone elencate restano le stesse (cambiano solo con la ricerca). Ogni volta la lista torna in cima.

### 2.3 La lista delle persone

- Ogni persona è un **elemento colorato** della lista con "Cognome Nome". 
- **Colore del rettangolo** (riguarda il certificato medico):
  - **rosso chiaro** se il certificato è scaduto oppure non è stato inserito;
  - **giallo chiaro** se sta per scadere (entro i giorni di preavviso, 30 di default);
  - **grigio chiaro** negli altri casi.
- **Pallino prima del nome** (riguarda i pagamenti della stagione corrente):
  - **vuoto** = tutto in regola;
  - **pieno** = c'è un pagamento già dovuto e non fatto, oppure il tipo di abbonamento non è stato inserito.
- Passando il mouse su un rettangolo compare un suggerimento che contestualizza la situazione generale della persona senza aprirne il profilo (per esempio "Certificato scaduto" e "Pagamenti da fare").
- Sotto la lista c'è il conteggio totale delle persone.
- La lista si adegua automaticamente alla larghezza che serve per leggere il nome più lungo del database; si può allargare trascinando il bordo.

### 2.4 La scheda della persona

Compare a destra quando si seleziona una persona.

**Intestazione**
- Nome e cognome, con la data di creazione e di ultima modifica.
- Pulsante **taccuino con penna**: modifica nome e cognome.
- Pulsante **Elimina persona**: chiede conferma ed elimina la persona e tutti i suoi bonifici.

**Certificato medico** (riquadro a sinistra)
- Mostra la **data di scadenza e lo stato**: *Certificato valido*, *In scadenza tra N giorni* (o *Scade oggi* / *Scade domani*), *Certificato scaduto*, *Certificato non inserito*.
- Pulsante **taccuino con penna**: aggiorna la scadenza.

**Abbonamento** (riquadro a destra)
- Mostra il **tipo di abbinamento** scelto: *Annuale*, *A rate* oppure *Non inserito*, con una riga di spiegazione relativa alle scadenze (per esempio "3 rate: 01/09 · 01/12 · 01/03").
- Pulsante **taccuino con penna**: cambia il tipo di abbonamento.

**Pagamenti**
- **Menu "Stagione"**: elenca le stagioni dalla corrente fino a quella in cui la persona è stata creata (per esempio *2026/2027 (corrente)*, *2025/2026*, …). Cambiando persona si torna alla stagione corrente.
- Una riga di riepilogo colorata (per esempio *IN RITARDO con le rate 1, 2*, *In regola (prossima: rata 3 entro il 01/03/2027)*).
- **Tabella dei bonifici** con le colonne *Quota · Scadenza · Bonifico del · Etichetta · Stato*. Se ci sono più di 8 righe la tabella scorre.
- Pulsanti: **+ Aggiungi bonifico**, **Modifica bonifico**, **Elimina bonifico** (gli ultimi due si attivano selezionando una riga già pagata).

### 2.5 Cosa si può fare, in dettaglio

**Persone**
- **Aggiungere**: servono nome e cognome. La coppia nome-cognome deve essere **unica in tutto il database** (senza distinguere maiuscole e minuscole e ignorando gli spazi in eccesso). La persona nasce senza certificato e senza abbonamento.
- **Modificare nome e cognome**: la coppia deve restare unica.
- **Eliminare**: cancella anche tutte le informazioni collegate.

**Certificato medico** — si aggiorna la data di scadenza.

**Abbonamento** — si imposta o si cambia il tipo (annuale / a rate). Se nella stagione corrente ci sono già bonifici dell'abbonamento (annuale o rate) il cambio è **bloccato con un avviso** che chiede di sistemare prima quei bonifici. I bonifici "altro" non bloccano il cambio. Il tipo scelto vale per la stagione corrente e per le prossime: **le stagioni passate non cambiano** (sono solo storico).

**Bonifici** — si possono aggiungere, modificare (data ed etichetta) ed eliminare. Le regole sono nel [3](#3-le-regole-di-funzionamento).

**Ultima modifica** — ogni operazione riuscita su una persona (creazione, nome, certificato, abbonamento, aggiunta/modifica/eliminazione di un bonifico) aggiorna automaticamente la data di ultima modifica.

### 2.6 Impostazioni

Una finestra su due colonne, con:
- **Scadenza delle rate**: giorno e mese delle tre rate (`gg/mm`, scritti a mano). Devono susseguirsi in ordine durante la stagione (settembre → agosto). L'abbonamento annuale scade invece sempre il 1° settembre.
- **Caratteri**: Piccola (13 px), Normale (15), Grande (17), Molto grande (20), Enorme (24). Cambia in proporzione tutti i testi, i titoli, i popup e le altezze di righe e pulsanti.
- **Giorni di preavviso**: quanti giorni prima della scadenza il certificato risulta "in scadenza" (0–365).
- **Ripristina i valori predefiniti**.

Le modifiche si applicano subito e restano salvate in `impostazioni.json`.

### 2.7 Download dei PDF (freccia in basso)

Si sceglie la **stagione**, poi dove salvare il file (la cartella proposta è quella dei Download). A salvataggio avvenuto si può aprire subito il PDF.

- **Stagione passata** → un PDF con **tutti i bonifici** della stagione: persona, quota, data, etichetta.
- **Stagione corrente** → due modalità:
  - **Certificati medici**: un elenco delle persone con il certificato **scaduto** (nome, cognome, data di scadenza) e un elenco di quelle con il certificato **in scadenza** (nome, cognome, data e i giorni che mancano).
  - **Bonifici della stagione e persone in ritardo**: come per le stagioni passate, più l'elenco delle **persone in ritardo con i pagamenti e con il tipo di abbonamento**.
- Per i PDF con i bonifici si sceglie anche l'**ordine**: *per persona* (alfabetico) oppure *per data* (dal più vecchio; in questo caso la data è la prima colonna).
- Il **nome del file proposto** contiene la stagione e il giorno di creazione, per esempio `Bonifici_2025-2026_2026-12-21.pdf`, `Bonifici_e_ritardi_2026-2027_2026-12-21.pdf`, `Certificati_2026-12-21.pdf`.

### 2.8 Le finestre di dialogo

- Tutte si aprono **centrate** sulla finestra principale.
- Se un'operazione non è consentita compare un avviso ("Operazione non consentita").
- **Date scritte a mano**: i campi data sono testo libero (si può cancellare tutto e riscrivere). Si accettano `15/03/2027`, `15-3-27`, `15.03.2027`, `15032027`, `2027-03-15`. Se la data non è valida il campo diventa rosso. Accanto c'è un pulsante **calendario** che si apre sopra o sotto il campo (secondo lo spazio disponibile) e resta a distanza dai bordi dello schermo.
- Il bonifico si aggiunge scegliendo la **quota** (il menu propone solo quelle consentite in quel momento), la **data** (oggi di default) e un'**etichetta** facoltativa.

### 2.9 La stagione

Una **stagione** va dal 1° settembre al 31 agosto ed è indicata dall'anno in cui inizia. La stagione corrente si ricava dall'anno e il mese della data di oggi.

## 3. La struttura del progetto

### 3.1 I file

```
anagrafica/
├── app.py          Punto di avvio
├── config.py        Percorsi, impostazioni modificabili, costanti
├── utils.py         Lettura e formattazione di date
├── pagamenti.py     Logica di stagioni, quote, ritardi (senza interfaccia)
├── database.py      Tutto l'accesso al database SQLite
├── tema.py          Colori e foglio di stile dell'interfaccia
├── widgets.py       Icone, riga della lista, campo data con calendario
├── esporta.py       Creazione dei PDF
├── dialoghi.py      Tutte le finestre di dialogo
└── finestra.py      La finestra principale
```

### 3.2 Come sono organizzati i livelli

Il programma è diviso in livelli: ogni livello conosce solo quelli sotto di lui.

```
              ┌──────────┐
              │  app.py  │            avvio
              └────┬─────┘
              ┌────▼─────┐
              │ finestra │            finestra principale
              └────┬─────┘
              ┌────▼─────┐   ┌──────────┐
              │ dialoghi │──▶│ esporta  │   finestre di dialogo / PDF
              └────┬─────┘   └────┬─────┘
              ┌────▼─────┐        │
              │ widgets  │        │       componenti grafici riusabili
              └────┬─────┘        │
        ┌──────────▼──────────────▼───┐
        │          database           │   dati e regole di scrittura
        └──────────────┬──────────────┘
              ┌────────▼────────┐
              │    pagamenti    │         regole sui pagamenti (senza grafica)
              └────────┬────────┘
        ┌──────────────▼───────────────┐
        │  config   utils   tema       │  fondamenta: nessuna dipendenza interna
        └──────────────────────────────┘
```

Dipendenze reali (chi importa chi):

| File | Importa |
|---|---|
| `config.py`, `utils.py`, `tema.py` | nessun altro file del progetto |
| `pagamenti.py` | `config` |
| `database.py` | `config`, `pagamenti` |
| `widgets.py` | `config`, `database`, `tema`, `utils` |
| `esporta.py` | `config`, `database`, `pagamenti`, `tema`, `utils` |
| `dialoghi.py` | `config`, `database`, `esporta`, `pagamenti`, `utils`, `widgets` |
| `finestra.py` | `config`, `database`, `dialoghi`, `pagamenti`, `tema`, `utils`, `widgets` |
| `app.py` | `config`, `database`, `finestra`, `tema` |

Non ci sono dipendenze circolari. **`database.py` e `pagamenti.py` non conoscono l'interfaccia grafica**.

### 3.3 Convenzioni del codice

- Nel database le **date sono testo in formato ISO** (`2026-12-01`); l'interfaccia le mostra come `01/12/2026`.
- Nel codice una **stagione è un numero intero**: l'anno in cui inizia (`2026` = stagione 2026/2027).
- Le operazioni che modificano i dati sollevano `ErroreDati` quando non sono consentite.
- Ogni riga della lista conserva tre informazioni: il testo "Cognome Nome", `(id, nome, cognome)` in `Qt.UserRole` e due ruoli personalizzati (`RUOLO_CERT`, `RUOLO_DA_PAGARE`) che servono a disegnarla.

---

## 4. Il database

Un file SQLite (`persone.db`) con **due sole tabelle**: `persone` e `bonifici`. Si crea all'avvio con `init_db()`.

### 4.1 Tabella `persone`

| Colonna | Tipo | Significato |
|---|---|---|
| `id` | INTEGER, chiave primaria, si autoincrementa | Identificativo |
| `nome` | TEXT, obbligatorio | Nome |
| `cognome` | TEXT, obbligatorio | Cognome |
| `data_creazione` | TEXT, obbligatorio | Giorno in cui la persona è stata inserita (ISO). Da qui si ricavano le stagioni da mostrare |
| `ultima_modifica` | TEXT | Giorno dell'ultima modifica (ISO), aggiornato da ogni operazione |
| `scadenza_certificato` | TEXT | Scadenza del certificato medico (ISO) o vuoto se non inserito |
| `annuale` | INTEGER (0 o 1) | Tipo di abbonamento: `1` annuale, `0` a rate, vuoto (NULL) = non inserito |

Vincolo: `UNIQUE (nome COLLATE NOCASE, cognome COLLATE NOCASE)` — la coppia nome-cognome è unica in tutto il database (le maiuscole non contano).

### 4.2 Tabella `bonifici`

| Colonna | Tipo | Significato |
|---|---|---|
| `id` | INTEGER, chiave primaria, si autoincrementa | Identificativo |
| `persona_id` | INTEGER, obbligatorio | La persona a cui si riferisce (`persone.id`) |
| `stagione` | INTEGER, obbligatorio | Anno di inizio della stagione di riferimento |
| `data` | TEXT, obbligatorio | Data del bonifico (ISO) |
| `etichetta` | TEXT | Testo facoltativo per distinguere il bonifico |
| `rata` | INTEGER da 0 a 4 | 0 annuale, 1/2/3 rate, 4 altro |

Ogni quota 0–3 può esserci una sola volta per persona e stagione, mentre "altro" no ha limiti.

### 4.3 Eliminazione e coerenza

Eliminare una persona cancella prima i suoi bonifici e poi la persona, **nella stessa transazione**. Ogni scrittura usa una transazione (`_transazione`): se qualcosa va storto a metà non resta nulla di modificato.

---

## 5. Descrizione file per file

### 5.1 `app.py` — punto di avvio

Contiene la sola funzione `main()`:

- `main()` — inizializza il database (`init_db`), crea `QApplication`, imposta lo stile *Fusion* (così l'aspetto è uguale su ogni sistema) e il foglio di stile alla dimensione dei caratteri salvata, crea `MainWindow` e avvia il ciclo degli eventi.

### 5.2 `config.py` — impostazioni e costanti

Tiene i percorsi dei file, le impostazioni modificabili dall'utente e alcune costanti dell'interfaccia. Le impostazioni si leggono **sempre con le funzioni** (non copiando le costanti), così un cambiamento vale subito.

**Costanti**
- `BASE_DIR` — cartella del programma (o dell'eseguibile se impacchettato).
- `DB_PATH` — percorso di `persone.db`.
- `IMPOSTAZIONI_PATH` — percorso di `impostazioni.json`.
- `FONT_BASE` (15) — dimensione dei caratteri su cui è disegnata l'interfaccia.
- `PREDEFINITE` — i valori predefiniti delle tre impostazioni (vedi [§6](#6-il-file-delle-impostazioni)).
- `LIMITI_FONT` (11, 26) e `LIMITI_PREAVVISO` (0, 365) — intervalli ammessi.
- `COLORI_STATO` — colore del testo per ogni stato di una quota (*Pagato* verde, *Da pagare* grigio, *In ritardo* e *Scaduto* rosso).
- `ORDINAMENTI` — dizionario con le quattro voci del menu di ordinamento e la loro direzione iniziale (`True` = crescente).

**Funzioni**
- `ordine_nella_stagione(mese, giorno)` — posizione di una data dentro la stagione (settembre = primo mese, agosto = ultimo). Serve a confrontare le scadenze delle rate.
- `scadenze_valide(scadenze)` — `True` se sono tre coppie (mese, giorno) esistenti (il 29 febbraio non è ammesso) e in ordine cronologico crescente dentro la stagione.
- `_valide(dati)` — da un dizionario di impostazioni ritorna **solo** i valori accettabili.
- `carica_impostazioni()` — legge `impostazioni.json`; se manca o è rovinato usa i valori predefiniti. Viene eseguita all'importazione del modulo.
- `salva_impostazioni()` — scrive le impostazioni correnti su `impostazioni.json`.
- `imposta(scadenze_rate=None, dimensione_font=None, giorni_preavviso=None)` — cambia i valori indicati (ignorando quelli non validi) e li salva.
- `scadenze_rate()` — lista di `(mese, giorno)` delle tre rate.
- `dimensione_font()` — dimensione dei caratteri in px.
- `fattore_font()` — `dimensione_font / FONT_BASE`: di quanto sono ingranditi i caratteri; serve a ridimensionare le misure fisse.
- `giorni_preavviso()` — soglia dei giorni di preavviso del certificato.

### 5.3 `utils.py` — date

Piccole funzioni senza dipendenze.

- `fmt(iso)` — da `'2026-12-01'` a `'01/12/2026'`; ritorna `'-'` se la data manca o non è valida.
- `giorni_a_scadenza(iso)` — giorni da oggi alla data (negativi se è passata); `None` se manca o non è valida.
- `testo_data(d)` — da un oggetto `date` a `'gg/mm/aaaa'`.
- `leggi_data(testo)` — legge una data scritta a mano e ritorna un `date` oppure `None`. Accetta qualsiasi separatore (`/ - . spazio`), anni a 2 o 4 cifre (27 → 2027), cifre attaccate (`15032027`, `150327`) e il formato `aaaa-mm-gg`; accetta solo anni 1900–2100.
- `leggi_giorno_mese(testo)` — legge `gg/mm` (anche `1/9`, `01-09`, `1.9`, `0109`) e ritorna `(mese, giorno)` oppure `None`; il 29 febbraio non è ammesso.

### 5.4 `pagamenti.py` — regole sui pagamenti

Contiene la logica che decide quali bonifici sono dovuti e chi è in ritardo. Non usa Qt.

**Costanti**
- `RATA_ANNUALE` (0) e `RATA_ALTRO` (4).

**Struttura `Riga`** (`NamedTuple`) — una riga della tabella dei pagamenti:
- `id` — id del bonifico (`None` se la quota non è ancora stata pagata);
- `rata` — 0, 1, 2, 3 o 4;
- `quota` — nome mostrato (*Annuale*, *Rata 1*, *Altro*…);
- `scadenza` — scadenza della quota (`None` per "Altro" e per le stagioni passate);
- `data` — data del bonifico in formato ISO (`None` se non pagata);
- `etichetta` — testo libero ("" se manca);
- `stato` — *Pagato*, *Da pagare*, *In ritardo* o *Scaduto*.

**Funzioni**
- `stagione_di(d)` — anno di inizio della stagione a cui appartiene la data `d` (da settembre in poi è l'anno stesso, prima è l'anno precedente).
- `etichetta_stagione(s)` — `2026` → `'2026/2027'`.
- `scadenza_rata(stagione, n)` — data di scadenza della rata `n` secondo le cadenze impostate; per `n = 0` (annuale) è il 1° settembre. Le rate con mese da settembre in poi cadono nell'anno della stagione, le altre nell'anno dopo.
- `nome_quota(rata)` — `0` → *Annuale*, `1..3` → *Rata n*, `4` → *Altro*.
- `stato_pagamento(con, persona_id, oggi=None, stagione=None)` — **la funzione centrale**. Ritorna un dizionario con la situazione della persona in una stagione (di default la corrente):
  - `tipo` — tipo della stagione mostrata (corrente: quello impostato; passate: dedotto dai bonifici);
  - `tipo_attuale` — tipo di abbonamento impostato ora sulla persona;
  - `stagione`, `corrente` — la stagione e se è quella corrente;
  - `righe` — lista di `Riga`;
  - `in_ritardo` — `True` se c'è un pagamento già dovuto e non fatto (solo stagione corrente);
  - `prossima` — scadenza del primo pagamento ancora da fare (usata per l'ordinamento);
  - `messaggio` — il testo di riepilogo mostrato sopra la tabella.
- `_riga_registrata(id_, rata, data, etichetta, scadenza=None)` — crea una `Riga` per un bonifico già registrato (stato *Pagato*).
- `_storico(s, tipo_attuale, registrati)` — gestisce le stagioni passate: elenca i bonifici registrati senza controlli e senza scadenze, deducendo il tipo dai bonifici.
- `_corrente(s, tipo_attuale, annuale, registrati, oggi)` — gestisce la stagione corrente: senza abbonamento mostra solo i bonifici registrati; con l'annuale controlla la quota 0 (sempre *Scaduta* se manca); con le rate applica la regola "oggi > data" a ciascuna rata; in coda aggiunge le righe "Altro".

### 5.5 `database.py` — il database

Contiene tutto l'accesso a SQLite. Le funzioni pubbliche sono divise in scritture e letture.

**Costanti**
- `SQL_PERSONE`, `SQL_BONIFICI` — gli schemi delle due tabelle (con il segnaposto `{t}` per il nome, usato anche dalla migrazione).
- `SQL_INDICE_BONIFICI` — l'indice unico parziale sui bonifici.

**Struttura**
- `ErroreDati` (eccezione) — "operazione non consentita": il testo è scritto per l'utente. Quando viene sollevata non è stato modificato nulla.

**Creazione, migrazione, esempi**
- `init_db()` — migra un database vecchio (se serve), crea le tabelle e l'indice se mancano e, se il database è vuoto, inserisce le persone e i bonifici d'esempio.
- `_colonne(con, tabella)` — nomi delle colonne di una tabella.
- `_migra_schema(con)` — decide se serve la migrazione e la esegue in una transazione.
- `_migra_persone(con)` — ricrea `persone` con `data_creazione` e coppia nome-cognome unica.
- `_migra_bonifici(con)` — ricrea `bonifici` con `etichetta` e rata fino a 4.
- `_inserisci_persone_esempio(con)` — le 42 persone d'esempio; ritorna `True` se le ha inserite.
- `_inserisci_pagamenti_esempio(con)` — abbonamenti, bonifici correnti, storico delle stagioni passate e bonifici "altro" d'esempio.

**Funzioni interne di supporto**
- `_transazione()` — gestore di contesto: apre il database, salva se tutto va bene, annulla tutto se c'è un errore, chiude sempre.
- `_pulisci(testo)` — toglie gli spazi in eccesso.
- `_controlla_data(d)` — verifica che sia un oggetto `date`.
- `_tocca(con, persona_id)` — mette la data di oggi in `ultima_modifica`.
- `_tipo_abbonamento(con, persona_id)` — `1`, `0` o `None`; solleva `ErroreDati` se la persona non esiste.
- `_quote_presenti(con, persona_id, stagione)` — insieme delle quote 0–3 già registrate (gli "altro" non contano).

**Scritture** (tutte aggiornano `ultima_modifica`, tranne `elimina_persona`)
- `aggiungi_persona(nome, cognome)` — nome e cognome obbligatori; controlla l'unicità della coppia; imposta data di creazione e ultima modifica a oggi; ritorna l'id.
- `modifica_nome_persona(persona_id, nome, cognome)` — come sopra ma ignorando la persona stessa; ritorna `False` se non è cambiato nulla.
- `elimina_persona(persona_id)` — elimina i bonifici e poi la persona.
- `aggiorna_scadenza_certificato(persona_id, data)` — imposta la scadenza.
- `imposta_abbonamento(persona_id, annuale)` — imposta il tipo (`True` annuale, `False` a rate). Se la persona aveva già un tipo diverso e nella stagione corrente ci sono bonifici delle quote 0–3, solleva `ErroreDati` con l'avviso di sistemare prima i bonifici. Ritorna `True` se è cambiato qualcosa.
- `aggiungi_bonifico(persona_id, stagione, rata, data, etichetta=None)` — applica tutte le regole del [§3.3](#33-regole-sui-bonifici); ritorna l'id del bonifico.
- `modifica_bonifico(bonifico_id, nuova_data, etichetta=None)` — cambia data ed etichetta.
- `elimina_bonifico(bonifico_id)` — elimina rispettando la regola dell'ordine delle rate.

**Letture**
- `carica_persone(testo="", ordine="Alfabetico", crescente=True)` — le persone che contengono `testo` nel nome o cognome, già ordinate. Ritorna tuple `(id, nome, cognome, ultima_modifica, scadenza_certificato, stato_pagamenti)` con lo stato `ok` / `ritardo` / `senza_abbonamento`.
- `tutti_i_nomi()` — i "Cognome Nome" di tutte le persone (serve a calcolare la larghezza della lista).
- `carica_dettaglio(persona_id, stagione=None)` — ritorna `(nome, cognome, data_creazione, ultima_modifica, scadenza_certificato, stato_pagamento)`.
- `stagioni_disponibili(persona_id)` — le stagioni da mostrare per la persona, dalla corrente alla più vecchia (data di creazione o bonifico più antico).
- `quote_possibili(persona_id, stagione)` — le quote che si possono registrare ora, come lista `(numero, nome)`; "Altro" c'è sempre.
- `stagioni_con_dati()` — le stagioni scaricabili (dalla corrente alla più vecchia del database).
- `bonifici_stagione(stagione, ordine="persona")` — tutti i bonifici di una stagione come `(cognome, nome, quota, data, etichetta)`, ordinati per persona o per data.
- `certificati_da_segnalare()` — ritorna `(scaduti, in_scadenza)`: `[(cognome, nome, data)]` e `[(cognome, nome, data, giorni_mancanti)]`.
- `persone_in_ritardo()` — `[(cognome, nome, [quote mancanti])]` per le persone in ritardo nella stagione corrente.

### 5.6 `tema.py` — colori e stile

**Costanti**
- `PALETTE` — tutti i colori dell'applicazione (blu notte `HEADER1`, blu `HEADER2` e `ACCENTO`, sfondi `SFONDO` e `CARD`, testi `TESTO` e `TESTO2`, stati `OK`, `ATTENZIONE`, `ERRORE`, e i colori dei rettangoli della lista: `RIGA`, `ROSSO_CHIARO`, `GIALLO_CHIARO` con i relativi bordi…). **Cambiando un colore qui cambia in tutta l'interfaccia.**
- `_QSS` — il foglio di stile (QSS, simile al CSS) con segnaposto del tipo `@ACCENTO`. Le regole si agganciano ai *nomi degli oggetti* (per esempio `#header`, `#card`, `#nomeGrande`), ai tipi di widget e a due proprietà: `ruolo` (`primario`, `pericolo`) per i pulsanti e `errore` per i campi di testo non validi.
- `STILE` — lo stile alla dimensione predefinita (15 px).

**Funzioni**
- `_crea_freccia(colore, nome_file)` — disegna in un piccolo PNG (nella cartella temporanea) la freccetta dei menu a tendina; ritorna il percorso o `None` se non si può scrivere.
- `stile(dimensione=15)` — costruisce il foglio di stile: sostituisce i segnaposto con i colori e **ridimensiona in proporzione tutte le grandezze dei caratteri** rispetto a quella indicata.

### 5.7 `widgets.py` — componenti grafici riusabili

**Costanti**
- `RUOLO_CERT` — ruolo dati della riga di lista: `"scaduto"`, `"in_scadenza"` o `None` (decide il colore del rettangolo).
- `RUOLO_DA_PAGARE` — ruolo dati: `True` = pallino pieno.
- `ICONA_DIMENSIONE` — dimensione delle icone (22×22).

**Icone** (disegnate a codice con `QPainter`, quindi nessun file immagine da distribuire)
- `_icona(disegna, colore, spessore=2.0)` — crea un `QIcon` 18×18 eseguendo la funzione di disegno (a risoluzione 4×, per restare nitida).
- `icona_lente`, `icona_piu`, `icona_x`, `icona_freccia(su=True, …)`, `icona_modifica` (taccuino con penna), `icona_ingranaggio`, `icona_download`, `icona_calendario` — ognuna ritorna l'icona nel colore richiesto.

**Classe `DelegatoPersona`** (`QStyledItemDelegate`) — disegna ogni riga della lista:
- attributi: `SFONDI` (colori per rosso/giallo), `MARGINE`, `PAD_SX`, `DIAMETRO`, `SPAZIO`, `PAD_DX` e `LARGHEZZA_EXTRA` (la larghezza oltre al testo, usata per calcolare la larghezza minima della lista);
- `sizeHint(option, index)` — altezza fissa (in proporzione ai caratteri) e larghezza 0, così la riga occupa sempre tutta la larghezza disponibile;
- `paint(painter, option, index)` — rettangolo arrotondato con colore e bordo secondo `RUOLO_CERT` (bordo blu se selezionata, più chiaro al passaggio del mouse), pallino vuoto o pieno secondo `RUOLO_DA_PAGARE`, e nome (in grassetto se selezionata, accorciato con "…" se troppo lungo).

**Classe `CampoData`** (`QWidget`) — campo per scrivere una data con il calendario:
- `__init__(data=None, parent=None)` — riga di testo (oggi se `data` manca) e pulsante calendario;
- `metti_a_fuoco()` — mette il cursore nel campo con il testo selezionato;
- `valore()` — ritorna la data scritta (`date`); se non è valida segna il campo in rosso e solleva `ErroreDati`;
- `_segna_errore(errore)` — attiva o toglie il rosso;
- `_apri_calendario()` — apre il calendario a comparsa. Lo posiziona allineato a destra del pulsante, sotto di esso; se sotto non c'è posto lo apre sopra; resta sempre a 16 px dai bordi dello schermo; sugli schermi molto piccoli si rimpicciolisce.

### 5.8 `esporta.py` — i PDF

Usa `QPdfWriter` e `QTextDocument` (pagine A4, margini di 16 mm, 300 punti per pollice): il contenuto è scritto come HTML semplice e Qt lo trasforma in PDF.

- `RISOLUZIONE` (300) — risoluzione del PDF.
- `_intestazione(titolo, sottotitolo)` — titolo "JudoDesk", titolo del documento e sottotitolo con la data di creazione.
- `_sezione(titolo, nuova_pagina=False)` — titolo di sezione (con salto pagina se richiesto).
- `_vuoto(testo)` — paragrafo grigio per gli elenchi vuoti.
- `_tabella(intestazioni, righe, larghezze)` — tabella con intestazione colorata (che si ripete a ogni pagina) e righe alternate.
- `_persona(cognome, nome)` — "Cognome Nome".
- `_scrivi_pdf(percorso, corpo_html, titolo)` — crea il documento e lo scrive; imposta la pagina in unità da 96 punti per pollice, che Qt poi ingrandisce.
- `pdf_bonifici(percorso, stagione, con_ritardi=False, ordine="persona")` — tabella di tutti i bonifici della stagione (*Persona · Quota · Data · Etichetta*, oppure con la data per prima se `ordine="data"`); con `con_ritardi=True` aggiunge, su una pagina a parte, l'elenco delle persone in ritardo e di cosa.
- `pdf_certificati(percorso)` — due tabelle: certificati scaduti (*Persona · Scaduto il*) e certificati in scadenza entro il preavviso (*Persona · Scade il · Scade*, con "oggi", "domani" o "tra N giorni").

### 5.9 `dialoghi.py` — le finestre di dialogo

**Classi di base**
- `_AreaScorrevole` (`QScrollArea`) — area che prende l'altezza del contenuto ma non oltre lo schermo; se non basta, scorre. Usata dalla finestra delle impostazioni. `sizeHint()` calcola la dimensione desiderata tenendo conto dei testi a più righe.
- `_Dialogo` (`QDialog`) — base di tutti i dialoghi: titolo, descrizione, uno o due form per i campi (`self.form`, e `self.form2` con `colonne=2`) e i pulsanti Salva/Annulla.
  - `showEvent` — alla comparsa dimensiona e centra la finestra;
  - `riadatta()` — ricalcola la dimensione dopo che righe o testi cambiano, restando dentro lo schermo;
  - `_adatta()` — dà alla finestra la dimensione necessaria (evitando il limite dei 2/3 dello schermo di `adjustSize`);
  - `_dentro_lo_schermo(centra)` — centra su finestra principale e tiene tutto dentro lo schermo;
  - `esegui()` — **da ridefinire**: fa l'operazione vera e propria;
  - `accept()` — chiama `esegui()`; se solleva `ErroreDati` mostra l'avviso e lascia il dialogo aperto; se `esegui()` ritorna `False` (operazione annullata) resta aperto; altrimenti chiude.

**Dialoghi** (ognuno ridefinisce `esegui()` chiamando la funzione di `database` corrispondente)
- `DialogNuovaPersona(parent)` — nome e cognome; salva l'id in `nuovo_id`. Chiama `aggiungi_persona`.
- `DialogModificaNome(parent, persona_id, nome, cognome)` — campi precompilati. Chiama `modifica_nome_persona`.
- `DialogScadenzaCertificato(parent, persona_id, nome, scadenza_attuale)` — un `CampoData`. Chiama `aggiorna_scadenza_certificato`.
- `DialogAbbonamento(parent, persona_id, nome, annuale_attuale)` — menu *Annuale* / *A rate*. Chiama `imposta_abbonamento`.
- `DialogBonifico(parent, persona_id, nome, stagione, quote, rata_proposta=None)` — menu delle quote consentite, data (oggi) ed etichetta. Chiama `aggiungi_bonifico`.
- `DialogModificaBonifico(parent, bonifico_id, quota, stagione, data_attuale, etichetta_attuale)` — data ed etichetta. Chiama `modifica_bonifico`.
- `DialogImpostazioni(parent)` — su due colonne: le tre rate, la dimensione dei caratteri (`DIMENSIONI`), i giorni di preavviso e "Ripristina". Metodi di supporto: `_sezione(testo)` (titolo di sezione), `_nota(testo)` (testo di spiegazione), `_riempi(valori)` (riempie i campi). `esegui()` valida tutto e chiama `config.imposta`.
- `DialogEsporta(parent)` — stagione, ordine dei bonifici e, per la stagione corrente, la scelta *Certificati* / *Bonifici e ritardi*. `_stagione_corrente()` dice se è scelta la corrente; `_aggiorna()` mostra o nasconde le opzioni e aggiorna il testo di spiegazione; `esegui()` sceglie il nome del file, apre "Salva con nome", crea il PDF e offre di aprirlo.

### 5.10 `finestra.py` — la finestra principale

**Costanti e funzioni**
- `RIGHE_VISIBILI` (8) — oltre questo numero la tabella dei bonifici scorre.
- `_px(n)` — una misura fissa in px in proporzione alla dimensione dei caratteri scelta.

**Classe `MainWindow`** (`QMainWindow`)

*Stato*: `persona_id` (la persona mostrata), `nome_completo`, `nome_persona`, `cognome_persona`, `scadenza_iso`, `pag` (l'ultimo `stato_pagamento`), `quote` (le `Riga` della tabella), `crescente` (direzione dell'ordinamento), `_ordine_corrente`, `_bottoni_modifica`.

*Componenti principali*: `header` (barra blu), `btn_nuova`, `ordinamento`, `btn_direzione`, `ricerca`, `btn_impostazioni`, `btn_download`, `split` (divisore lista / scheda), `colonna_lista`, `lista`, `l_conteggio`, nella scheda `l_nome`, `l_modifica`, `btn_nome`, `btn_elimina_persona`, `l_scadenza`, `l_stato`, `btn_scadenza`, `l_tipo`, `l_tipo_info`, `btn_abbonamento`, `combo_stagione`, `l_pagamento`, `tab_bonifici`, `btn_aggiungi`, `btn_modifica`, `btn_elimina`.

*Costruzione dell'interfaccia*
- `__init__()` — costruisce tutto, collega i pulsanti ai metodi, applica le dimensioni e carica la lista.
- `_bottone(testo, ruolo=None)` — pulsante con testo (`ruolo`: `primario` o `pericolo`).
- `_strumento(icona, tooltip)` — pulsante con la sola icona per la barra blu.
- `_bottone_modifica(tooltip)` — pulsante quadrato con taccuino e penna.
- `_card()` — riquadro bianco arrotondato; ritorna `(riquadro, layout)`.
- `_titolo_sezione(testo)` — titolo di sezione in maiuscolo.
- `_crea_header()` — barra blu con tutti i controlli.
- `_crea_lista()` — riquadro con lista e conteggio.
- `_crea_dettaglio()` — la scheda a destra, dentro un'area scorrevole.
- `_applica_dimensioni()` — imposta le misure fisse (altezza barra, pulsanti, intestazione e righe della tabella) in proporzione ai caratteri.

*Impostazioni e download*
- `apri_impostazioni()` — apre il dialogo e, se confermato, chiama `_applica_impostazioni()`.
- `apri_esportazione()` — apre il dialogo di download.
- `_applica_impostazioni()` — ricarica il foglio di stile, ridimensiona, ricarica la lista (colori e ritardi dipendono dalle impostazioni) e riadatta la larghezza della lista.

*Lista*
- `_aggiorna_icona_direzione()` — mette la freccia su o giù e il suggerimento.
- `_scelto_ordinamento(indice)` — scelta di una voce del menu: se è diversa riparte dalla sua direzione iniziale; la lista torna in cima.
- `_inverti_direzione()` — inverte crescente/decrescente; la lista torna in cima.
- `_adatta_larghezza_lista()` — calcola la larghezza minima della lista dal nome più lungo del database (in grassetto, il caso peggiore).
- `aggiorna_lista(seleziona_id=None, in_cima=False)` — ricarica la lista con ricerca, ordinamento e direzione; assegna a ogni riga i dati per colore e pallino e il suggerimento; mantiene la selezione.

*Scheda della persona*
- `mostra_dettaglio(item, _prev=None)` — chiamata quando cambia la selezione; reimposta o mantiene la stagione.
- `_popola_stagioni(mantieni)` — riempie il menu delle stagioni.
- `_stagione_scelta()` — la stagione scelta nel menu.
- `_ricarica_dettaglio()` — rilegge i dati e aggiorna tutta la scheda.
- `_info_abbonamento(tipo)` — la riga di spiegazione sotto il tipo di abbonamento.
- `_mostra_stato_certificato(scadenza)` — testo e colore dello stato del certificato.
- `_colora(label, testo, colore)` — imposta testo e colore di un'etichetta.
- `_mostra_pagamenti(pag)` — riempie la tabella dei pagamenti e la riga di riepilogo.
- `_quota_selezionata()` — la `Riga` selezionata nella tabella, oppure `None`.
- `_aggiorna_pulsanti()` — attiva o disattiva i pulsanti secondo la situazione.

*Azioni dell'utente*
- `_dopo_modifica()` — ricarica lista e scheda dopo una modifica mantenendo persona e stagione.
- `_conferma(titolo, testo, etichetta_ok)` — finestra di conferma con "Annulla" come scelta predefinita; ritorna `True` se si conferma.
- `nuova_persona()` — apre il dialogo; dopo il salvataggio svuota la ricerca e seleziona la nuova persona.
- `elimina_persona_selezionata()` — conferma ed elimina la persona.
- `modifica_nome()`, `aggiorna_scadenza()`, `cambia_abbonamento()` — aprono i rispettivi dialoghi.
- `aggiungi_bonifico()` — apre il dialogo con le quote possibili; se è selezionata una quota non ancora pagata la propone.
- `modifica_bonifico()` — apre il dialogo per la riga selezionata.
- `elimina_bonifico_selezionato()` — conferma ed elimina il bonifico selezionato.

