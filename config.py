"""Configurazione condivisa: legge i segreti da variabili d'ambiente o dal file .env."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _carica_env(path: str) -> None:
    # ponytail: parser .env minimale (KEY=VALUE, # commenti) per evitare la dipendenza python-dotenv
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for riga in f:
            riga = riga.strip()
            if not riga or riga.startswith("#") or "=" not in riga:
                continue
            chiave, valore = riga.split("=", 1)
            os.environ.setdefault(chiave.strip(), valore.strip().strip('"').strip("'"))


_carica_env(os.path.join(BASE_DIR, ".env"))


def _obbligatoria(nome: str) -> str:
    valore = os.environ.get(nome, "").strip()
    if not valore:
        raise SystemExit(f"Variabile {nome} mancante: copia .env.example in .env e compilala.")
    return valore


TOKEN = _obbligatoria("TELEGRAM_BOT_TOKEN")
PASSWORD_REGISTRAZIONE = _obbligatoria("PASSWORD_REGISTRAZIONE")
