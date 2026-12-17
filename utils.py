"""Piccole funzioni di formattazione per mostrare le date."""
from datetime import date


def fmt(iso):
    """Da '2026-12-01' a '01/12/2026' ('-' se la data manca o non è valida)."""
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return "-"


def giorni_a_scadenza(iso):
    """Giorni da oggi alla data (negativi se è passata). None se la data manca o non è valida."""
    try:
        return (date.fromisoformat(iso) - date.today()).days
    except (TypeError, ValueError):
        return None