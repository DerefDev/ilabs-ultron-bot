import os
import random
import holidays
from datetime import datetime, timedelta
from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
import asyncio
import pandas as pd

# Cartella dove si trova questo script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Token e password letti da .env (vedi config.py)
from config import TOKEN

# ── REGISTRAZIONE ─────────────────────────────────────────────────────────────
from config import PASSWORD_REGISTRAZIONE

# Dizionario in memoria per gestire i flussi conversazionali in corso
# Struttura: { chat_id: { "stato": "...", "dati": {...} } }
_sessioni: dict = {}

# ── MANSIONI ──────────────────────────────────────────────────────────────────

MANSIONI = {
    "spazzatura": {
        "emoji": "🗑️",
        "label": "Spazzatura",
        "file_disponibili": "listaSpazzatura.txt",
        "file_ultimo": "ultimoSpazzatura.txt",
    },
    "posta": {
        "emoji": "📬",
        "label": "Posta",
        "file_disponibili": "listaPosta.txt",
        "file_ultimo": "ultimoPosta.txt",
    },
    "acqua": {
        "emoji": "🛒",
        "label": "Carta igienica e Acqua",
        "file_disponibili": "listaAcqua.txt",
        "file_ultimo": "ultimoAcqua.txt",
    },
    "riunioni": {
        "emoji": "🧹",
        "label": "Pulizia sala riunioni",
        "file_disponibili": "listaRiunioni.txt",
        "file_ultimo": "ultimoRiunioni.txt",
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


# ── HELPERS AMMINISTRATORI ────────────────────────────────────────────────────

FILE_AMMINISTRATORE = "amministratore.txt"

def _leggi_amministratore() -> str:
    try:
        with open(_path(FILE_AMMINISTRATORE), "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""

def _salva_amministratore(nome: str) -> None:
    with open(_path(FILE_AMMINISTRATORE), "w") as f:
        f.write(nome.strip() + "\n")

def _is_amministratore(chat_id: str) -> bool:
    mapping = _leggi_chat_ids()
    nome_utente = mapping.get(chat_id, "")
    amministratore = _leggi_amministratore()
    return bool(nome_utente and nome_utente == amministratore)


# ── HELPERS UTENTI ────────────────────────────────────────────────────────────

def _leggi_persone_totali() -> list:
    try:
        df = pd.read_table(_path("personeTotali.csv"), delimiter=";")
        return [str(x["Persona"]).strip() for x in df.to_dict(orient="records") if str(x["Persona"]).strip()]
    except FileNotFoundError:
        return []

def _aggiungi_persona_csv(nome: str) -> None:
    persone = _leggi_persone_totali()
    persone.append(nome.strip())
    with open(_path("personeTotali.csv"), "w") as f:
        f.write("Persona\n")
        for p in persone:
            f.write(p + "\n")

def _rimuovi_persona_csv(nome: str) -> None:
    persone = _leggi_persone_totali()
    persone = [p for p in persone if p != nome]
    with open(_path("personeTotali.csv"), "w") as f:
        f.write("Persona\n")
        for p in persone:
            f.write(p + "\n")
    for info in MANSIONI.values():
        lista = _leggi_lista(info["file_disponibili"])
        _salva_lista(info["file_disponibili"], [p for p in lista if p != nome])
        if _leggi_ultimo(info["file_ultimo"]) == nome:
            _salva_ultimo(info["file_ultimo"], "")

def _aggiungi_persona_mansioni(nome: str) -> None:
    for info in MANSIONI.values():
        lista = _leggi_lista(info["file_disponibili"])
        if nome not in lista:
            lista.append(nome)
            _salva_lista(info["file_disponibili"], lista)


# ── HELPERS MAPPATURA CHAT_ID ─────────────────────────────────────────────────

def _leggi_chat_ids() -> dict:
    try:
        df = pd.read_table(_path("chatIds.csv"), delimiter=";", dtype=str)
        return {str(r["ChatId"]).strip(): str(r["Persona"]).strip() for r in df.to_dict(orient="records")}
    except FileNotFoundError:
        return {}

def _salva_chat_ids(mapping: dict) -> None:
    with open(_path("chatIds.csv"), "w") as f:
        f.write("ChatId;Persona\n")
        for cid, nome in mapping.items():
            f.write(f"{cid};{nome}\n")

def _registra_chat_id(chat_id: str, nome: str) -> None:
    mapping = _leggi_chat_ids()
    mapping[chat_id] = nome
    _salva_chat_ids(mapping)

def _rimuovi_chat_id(chat_id: str) -> None:
    mapping = _leggi_chat_ids()
    if chat_id in mapping:
        del mapping[chat_id]
        _salva_chat_ids(mapping)

def _md_escape(testo: str) -> str:
    caratteri_speciali = r"_*[]()~`>#+-=|{}.!"
    for c in caratteri_speciali:
        testo = testo.replace(c, f"\\{c}")
    return testo


# ── CLASSE TRASHMANAGER (usata solo per i comandi /test*) ─────────────────────

class TrashManager:

    def __init__(self):
        self.personeTotali = self.creaElencoPersone()
        self.bot = Bot(token=TOKEN)

    def creaElencoPersone(self) -> list:
        if not os.path.exists(_path("personeTotali.csv")):
            return []  # primo avvio: nessun utente registrato
        filePersone = pd.read_table(_path("personeTotali.csv"), delimiter=";")
        datiPersone = filePersone.to_dict(orient="records")
        return [x["Persona"] for x in datiPersone if str(x["Persona"]).strip()]

    def leggiCalendario(self) -> list:
        fileCalendario = pd.read_table(_path("iLabsTrashManagerCalendar.csv"), delimiter=";")
        return fileCalendario.to_dict(orient="records")

    def selezionaRifiuto(self, dataRiferimento: datetime) -> list:
        listaRifiuti = []
        datiRifiuti = self.leggiCalendario()

        domani = dataRiferimento + timedelta(days=1)
        lunedi = dataRiferimento + timedelta(days=3)

        if dataRiferimento.strftime("%A") != "Friday":
            for x in datiRifiuti:
                if int(x["Mese"]) == domani.month and int(x["Giorno"]) == domani.day:
                    if str(x["Rifiuto"]).strip() not in ("", "nan"):
                        listaRifiuti.append(x["Rifiuto"])
        else:
            for y in datiRifiuti:
                if int(y["Mese"]) == domani.month and int(y["Giorno"]) == domani.day:
                    if str(y["Rifiuto"]).strip() not in ("", "nan"):
                        listaRifiuti.append(y["Rifiuto"])
                if int(y["Mese"]) == lunedi.month and int(y["Giorno"]) == lunedi.day:
                    if str(y["Rifiuto"]).strip() not in ("", "nan"):
                        listaRifiuti.append(y["Rifiuto"])
        return listaRifiuti

    def scegliPersona(self, chiaveMansione: str, escludere: list = None) -> str:
        if escludere is None:
            escludere = []

        mansione = MANSIONI[chiaveMansione]
        ultimo = _leggi_ultimo(mansione["file_ultimo"])
        disponibili = _leggi_lista(mansione["file_disponibili"])

        if not disponibili:
            disponibili = list(self.personeTotali)

        esclusioni = set(escludere)
        if ultimo:
            esclusioni.add(ultimo)

        candidati = [p for p in disponibili if p not in esclusioni]

        if not candidati:
            candidati = [p for p in disponibili if p not in set(escludere)]

        if not candidati:
            candidati = [p for p in self.personeTotali if p not in set(escludere)]

        fortunato = random.choice(candidati)

        disponibili = [p for p in disponibili if p != fortunato]
        _salva_lista(mansione["file_disponibili"], disponibili)
        _salva_ultimo(mansione["file_ultimo"], fortunato)

        return fortunato

    def _promemoria_calendario(self) -> str:
        return (
            "\n\n📅 *Promemoria aggiornamento calendario*\n\n"
            "Tra un mese ricordati di aggiornare "
            "il calendario della raccolta rifiuti porta a porta\\.\n\n"
            "🔗 [Scarica il nuovo calendario](https://www\\.comune\\.jesi\\.an\\.it/w/calendario\\-della\\-raccolta\\-rifiuti\\-porta\\-a\\-porta)"
        )

    def componiMessaggio(self, dataRiferimento: datetime, modalitaTest: bool = False) -> str:
        if not modalitaTest and not self.verificaDataTempo(dataRiferimento):
            return ""

        rifiutiSelezionati = self.selezionaRifiuto(dataRiferimento)

        righe = []
        assegnati_oggi = []

        if modalitaTest:
            righe.append(
                f"🧪 *\\[TEST\\]* — {dataRiferimento.strftime('%A %d/%m/%Y')}\n"
            )

        if dataRiferimento.strftime("%A") == "Wednesday":
            righe.append("🧹 Oggi viene la donna delle pulizie\\.\n")

        if len(rifiutiSelezionati) == 0:
            righe.append("🗑️ *Spazzatura*: nulla da portare fuori\\. Controllate l'organico e il vetro, grazie\\.")
        elif len(rifiutiSelezionati) == 1:
            persona = self.scegliPersona("spazzatura", escludere=assegnati_oggi)
            assegnati_oggi.append(persona)
            righe.append(
                f"🗑️ *Spazzatura* — domani portano via *{self._md(rifiutiSelezionati[0])}*\n"
                f"👤 *{self._md(persona)}*"
            )
        elif len(rifiutiSelezionati) == 2:
            persona = self.scegliPersona("spazzatura", escludere=assegnati_oggi)
            assegnati_oggi.append(persona)
            righe.append(
                f"🗑️ *Spazzatura* — domani: *{self._md(rifiutiSelezionati[0])}* \\| lunedì: *{self._md(rifiutiSelezionati[1])}*\n"
                f"👤 *{self._md(persona)}*"
            )

        persona = self.scegliPersona("posta", escludere=assegnati_oggi)
        assegnati_oggi.append(persona)
        righe.append(
            f"📬 *Posta* — controlla la posta\n"
            f"👤 *{self._md(persona)}*"
        )

        persona = self.scegliPersona("acqua", escludere=assegnati_oggi)
        assegnati_oggi.append(persona)
        righe.append(
            f"🛒 *Carta igienica e Acqua* — controlla e acquista se finita\n"
            f"👤 *{self._md(persona)}*"
        )

        persona = self.scegliPersona("riunioni", escludere=assegnati_oggi)
        assegnati_oggi.append(persona)
        righe.append(
            f"🧹 *Pulizia sala riunioni*\n"
            f"👤 *{self._md(persona)}*"
        )

        messaggio = "\n\n".join(righe)

        if dataRiferimento.strftime("%A") == "Monday" and dataRiferimento.month == 12:
            messaggio += self._promemoria_calendario()

        return messaggio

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


# ── HELPERS PER I COMANDI DI TEST ─────────────────────────────────────────────

def _prossimo_giorno(nome_giorno: str) -> datetime:
    giorni = {
        "Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3,
        "Friday": 4, "Saturday": 5, "Sunday": 6
    }
    target = giorni[nome_giorno]
    oggi = datetime.today()
    delta = (target - oggi.weekday()) % 7
    if delta == 0:
        delta = 7
    return oggi + timedelta(days=delta)

def _prossimo_giorno_in_mese(nome_giorno: str, mese: int) -> datetime:
    giorni = {
        "Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3,
        "Friday": 4, "Saturday": 5, "Sunday": 6
    }
    target = giorni[nome_giorno]
    oggi = datetime.today()
    anno = oggi.year if mese >= oggi.month else oggi.year + 1
    data = datetime(anno, mese, 1)
    delta = (target - data.weekday()) % 7
    return data + timedelta(days=delta)

async def _esegui_test(update: Update, dataSimulata: datetime, rispettaCalendario: bool = False) -> None:
    chat_id = str(update.effective_chat.id)
    print(f"/test ricevuto da chat_id: {chat_id} — data simulata: {dataSimulata.strftime('%A %d/%m/%Y')}")
    trashManager = TrashManager()

    if rispettaCalendario and not trashManager.verificaDataTempo(dataSimulata):
        giorno = dataSimulata.strftime('%A %d/%m/%Y')
        await update.message.reply_text(
            f"📵 *\\[TEST\\]* — {_md_escape(giorno)}\n\n"
            "Nessun messaggio: giorno festivo, sabato o domenica\\.",
            parse_mode="MarkdownV2"
        )
        return

    messaggio = trashManager.componiMessaggio(dataRiferimento=dataSimulata, modalitaTest=True)
    await trashManager.inviaMessaggio(messaggio=messaggio, chatId=chat_id)


# ── HANDLERS DEI COMANDI ──────────────────────────────────────────────────────

async def comando_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start — messaggio di benvenuto"""
    await update.message.reply_text(
        "👋 Benvenuto nel bot iLabs-Ultron!\n\n"
        "Se non ti sei registrato come dipendente, fai /registrati"
    )

async def comando_test(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/test [gg/mm/yyyy] — simula oggi oppure una data personalizzata"""
    chat_id = str(update.effective_chat.id)
    args = context.args

    if not args:
        print(f"/test (oggi) ricevuto da chat_id: {chat_id}")
        await _esegui_test(update, datetime.today())
        return

    testo_data = args[0].strip()
    try:
        data_simulata = datetime.strptime(testo_data, "%d/%m/%Y")
    except ValueError:
        await update.message.reply_text(
            "❌ Formato data non valido\\. Usa: /test gg/mm/yyyy\n"
            "Esempio: /test 25/12/2025"
        )
        return

    print(f"/test {testo_data} ricevuto da chat_id: {chat_id}")
    await _esegui_test(update, data_simulata, rispettaCalendario=True)

async def comando_test_lunedi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testLunedi — simula un lunedì"""
    await _esegui_test(update, _prossimo_giorno("Monday"))

async def comando_test_martedi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testMartedi — simula un martedì"""
    await _esegui_test(update, _prossimo_giorno("Tuesday"))

async def comando_test_mercoledi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testMercoledi — simula un mercoledì"""
    await _esegui_test(update, _prossimo_giorno("Wednesday"))

async def comando_test_giovedi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testGiovedi — simula un giovedì"""
    await _esegui_test(update, _prossimo_giorno("Thursday"))

async def comando_test_venerdi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testVenerdi — simula un venerdì (2 rifiuti: sabato + lunedì)"""
    await _esegui_test(update, _prossimo_giorno("Friday"))

async def comando_test_lunedi_dicembre(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testLunediDicembre — simula un lunedì di dicembre (con promemoria calendario)"""
    data = _prossimo_giorno_in_mese("Monday", 12)
    await _esegui_test(update, data)

async def comando_chatid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/chatid — risponde con il proprio chat_id"""
    chat_id = update.effective_chat.id
    nome = update.effective_chat.first_name or "utente"
    await update.message.reply_text(f"Il tuo chat_id è: {chat_id}")
    print(f"/chatid — chat_id: {chat_id}, nome: {nome}")

async def comando_stato(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/stato — mostra le persone rimanenti nel giro per ogni mansione"""
    righe = ["📋 Stato giri correnti\n"]
    for chiave, info in MANSIONI.items():
        disponibili = _leggi_lista(info["file_disponibili"])
        ultimo = _leggi_ultimo(info["file_ultimo"])
        nomi = ", ".join(disponibili) if disponibili else "Giro esaurito — riparte al prossimo turno"
        righe.append(
            f"{info['emoji']} {info['label']}\n"
            f"  Rimanenti ({len(disponibili)}): {nomi}\n"
            f"  Ultimo estratto: {ultimo or 'nessuno'}"
        )
    await update.message.reply_text("\n\n".join(righe))

async def comando_test_calendario(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/testCalendario — ricorda di aggiornare il calendario tra un mese"""
    messaggio = (
        "📅 *Promemoria aggiornamento calendario*\n\n"
        "Tra un mese ricordati di aggiornare "
        "il calendario della raccolta rifiuti porta a porta\\.\n\n"
        "🔗 [Scarica il nuovo calendario](https://www\\.comune\\.jesi\\.an\\.it/w/calendario\\-della\\-raccolta\\-rifiuti\\-porta\\-a\\-porta)"
    )
    await update.message.reply_text(messaggio, parse_mode="MarkdownV2")


# ── REGISTRAZIONE NUOVI UTENTI ────────────────────────────────────────────────

async def comando_registrati(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/registrati — avvia il flusso di registrazione"""
    chat_id = str(update.effective_chat.id)

    mapping = _leggi_chat_ids()
    if chat_id in mapping:
        await update.message.reply_text(
            f"⚠️ Sei già registrato come *{_md_escape(mapping[chat_id])}*\\.\n"
            "Usa /esci se vuoi rimuoverti\\.",
            parse_mode="MarkdownV2"
        )
        return

    _sessioni[chat_id] = {"stato": "attesa_password"}
    await update.message.reply_text(
        "👋 Benvenuto nel sistema iLabs\\-Ultron\\!\n\n"
        "Per registrarti inserisci la password:",
        parse_mode="MarkdownV2"
    )

async def comando_annulla(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/annulla — annulla qualsiasi operazione in corso"""
    chat_id = str(update.effective_chat.id)
    if chat_id in _sessioni:
        del _sessioni[chat_id]
        await update.message.reply_text("❌ Operazione annullata.")
    else:
        await update.message.reply_text("ℹ️ Nessuna operazione in corso.")

async def comando_esci(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/esci — avvia il flusso per rimuoversi dalla lista"""
    chat_id = str(update.effective_chat.id)
    mapping = _leggi_chat_ids()

    if chat_id not in mapping:
        await update.message.reply_text(
            "⚠️ Non risulti registrato nel sistema.\n"
            "Usa /registrati per unirti."
        )
        return

    nome = mapping[chat_id]

    if _leggi_amministratore() == nome:
        if len(mapping) > 1:
            await update.message.reply_text(
                "⛔ Sei l'amministratore del sistema e non puoi uscire direttamente\\.\n\n"
                "Usa prima */amministratore NOME* per trasferire il ruolo a un altro membro, "
                "poi potrai usare /esci\\.",
                parse_mode="MarkdownV2"
            )
            return
        _sessioni[chat_id] = {"stato": "attesa_conferma_esci", "nome": nome, "ultimo_admin": True}
        await update.message.reply_text(
            f"Sei l'unico iscritto e amministratore del sistema\\.\n\n"
            f"Stai per rimuoverti come *{_md_escape(nome)}*: il ruolo di amministratore verrà azzerato\\.\n\n"
            "Scrivi *Sì* per confermare, oppure /annulla per tornare indietro\\.",
            parse_mode="MarkdownV2"
        )
        return

    _sessioni[chat_id] = {"stato": "attesa_conferma_esci", "nome": nome}
    await update.message.reply_text(
        f"Stai per rimuoverti dalla lista delle mansioni come *{_md_escape(nome)}*\\.\n\n"
        "Scrivi *Sì* per confermare, oppure /annulla per tornare indietro\\.",
        parse_mode="MarkdownV2"
    )


# ── PASSAGGIO RUOLO AMMINISTRATORE ───────────────────────────────────────────

async def comando_amministratore(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/amministratore NOME — trasferisce il ruolo di amministratore a NOME"""
    chat_id = str(update.effective_chat.id)

    if not _is_amministratore(chat_id):
        await update.message.reply_text(
            "⛔ Solo l'amministratore corrente può eseguire questo comando\\.",
            parse_mode="MarkdownV2"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ Specifica il nome della persona: /amministratore NOME"
        )
        return

    nuovo_nome = " ".join(context.args).strip()
    persone = _leggi_persone_totali()

    if nuovo_nome not in persone:
        await update.message.reply_text(
            f"⚠️ Il nome *{_md_escape(nuovo_nome)}* non è presente nella lista\\.",
            parse_mode="MarkdownV2"
        )
        return

    mapping = _leggi_chat_ids()
    nome_corrente = mapping.get(chat_id, "")

    if nuovo_nome == nome_corrente:
        await update.message.reply_text(
            "⚠️ Sei già tu l'amministratore\\.",
            parse_mode="MarkdownV2"
        )
        return

    _sessioni[chat_id] = {
        "stato": "attesa_conferma_amministratore",
        "nuovo_amministratore": nuovo_nome,
        "vecchio_amministratore": nome_corrente,
    }
    await update.message.reply_text(
        f"Stai per trasferire il ruolo di amministratore a *{_md_escape(nuovo_nome)}*\\.\n\n"
        "Scrivi *Sì* per confermare, oppure /annulla per tornare indietro\\.",
        parse_mode="MarkdownV2"
    )


# ── RIMOZIONE PERSONA (solo amministratore) ───────────────────────────────────

async def comando_rimuovi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/rimuovi NOME — rimuove una persona dalla lista (solo admin)"""
    chat_id = str(update.effective_chat.id)

    if not _is_amministratore(chat_id):
        await update.message.reply_text(
            "⛔ Solo l'amministratore può eseguire questo comando\\.",
            parse_mode="MarkdownV2"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "⚠️ Specifica il nome della persona: /rimuovi NOME"
        )
        return

    nome_da_rimuovere = " ".join(context.args).strip()
    persone = _leggi_persone_totali()

    if nome_da_rimuovere not in persone:
        await update.message.reply_text(
            f"⚠️ Il nome *{_md_escape(nome_da_rimuovere)}* non è presente nella lista\\.",
            parse_mode="MarkdownV2"
        )
        return

    _sessioni[chat_id] = {
        "stato": "attesa_conferma_rimuovi",
        "nome_da_rimuovere": nome_da_rimuovere,
    }
    await update.message.reply_text(
        f"Stai per rimuovere *{_md_escape(nome_da_rimuovere)}* da tutte le mansioni\\.\n\n"
        "Scrivi *Sì* per confermare, oppure /annulla per tornare indietro\\.",
        parse_mode="MarkdownV2"
    )


# ── LISTA ISCRITTI (solo amministratore) ─────────────────────────────────────

async def comando_iscritti(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/iscritti — mostra nome e chat_id di ogni iscritto (solo amministratore)"""
    chat_id = str(update.effective_chat.id)

    if not _is_amministratore(chat_id):
        await update.message.reply_text(
            "⛔ Solo l'amministratore può eseguire questo comando\\.",
            parse_mode="MarkdownV2"
        )
        return

    mapping = _leggi_chat_ids()
    amministratore = _leggi_amministratore()

    if not mapping:
        await update.message.reply_text("ℹ️ Nessun iscritto registrato al momento.")
        return

    righe = ["👥 *Iscritti registrati*\n"]
    for cid, nome in sorted(mapping.items(), key=lambda x: x[1]):
        stella = " 👑" if nome == amministratore else ""
        righe.append(f"• *{_md_escape(nome)}*{stella}\n  `{cid}`")

    righe.append(f"\n_{_md_escape(str(len(mapping)))} iscritto/i in totale_")
    await update.message.reply_text("\n\n".join(righe), parse_mode="MarkdownV2")


# ── INVIO MESSAGGIO BROADCAST / PRIVATO (solo amministratore) ────────────────

async def comando_messaggio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/messaggio [NOME] — invia un messaggio a tutti o a una persona specifica (solo admin)"""
    chat_id = str(update.effective_chat.id)

    if not _is_amministratore(chat_id):
        await update.message.reply_text(
            "⛔ Solo l'amministratore può eseguire questo comando\\.",
            parse_mode="MarkdownV2"
        )
        return

    if context.args:
        nome_destinatario = " ".join(context.args).strip()
        mapping = _leggi_chat_ids()
        cid_destinatario = next((cid for cid, n in mapping.items() if n == nome_destinatario), None)
        if not cid_destinatario:
            await update.message.reply_text(
                f"⚠️ Il nome *{_md_escape(nome_destinatario)}* non è registrato nel sistema\\.",
                parse_mode="MarkdownV2"
            )
            return
        _sessioni[chat_id] = {
            "stato": "attesa_messaggio_privato",
            "nome_destinatario": nome_destinatario,
            "cid_destinatario": cid_destinatario,
        }
        await update.message.reply_text(
            f"✉️ Invia il messaggio che vuoi mandare a *{_md_escape(nome_destinatario)}*\\.\n\n"
            "Oppure usa /annulla per tornare indietro\\.",
            parse_mode="MarkdownV2"
        )
    else:
        _sessioni[chat_id] = {"stato": "attesa_messaggio_broadcast"}
        await update.message.reply_text(
            "📢 Invia il messaggio che vuoi mandare a *tutti*\\.\n\n"
            "Oppure usa /annulla per tornare indietro\\.",
            parse_mode="MarkdownV2"
        )


# ── GESTORE MESSAGGI (flussi conversazionali) ─────────────────────────────────

async def gestore_messaggi(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Gestisce i messaggi testuali durante i flussi di registrazione e rimozione."""
    chat_id = str(update.effective_chat.id)
    testo = update.message.text.strip() if update.message.text else ""

    if chat_id not in _sessioni:
        return

    sessione = _sessioni[chat_id]
    stato = sessione.get("stato")

    # ── FLUSSO REGISTRAZIONE: step 1 — verifica password ──────────────────────
    if stato == "attesa_password":
        if testo == PASSWORD_REGISTRAZIONE:
            _sessioni[chat_id]["stato"] = "attesa_nome"
            await update.message.reply_text(
                "✅ Password corretta!\n\n"
                "Inserisci il tuo nome e cognome con cui vuoi essere registrato:"
            )
        else:
            del _sessioni[chat_id]
            await update.message.reply_text(
                "❌ Password errata. Operazione annullata.\n"
                "Riprova con /registrati."
            )

    # ── FLUSSO REGISTRAZIONE: step 2 — salva il nome ──────────────────────────
    elif stato == "attesa_nome":
        nome = testo
        if not nome or len(nome) < 2:
            await update.message.reply_text("⚠️ Nome non valido. Inserisci almeno 2 caratteri:")
            return

        persone = _leggi_persone_totali()
        nomi_registrati = list(_leggi_chat_ids().values())
        if nome in persone or nome in nomi_registrati:
            del _sessioni[chat_id]
            await update.message.reply_text(
                f"⚠️ Il nome *{_md_escape(nome)}* è già presente nella lista\\.\n"
                "Contatta un admin se pensi ci sia un errore\\.",
                parse_mode="MarkdownV2"
            )
            return

        e_primo = len(_leggi_chat_ids()) == 0

        _aggiungi_persona_csv(nome)
        _aggiungi_persona_mansioni(nome)
        _registra_chat_id(chat_id, nome)

        if e_primo:
            _salva_amministratore(nome)
            print(f"Primo utente registrato: {nome} — diventa automaticamente amministratore")

        del _sessioni[chat_id]
        print(f"Nuova persona registrata: {nome} (chat_id: {chat_id})")

        if e_primo:
            await update.message.reply_text(
                f"🎉 Registrazione completata\\!\n\n"
                f"Benvenuto/a *{_md_escape(nome)}*\\! Sei stato/a aggiunto/a a tutte le mansioni\\.\n\n"
                f"👑 Essendo il primo utente registrato, sei diventato automaticamente *amministratore*\\.",
                parse_mode="MarkdownV2"
            )
        else:
            await update.message.reply_text(
                f"🎉 Registrazione completata\\!\n\n"
                f"Benvenuto/a *{_md_escape(nome)}*\\! Sei stato/a aggiunto/a a tutte le mansioni\\.",
                parse_mode="MarkdownV2"
            )

    # ── FLUSSO MESSAGGIO BROADCAST ────────────────────────────────────────────
    elif stato == "attesa_messaggio_broadcast":
        del _sessioni[chat_id]
        mapping = _leggi_chat_ids()
        bot = Bot(token=TOKEN)
        testo_messaggio = f"📢 Messaggio pubblico dall'amministratore: \n\n{testo}"
        inviati = 0
        for cid in mapping.keys():
            if cid == chat_id:
                continue
            try:
                await bot.send_message(chat_id=cid, text=testo_messaggio)
                inviati += 1
            except Exception as e:
                print(f"Impossibile inviare broadcast a chat_id {cid}: {e}")
        print(f"Broadcast inviato a {inviati}/{len(mapping) - 1} iscritti dall'amministratore (chat_id: {chat_id})")
        await update.message.reply_text(
            f"✅ Messaggio inviato a *{_md_escape(str(inviati))}* iscritto/i\\.",
            parse_mode="MarkdownV2"
        )

    # ── FLUSSO MESSAGGIO PRIVATO ──────────────────────────────────────────────
    elif stato == "attesa_messaggio_privato":
        nome_destinatario = sessione.get("nome_destinatario", "")
        cid_destinatario = sessione.get("cid_destinatario", "")
        del _sessioni[chat_id]
        testo_messaggio = f"✉️ Messaggio privato dall'amministratore: \n\n{testo}"
        try:
            bot = Bot(token=TOKEN)
            await bot.send_message(chat_id=cid_destinatario, text=testo_messaggio)
            print(f"Messaggio privato inviato a {nome_destinatario} (chat_id: {cid_destinatario}) dall'amministratore (chat_id: {chat_id})")
            await update.message.reply_text(
                f"✅ Messaggio inviato a *{_md_escape(nome_destinatario)}*\\.",
                parse_mode="MarkdownV2"
            )
        except Exception as e:
            print(f"Impossibile inviare messaggio privato a {nome_destinatario} ({cid_destinatario}): {e}")
            await update.message.reply_text(
                f"❌ Impossibile inviare il messaggio a *{_md_escape(nome_destinatario)}*\\.",
                parse_mode="MarkdownV2"
            )

    # ── FLUSSO USCITA VOLONTARIA ──────────────────────────────────────────────
    elif stato == "attesa_conferma_esci":
        nome = sessione.get("nome", "")
        if testo.lower() in ("sì", "si", "sí"):
            _rimuovi_persona_csv(nome)
            _rimuovi_chat_id(chat_id)
            if _leggi_amministratore() == nome:
                _salva_amministratore("")
            del _sessioni[chat_id]
            print(f"Persona uscita volontariamente: {nome} (chat_id: {chat_id})")
            await update.message.reply_text(
                f"👋 *{_md_escape(nome)}* è stato/a rimosso/a da tutte le mansioni\\.\n\n"
                "Se vuoi rientrare in futuro usa /registrati\\.",
                parse_mode="MarkdownV2"
            )
        else:
            del _sessioni[chat_id]
            await update.message.reply_text("❌ Operazione annullata. Sei ancora nella lista.")

    # ── FLUSSO CAMBIO AMMINISTRATORE ─────────────────────────────────────────
    elif stato == "attesa_conferma_amministratore":
        nuovo = sessione.get("nuovo_amministratore", "")
        vecchio = sessione.get("vecchio_amministratore", "")
        if testo.lower() in ("sì", "si", "sí"):
            _salva_amministratore(nuovo)
            del _sessioni[chat_id]
            print(f"Cambio amministratore: {vecchio} → {nuovo}")
            await update.message.reply_text(
                f"👑 *{_md_escape(nuovo)}* è ora il nuovo amministratore\\.\n\n"
                f"*{_md_escape(vecchio)}* ha lasciato il ruolo di amministratore\\.",
                parse_mode="MarkdownV2"
            )
            mapping_ids = _leggi_chat_ids()
            cid_nuovo = next((cid for cid, n in mapping_ids.items() if n == nuovo), None)
            if cid_nuovo and cid_nuovo != chat_id:
                try:
                    bot = Bot(token=TOKEN)
                    await bot.send_message(
                        chat_id=cid_nuovo,
                        text=(
                            f"👑 *{_md_escape(nuovo)}*, sei diventato/a il nuovo amministratore del sistema iLabs\\-Ultron\\!\n\n"
                            f"Hai ora accesso ai comandi /amministratore, /rimuovi e /iscritti\\."
                        ),
                        parse_mode="MarkdownV2"
                    )
                except Exception as e:
                    print(f"Impossibile notificare il nuovo admin {nuovo}: {e}")
        else:
            del _sessioni[chat_id]
            await update.message.reply_text("❌ Operazione annullata. L'amministratore non è cambiato.")

    # ── FLUSSO RIMOZIONE PERSONA ──────────────────────────────────────────────
    elif stato == "attesa_conferma_rimuovi":
        nome_da_rimuovere = sessione.get("nome_da_rimuovere", "")
        if testo.lower() in ("sì", "si", "sí"):
            if _leggi_amministratore() == nome_da_rimuovere:
                _salva_amministratore("")
            _rimuovi_persona_csv(nome_da_rimuovere)
            mapping = _leggi_chat_ids()
            cid_da_rimuovere = next((cid for cid, n in mapping.items() if n == nome_da_rimuovere), None)
            if cid_da_rimuovere:
                _rimuovi_chat_id(cid_da_rimuovere)
            del _sessioni[chat_id]
            print(f"Persona rimossa dall'amministratore: {nome_da_rimuovere}")
            await update.message.reply_text(
                f"🗑️ *{_md_escape(nome_da_rimuovere)}* è stato/a rimosso/a da tutte le mansioni\\.",
                parse_mode="MarkdownV2"
            )
            if cid_da_rimuovere:
                try:
                    bot = Bot(token=TOKEN)
                    await bot.send_message(
                        chat_id=cid_da_rimuovere,
                        text=(
                            f"ℹ️ *{_md_escape(nome_da_rimuovere)}*, sei stato/a rimosso/a dal sistema iLabs\\-Ultron\\.\n\n"
                            "Se pensi ci sia un errore, contatta l'amministratore\\. "
                            "Puoi registrarti nuovamente con /registrati\\."
                        ),
                        parse_mode="MarkdownV2"
                    )
                except Exception as e:
                    print(f"Impossibile notificare la persona rimossa {nome_da_rimuovere}: {e}")
        else:
            del _sessioni[chat_id]
            await update.message.reply_text("❌ Operazione annullata. Nessuna persona è stata rimossa.")


# ── ENTRY POINT (processo sempre attivo in background) ────────────────────────

def avviaPolling() -> None:
    # print("=" * 50)
    # print("iLabsBot avviato in modalità POLLING")
    # print("Comandi disponibili:")
    # print("  /start             → benvenuto")
    # print("  /registrati        → registra un nuovo utente")
    # print("  /esci              → rimuove se stessi")
    # print("  /annulla           → annulla operazione in corso")
    # print("  /stato             → giri correnti per ogni mansione")
    # print("  /chatid            → mostra il proprio chat_id")
    # print("  /amministratore NOME → trasferisce il ruolo admin (solo admin)")
    # print("  /rimuovi NOME      → rimuove una persona (solo admin)")
    # print("  /iscritti          → lista iscritti con chat_id (solo admin)")
    # print("  /messaggio [NOME]  → invia messaggio a tutti o a uno (solo admin)")
    # print("  /test [gg/mm/yyyy] → simula invio mansioni")
    # print("  /testLunedi        → simula un lunedì")
    # print("  /testMartedi       → simula un martedì")
    # print("  /testMercoledi     → simula un mercoledì")
    # print("  /testGiovedi       → simula un giovedì")
    # print("  /testVenerdi       → simula un venerdì (2 rifiuti)")
    # print("  /testLunediDicembre → simula lunedì di dicembre")
    # print("  /testCalendario    → promemoria aggiornamento calendario")
    # print("Premi Ctrl+C per fermare.")
    # print("=" * 50)

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", comando_start))
    # app.add_handler(CommandHandler("test", comando_test))
    # app.add_handler(CommandHandler("testLunedi", comando_test_lunedi))
    # app.add_handler(CommandHandler("testMartedi", comando_test_martedi))
    # app.add_handler(CommandHandler("testMercoledi", comando_test_mercoledi))
    # app.add_handler(CommandHandler("testGiovedi", comando_test_giovedi))
    # app.add_handler(CommandHandler("testVenerdi", comando_test_venerdi))
    # app.add_handler(CommandHandler("testLunediDicembre", comando_test_lunedi_dicembre))
    app.add_handler(CommandHandler("chatid", comando_chatid))
    app.add_handler(CommandHandler("stato", comando_stato))
    # app.add_handler(CommandHandler("testCalendario", comando_test_calendario))
    app.add_handler(CommandHandler("registrati", comando_registrati))
    app.add_handler(CommandHandler("esci", comando_esci))
    app.add_handler(CommandHandler("annulla", comando_annulla))
    app.add_handler(CommandHandler("amministratore", comando_amministratore))
    app.add_handler(CommandHandler("rimuovi", comando_rimuovi))
    app.add_handler(CommandHandler("iscritti", comando_iscritti))
    app.add_handler(CommandHandler("messaggio", comando_messaggio))
    # Il gestore messaggi deve stare DOPO i CommandHandler
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, gestore_messaggi))
    app.run_polling()


if __name__ == "__main__":
    avviaPolling()
