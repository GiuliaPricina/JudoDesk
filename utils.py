# Piccole funzioni di formattazione per mostrare date e importi.
from datetime import date


def fmt(iso):
    """Da '2026-12-01' a '01/12/2026' ('-' se la data manca o non è valida)."""
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return "-"


def fmt_importo(x):
    """Da 110.0 a '110,00 €'."""
    return f"{x:.2f} €".replace(".", ",")