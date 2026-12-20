import os
import random
import holidays
from datetime import datetime
from telegram import Bot
import asyncio
import pandas as pd

# Cartella dove si trova questo script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Token e password letti da .env (vedi config.py)
from config import TOKEN

# ── MANSIONI ──────────────────────────────────────────────────────────────────

MANSIONI = {
    "acqua": {
        "emoji": "🛒",
        "label": "Carta igienica e Acqua",
        "file_disponibili": "listaAcqua.txt",
        "file_ultimo": "ultimoAcqua.txt",
    },
}


# ── HELPERS FILE ──────────────────────────────────────────────────────────────

def _path(filename: str) -> str:
    return os.path.join(BASE_DIR, filename)

def _leggi_lista(filename: str) -> list:
    try:
        with open(_path(filename), "r") as f:
            return [r.strip() for r in f if r.strip()]
    except FileNotFoundError:
        return []

def _salva_lista(filename: str, lista: list) -> None:
    with open(_path(filename), "w") as f:
        for nome in lista:
            f.write(nome.strip() + "\n")

def _leggi_ultimo(filename: str) -> str:
    try:
        with open(_path(filename), "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""

def _salva_ultimo(filename: str, nome: str) -> None:
    with open(_path(filename), "w") as f:
        f.write(nome.strip() + "\n")


# ── HELPERS MAPPATURA CHAT_ID ─────────────────────────────────────────────────

def _leggi_chat_ids() -> dict:
    try:
        df = pd.read_table(_path("chatIds.csv"), delimiter=";", dtype=str)
        return {str(r["ChatId"]).strip(): str(r["Persona"]).strip() for r in df.to_dict(orient="records")}
    except FileNotFoundError:
        return {}


# ── HELPERS ASSEGNATI OGGI (condiviso tra script) ─────────────────────────────

FILE_ASSEGNATI = "assegnatiOggi.txt"

def _leggi_assegnati_oggi() -> list:
    """Legge le persone già assegnate oggi. Se il file è di un altro giorno, lo azzera."""
    try:
        with open(_path(FILE_ASSEGNATI), "r") as f:
            righe = [r.strip() for r in f if r.strip()]
        if not righe:
            return []
        # Prima riga = data nel formato YYYY-MM-DD
        if righe[0] != datetime.today().strftime("%Y-%m-%d"):
            _azzera_assegnati_oggi()
            return []
        return righe[1:]
    except FileNotFoundError:
        return []

def _aggiungi_assegnato_oggi(nome: str) -> None:
    """Aggiunge una persona al file degli assegnati di oggi."""
    oggi = datetime.today().strftime("%Y-%m-%d")
    assegnati = _leggi_assegnati_oggi()
    with open(_path(FILE_ASSEGNATI), "w") as f:
        f.write(oggi + "\n")
        for p in assegnati:
            f.write(p + "\n")
        f.write(nome.strip() + "\n")

def _azzera_assegnati_oggi() -> None:
    """Svuota il file degli assegnati (nuovo giorno)."""
    with open(_path(FILE_ASSEGNATI), "w") as f:
        f.write(datetime.today().strftime("%Y-%m-%d") + "\n")


# ── CLASSE CARTAACQUA ─────────────────────────────────────────────────────────

class CartaAcqua:

    def __init__(self):
        self.personeTotali = self.creaElencoPersone()
        self.bot = Bot(token=TOKEN)

    def creaElencoPersone(self) -> list:
        if not os.path.exists(_path("personeTotali.csv")):
            return []  # primo avvio: nessun utente registrato
        filePersone = pd.read_table(_path("personeTotali.csv"), delimiter=";")
        datiPersone = filePersone.to_dict(orient="records")
        return [x["Persona"] for x in datiPersone if str(x["Persona"]).strip()]

    def scegliPersona(self, chiaveMansione: str) -> str:
        mansione = MANSIONI[chiaveMansione]
        ultimo = _leggi_ultimo(mansione["file_ultimo"])
        disponibili = _leggi_lista(mansione["file_disponibili"])

        if not disponibili:
            disponibili = list(self.personeTotali)

        # Esclude: chi ha già una mansione oggi (da file condiviso) + chi è passato per ultimo
        esclusioni = set(_leggi_assegnati_oggi())
        if ultimo:
            esclusioni.add(ultimo)

        candidati = [p for p in disponibili if p not in esclusioni]

        if not candidati:
            candidati = list(disponibili)

        if not candidati:
            candidati = list(self.personeTotali)

        fortunato = random.choice(candidati)

        disponibili = [p for p in disponibili if p != fortunato]
        _salva_lista(mansione["file_disponibili"], disponibili)
        _salva_ultimo(mansione["file_ultimo"], fortunato)
        _aggiungi_assegnato_oggi(fortunato)

        return fortunato

    def componiMessaggio(self, dataRiferimento: datetime, modalitaTest: bool = False) -> str:
        if not modalitaTest and not self.verificaDataTempo(dataRiferimento):
            return ""

        righe = []

        if modalitaTest:
            righe.append(
                f"🧪 *\\[TEST\\]* — {dataRiferimento.strftime('%A %d/%m/%Y')}\n"
            )

        persona = self.scegliPersona("acqua")
        righe.append(
            f"🛒 *Carta igienica e Acqua* — controlla e acquista se finita\n"
            f"👤 *{self._md(persona)}*"
        )

        return "\n\n".join(righe)

    def _md(self, testo: str) -> str:
        caratteri_speciali = r"_*[]()~`>#+-=|{}.!"
        for c in caratteri_speciali:
            testo = testo.replace(c, f"\\{c}")
        return testo

    def verificaDataTempo(self, dataRiferimento: datetime = None) -> bool:
        if dataRiferimento is None:
            dataRiferimento = datetime.today()
        if dataRiferimento.strftime("%A") in ["Saturday", "Sunday"]:
            return False
        if dataRiferimento.date() in holidays.Italy():
            return False
        return True

    async def inviaMessaggio(self, messaggio: str, chatId: str) -> None:
        try:
            await self.bot.send_message(chat_id=chatId, text=messaggio, parse_mode="MarkdownV2")
            print(f"Messaggio inviato a chat_id: {chatId}")
        except Exception as e:
            print(f"Errore nell'invio del messaggio a chat_id {chatId}: {e}")

    async def inviaListaMessaggi(self, listaChatIds: list, messaggio: str) -> None:
        tasks = [self.inviaMessaggio(chatId=chatId, messaggio=messaggio) for chatId in listaChatIds]
        await asyncio.gather(*tasks)


# ── ENTRY POINT (lanciato dal Task Scheduler all'orario desiderato) ───────────

def runCartaAcqua() -> None:
    cartaAcqua = CartaAcqua()
    listaChatiLabs = list(_leggi_chat_ids().keys())
    messaggio = cartaAcqua.componiMessaggio(dataRiferimento=datetime.today())
    if messaggio:
        asyncio.run(cartaAcqua.inviaListaMessaggi(listaChatIds=listaChatiLabs, messaggio=messaggio))
    return


if __name__ == "__main__":
    runCartaAcqua()
