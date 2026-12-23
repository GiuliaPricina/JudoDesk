inserire screen in documentazione

controllare maiusco/minuscole per nomi db

visualizzare la data oppure i giorni rimanenti?

mettere ultima modifica automatica

quando manca un'informazione allora da pallino pieno

inserisci persona unica
cambia nome e cognome

cambia data certidicato
cambia tipo pagamento
aggiungi bonifico unico (controllo con tipo pagamento)
cambia bonifico (controllo tipo pagamento)
cancella pagamento

cancella persona (e tutte le sue info annesse)
una volta terminata una stagione scarichi il pdf e lo mandi per email e cancelli tutti i dati annessi nel db

cambio stagione -> come si resetta?

ordinare bonifici per persona o per data? nel pdf

Nei PDF dei certificati le persone **senza data** non compaiono (non c'è una scadenza da mostrare). dovrebbero rientrare negli scaduti

anche negli ordinamenti -> senza data = scaduto

| File | Importa |
|---|---|
| `config.py`, `utils.py`, `tema.py` | nessun altro file del progetto |
| `pagamenti.py` | `config` |
| `database.py` | `config`, `pagamenti` |
| `widgets.py` | `config`, `database`, `tema`, `utils` |
| `esporta.py` | `config`, `database`, `pagamenti`, `tema`, `utils` |
| `dialoghi.py` | `config`, `database`, `esporta`, `pagamenti`, `utils`, `widgets` |
| `finestra.py` | `config`, `database`, `dialoghi`, `pagamenti`, `tema`, `utils`, `widgets` |



---

## 8. Come modificare il programma

| Voglio… | Dove intervenire |
|---|---|
| Cambiare un colore | `tema.py` → `PALETTE` |
| Cambiare i valori predefiniti di rate, caratteri o preavviso | `config.py` → `PREDEFINITE` (oppure dall'ingranaggio) |
| Aggiungere un modo di ordinare la lista | `config.py` → `ORDINAMENTI` e `database.py` → `carica_persone` (dizionario `chiavi`) |
| Cambiare le regole di ritardo | `pagamenti.py` → `_corrente` |
| Cambiare le regole per aggiungere/eliminare bonifici | `database.py` → `aggiungi_bonifico`, `elimina_bonifico`, `quote_possibili` |
| Cambiare l'inizio della stagione (ora 1° settembre) | `pagamenti.py` → `stagione_di`, `scadenza_rata`; `config.ordine_nella_stagione`; il testo dei dialoghi |
| Aggiungere un dato alla persona (per esempio il telefono) | `database.py` → `SQL_PERSONE` + migrazione; `carica_dettaglio`; `finestra.py` per mostrarlo; un dialogo in `dialoghi.py` per modificarlo |
| Cambiare l'aspetto dei PDF | `esporta.py` |
| Aggiungere un tipo di PDF | una funzione in `esporta.py`, una lettura in `database.py` e una scelta in `DialogEsporta` |
| Cambiare i dati d'esempio | `database.py` → `_inserisci_persone_esempio`, `_inserisci_pagamenti_esempio` |
| Aggiungere un'icona | `widgets.py` → una funzione `icona_...` che usa `_icona` |
| Aggiungere una nuova finestra di dialogo | una classe in `dialoghi.py` che estende `_Dialogo` e ridefinisce `esegui()` |

---

## 9. Limiti e note

- La **ricerca** usa il `LIKE` di SQLite, che ignora maiuscole e minuscole solo per le lettere non accentate. L'**unicità** di nome e cognome è invece controllata anche in Python con `casefold()`, che gestisce le lettere accentate.
- L'**inizio della stagione** (1° settembre) e la scadenza dell'abbonamento annuale (sempre il 1° settembre) sono fissi; si possono cambiare solo le cadenze delle tre rate.
- Le **stagioni passate** mostrano solo i bonifici registrati: non c'è nessun controllo né colonna delle scadenze.
- Nei PDF dei certificati non compaiono le persone **senza certificato inserito**; nell'elenco dei ritardi non compaiono quelle **senza abbonamento inserito** (ma nella lista hanno comunque rettangolo rosso e pallino pieno).
- Una rata si può eliminare solo se è l'ultima registrata della stagione.
- Il programma non ha una funzione di **copia di sicurezza** dei dati: per salvarli si copia il file `persone.db`.
- Le impostazioni valgono per tutto il programma (non per singola persona o stagione).
