# Piccole funzioni di formattazione per mostrare date e importi.
from datetime import date


def fmt(iso): # '2026-12-01' -> '01/12/2026' ('-' se non è valida)
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return "-"
