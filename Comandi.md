# JudoDesk

## Indice

1. [Concetti di base](#1-concetti-di-base)
2. [Installare Python recente](#2-installare-python-recente)
3. [Preparare la cartella di lavoro](#3-preparare-la-cartella-di-lavoro)
4. [Installare i pacchetti](#4-installare-i-pacchetti)
5. [Provare il programma](#5-provare-il-programma)
6. [Preparare l'icona](#6-preparare-licona-facoltativa)
7. [Creare l'.exe con PyInstaller](#7-creare-lexe-con-pyinstaller)
8. [Mettere il programma in una cartella stabile](#8-mettere-il-programma-in-una-cartella-stabile)
9. [Creare l'icona sul desktop](#9-creare-licona-sul-desktop)
10. [Spostare il programma su un altro computer](#10-spostare-il-programma-su-un-altro-computer)
11. [Riepilogo veloce dei comandi](#riepilogo-veloce-dei-comandi)

---

## 1. Concetti di base

| Termine | Significato |
|---|---|
| **Python** | Il linguaggio in cui è scritto `app.py`. Per eseguire il codice serve l'interprete Python. |
| **PySide6** | Libreria che permette a Python di creare finestre, pulsanti, liste (è il collegamento a Qt). |
| **SQLite** | Database in un solo file (`persone.db`), già incluso in Python: non va installato. |
| **pip** | Il programma che scarica e installa pacchetti Python da internet (dal sito PyPI). |
| **PyInstaller** | Programma che prende `app.py` + Python + le librerie e li impacchetta in un `.exe` che funziona anche su PC senza Python. |
| **PowerShell** | Il terminale di Windows dove scrivi i comandi. |
| **PATH** | Elenco di cartelle in cui Windows cerca i programmi quando scrivi un comando. Se un programma non è nel PATH, il comando risulta "non riconosciuto". |

---

## 2. Installare Python recente

PySide6 nelle versioni attuali richiede Python 3.9 o superiore. 

1. Vai su **python.org** → *Downloads* e scarica Python 3.12 per Windows.
2. Avvia l'installer.
3. Nella **prima schermata** spunta **"Add python.exe to PATH"**. È importante: senza questa opzione il comando `python` potrebbe non funzionare.
4. Clicca **Install Now**.
5. **Chiudi e riapri PowerShell** (altrimenti non vede il nuovo PATH).

### Verifica

```powershell
python --version
```

**Cosa fa:** chiede a Python di stampare la propria versione e termina.

## 3. Preparare la cartella di lavoro

1. Crea (o usa) la cartella `JudoDesk`.
2. Mettici dentro `app.py` (e `icona.ico`, se ce l'hai).
3. Se esistono già le cartelle `build`, `dist` e il file `JudoDesk.spec` dei tentativi precedenti, cancellali: sono file generati e verranno ricreati.

Apri PowerShell **in quella cartella** e controlla che i file ci siano:

```powershell
dir
```

- `dir` → elenca i file della cartella corrente (alias: `ls`).

### Pulizia dei tentativi precedenti (facoltativa)

```powershell
Remove-Item -Recurse -Force build, dist, JudoDesk.spec
```

- `Remove-Item` → comando PowerShell che elimina file o cartelle.
- `-Recurse` → elimina anche tutto il contenuto delle sottocartelle (senza questa opzione una cartella non vuota non viene cancellata).
- `-Force` → non chiede conferma ed elimina anche file nascosti o di sola lettura.
- `build, dist, JudoDesk.spec` → i tre elementi da eliminare, separati da virgola. Se uno non esiste, PowerShell mostra un errore innocuo.

---

## 4. Installare i pacchetti

```powershell
python -m pip install --upgrade pip
```

**Cosa fa:** aggiorna `pip` stesso all'ultima versione.
- `python` → l'interprete Python.
- `-m` → *module*: dice a Python "esegui come programma il **modulo** che ti indico di seguito". Python cerca il modulo tra le sue librerie e lo lancia.
- `pip` → il modulo da eseguire (il gestore di pacchetti).
- `install` → sottocomando di pip: scarica e installa un pacchetto.
- `--upgrade` → se il pacchetto è già installato, aggiornalo all'ultima versione disponibile (forma breve: `-U`).
- `pip` (ultimo) → il pacchetto da installare/aggiornare: in questo caso pip stesso.

**Perché `python -m pip` e non solo `pip`?** Scrivendo `python -m pip` sei sicuro che pip appartenga **esattamente a quel Python**. Se hai più versioni di Python, il semplice `pip` potrebbe installare i pacchetti in un'altra versione.

Poi:

```powershell
python -m pip install pyside6 pyinstaller
```

**Cosa fa:** scarica da PyPI e installa due pacchetti (può richiedere qualche minuto, PySide6 pesa centinaia di MB).
- `pyside6` → la libreria grafica usata da `app.py`.
- `pyinstaller` → lo strumento che crea l'`.exe`.

---

## 5. Provare il programma

```powershell
python app.py
```

**Cosa fa:** esegue il file `app.py` con Python. Se funziona così, funzionerà anche come `.exe`.

---

## 6. Preparare l'icona (facoltativa)

L'icona di un `.exe` deve essere in formato **`.ico`**.

1. Parti da un'immagine **quadrata** (PNG, almeno 256×256 pixel).
2. Convertila in `.ico` con un convertitore online (cerca "png to ico"). Scegli di includere più dimensioni (16, 32, 48, 256).
3. Salva il file come `icona.ico` nella cartella `JudoDesk`, accanto ad `app.py`.

---

## 7. Creare l'.exe con PyInstaller

### Comando completo (con icona)

```powershell
python -m PyInstaller --noconsole --onefile --clean --name JudoDesk --icon icona.ico app.py
```

| Parte | Cosa significa |
|---|---|
| `python` | Avvia l'interprete Python. |
| `-m` | Esegui un **modulo** come programma. |
| `PyInstaller` | Il modulo da eseguire. **Attenzione alle maiuscole**: con `-m` il nome è `PyInstaller`.|
| `--noconsole` | Il programma si apre **senza finestra nera del terminale** dietro. Indispensabile per un'app con interfaccia grafica. Sinonimi equivalenti: `--windowed` e `-w`. Senza questa opzione, ogni volta che avvii l'app compare anche una console. Inconveniente: con `--noconsole` non vedi messaggi di errore stampati; se l'app non si apre, prova a ricompilare senza quest'opzione per leggere gli errori. |
| `--onefile` | Crea **un unico file `.exe`** (sinonimo: `-F`). Comodo da copiare e spostare. Il rovescio: a ogni avvio l'exe si "scompatta" in una cartella temporanea, quindi la partenza è più lenta (qualche secondo) e alcuni antivirus lo segnalano più facilmente. L'alternativa è `--onedir` (il comportamento predefinito): crea una cartella con l'exe e molti file accanto; si avvia più rapidamente. |
| `--clean` | **Pulisce la cache** di PyInstaller e i file temporanei prima di compilare. Utile dopo un tentativo fallito o quando cambi qualcosa e il risultato sembra "vecchio". Non cancella `dist`. |
| `--name JudoDesk` | **Nome** dell'eseguibile (`JudoDesk.exe`) e del file di configurazione `JudoDesk.spec`. Senza questa opzione il nome sarebbe quello dello script (`app.exe`). |
| `--icon icona.ico` | **Icona** incorporata nell'exe, quella che si vede in Esplora file e sul desktop. Il file deve esistere (se non lo trova dà `FileNotFoundError`) ed essere un vero `.ico`. Sinonimo: `-i`. |
| `app.py` | Lo **script di partenza**: il file con il codice del programma. PyInstaller analizza da qui quali librerie servono. |

### Cosa viene creato

| Elemento | Contenuto |
|---|---|
| `dist\JudoDesk.exe` | **Il risultato finale**: è l'unico file che ti serve. |
| `build\` | File temporanei di lavoro. Puoi cancellarla. |
| `JudoDesk.spec` | File di configurazione della compilazione. Utile se vuoi rifare la build con le stesse opzioni (`python -m PyInstaller JudoDesk.spec`). Puoi anche cancellarlo. |

La compilazione dura circa un minuto. Le righe `INFO` sono normali; l'unica cosa che conta è che alla fine non compaia un errore (`Traceback`).

---

## 8. Mettere il programma in una cartella stabile

Il programma crea `persone.db` **accanto all'`.exe`**. Quindi:

1. Crea una cartella dedicata, per esempio `C:\JudoDesk`.
2. Copia lì `dist\JudoDesk.exe`.
3. **Non** usare `C:\Program Files` (Windows spesso vieta di scrivere lì e il database non verrebbe creato) e **non** tenere l'exe direttamente sul desktop (si sporca e si rischia di cancellare il database per sbaglio).

Se un giorno sposti l'exe, sposta anche `persone.db`, altrimenti ripartirai con un database vuoto di esempio.

---

## 9. Creare l'icona sul desktop

1. In Esplora file, vai in `C:\JudoDesk`.
2. **Tasto destro** su `JudoDesk.exe`.
3. Clicca **"Mostra altre opzioni"** (su Windows 11).
4. Scegli **Invia a → Desktop (crea collegamento)**.

Ora sul desktop c'è un collegamento con l'icona del programma: un doppio clic apre l'app. Il collegamento punta all'exe nella cartella `C:\JudoDesk`, quindi il database resta lì.

---
 
## 10. Spostare il programma su un altro computer
 
Ti servono solo due file:
 
1. **`JudoDesk.exe`**: contiene già Python, PySide6 e l'icona, quindi sull'altro PC **non** devi installare niente.
2. **`persone.db`**: serve solo se vuoi portare con te i dati inseriti. Se non lo copi, il programma ne crea uno nuovo con le 4 persone di esempio.
 
### Come fare
 
1. Sul nuovo PC crea una cartella, per esempio `C:\JudoDesk`.
2. Copia lì dentro i due file, **insieme, nella stessa cartella**. L'app cerca il database accanto all'exe.
3. Crea di nuovo il collegamento sul desktop (tasto destro sull'exe, poi "Invia a", poi "Desktop (crea collegamento)"). Il vecchio collegamento non va copiato perché punta al percorso del primo PC.

---

## Riepilogo veloce dei comandi

```powershell
python --version
cd "JudoDesk"
python -m pip install --upgrade pip
python -m pip install pyside6 pyinstaller
python app.py
python -m PyInstaller --noconsole --onefile --clean --name JudoDesk --icon icona.ico app.py
```


## Comandi per provare l'applicazione

```powershell
Remove-Item -Recurse -Force persone.db; python app.py
```