"""Impostazioni e costanti dell'applicazione. Qui si cambiano importi, scadenze e percorsi."""
import os
import sys

# Il database sta accanto al programma (o all'.exe una volta impacchettato)
BASE_DIR = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "persone.db")

# Giorni di preavviso per il certificato medico "in scadenza"
GIORNI_PREAVVISO = 30

# --- Regole di pagamento ---
# La "stagione" inizia a settembre: dal 1/9/2026 al 31/8/2027 è la stagione 2026/2027.
# Scadenze delle 3 rate (mese, giorno): settembre, dicembre, marzo (dell'anno solare successivo)
SCADENZE_RATE = [(9, 1), (12, 1), (3, 1)]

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