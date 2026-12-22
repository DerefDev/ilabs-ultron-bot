# iLabs Ultron — Bot Telegram per le mansioni d'ufficio

Bot Telegram che organizza a rotazione le **mansioni quotidiane dell'ufficio**: ogni
pomeriggio estrae chi deve portare fuori la spazzatura, controllare la posta, pulire la
sala riunioni e comprare carta igienica e acqua, e invia il messaggio a tutti gli iscritti.
Le estrazioni sono **eque**: si procede a giri completi, la stessa persona non viene estratta
due volte di fila e nessuno riceve più di una mansione nello stesso giorno.

Stack: **Python 3 · python-telegram-bot · pandas · holidays · Telegram Bot API ·
Task Scheduler / cron**.

> 📄 Sono disponibili due manuali:
> **[Manuale Amministratore](docs/manuale-amministratore.md)** (ruoli, comandi, BotFather,
> struttura tecnica, deploy) e **[Manuale Utente](docs/manuale-utente.md)**
> (installazione di Telegram, registrazione, uso quotidiano).

![Chat con il bot iLabs Ultron](docs/screenshot/telegram.png)

<sub>Messaggi generati dal codice reale del bot; i nomi delle persone sono inventati.</sub>

---

## Indice

1. [Architettura](#1-architettura)
2. [Funzionalità](#2-funzionalità)
3. [Comandi del bot](#3-comandi-del-bot)
4. [Struttura del repository](#4-struttura-del-repository)
5. [Installazione e configurazione](#5-installazione-e-configurazione)
6. [Messa in produzione](#6-messa-in-produzione)
7. [Manutenzione](#7-manutenzione)
8. [Autori](#8-autori)

---

## 1. Architettura

Il sistema è composto da **tre processi indipendenti** che condividono gli stessi file di
dati nella cartella del progetto:

```
                    ┌──────────────────────────────┐
  Utenti Telegram   │  iLabsUltronBotRequests.py   │   sempre attivo (polling)
 ◄────────────────► │  /registrati /stato /esci …  │   gestisce comandi e utenti
                    └──────────────┬───────────────┘
                                   │ legge/scrive
                    ┌──────────────▼───────────────┐
                    │  File di dati (CSV / TXT)    │   utenti, chat_id, giri,
                    │  + calendario rifiuti        │   ultimo estratto, admin
                    └──────▲───────────────▲───────┘
                           │               │
        ┌──────────────────┴───┐   ┌───────┴────────────────────┐
        │ iLabsUltronTask-     │   │ iLabsUltronCartaAcqua.py   │
        │ Scheduler.py         │   │ one-shot, orario separato  │
        │ one-shot (es. 16:45) │   │ Carta igienica e Acqua     │
        │ Spazzatura, Posta,   │   └────────────────────────────┘
        │ Sala riunioni        │
        └──────────────────────┘
```

| Processo | Esecuzione | Compito |
|---|---|---|
| `iLabsUltronBotRequests.py` | Sempre attivo in background | Riceve i comandi Telegram, gestisce registrazione, uscita, ruolo admin e messaggi |
| `iLabsUltronTaskScheduler.py` | One-shot schedulato (es. 16:45) | Estrae e invia Spazzatura, Posta e Pulizia sala riunioni |
| `iLabsUltronCartaAcqua.py` | One-shot schedulato a orario separato | Estrae e invia la mansione Carta igienica e Acqua |
| `config.py` | Importato dai tre script | Legge token e password da `.env` |

Non c'è un database: lo stato è salvato in piccoli file CSV/TXT, riletti a ogni operazione.
In questo modo i tre processi restano coerenti anche se girano in momenti diversi.

---

## 2. Funzionalità

### 2.1 Rotazione equa delle mansioni

Per ogni mansione il metodo `scegliPersona()`:

1. legge chi è ancora disponibile nel giro corrente (`listaX.txt`);
2. esclude l'ultimo estratto per quella mansione (`ultimoX.txt`);
3. esclude chi ha già una mansione oggi (`assegnatiOggi.txt`, condiviso tra i due scheduler);
4. sceglie a caso tra i candidati rimasti e aggiorna i file;
5. a giro esaurito riparte con l'elenco completo degli iscritti.

Con pochissimi utenti (2–3) il vincolo "ultimo estratto" viene allentato, ma quello
"una sola mansione al giorno" resta sempre valido.

### 2.2 Calendario della raccolta rifiuti

`iLabsTrashManagerCalendar.csv` contiene il calendario annuale della raccolta porta a porta
(colonne `Mese;Giorno;Rifiuto`). Il messaggio indica cosa esporre **il giorno dopo**; il
**venerdì** indica sia il sabato sia il lunedì successivo.

### 2.3 Giorni festivi e promemoria

- Nei weekend e nei festivi italiani (libreria `holidays`) non viene inviato nulla.
- Ogni **lunedì di dicembre** il messaggio contiene un promemoria per aggiornare il
  calendario dell'anno successivo.

### 2.4 Gestione utenti

- Registrazione protetta da password (`/registrati`), poi richiesta del nome completo.
- Il **primo utente registrato diventa amministratore**; il ruolo si può trasferire.
- L'amministratore può rimuovere utenti e inviare messaggi a tutti o a una singola persona.
- I flussi in più passaggi (registrazione, conferme, messaggi) si annullano con `/annulla`.

---

## 3. Comandi del bot

| Comando | Accesso | Descrizione |
|---|---|---|
| `/start` | Tutti | Messaggio di benvenuto |
| `/registrati` | Tutti | Registrazione con password e nome |
| `/stato` | Tutti | Chi resta nel giro corrente di ogni mansione e ultimo estratto |
| `/esci` | Tutti | Esce da tutte le mansioni (con conferma) |
| `/annulla` | Tutti | Annulla l'operazione in corso |
| `/chatid` | Tutti | Mostra il proprio chat_id |
| `/iscritti` | Admin | Elenco iscritti con chat_id |
| `/rimuovi NOME` | Admin | Rimuove una persona (con conferma) |
| `/amministratore NOME` | Admin | Trasferisce il ruolo di amministratore |
| `/messaggio` | Admin | Messaggio a tutti gli iscritti |
| `/messaggio NOME` | Admin | Messaggio privato a una persona |

I comandi di simulazione (`/test`, `/testLunedi` … `/testCalendario`) sono già presenti nel
codice ma disattivati in `avviaPolling()`: basta togliere il commento agli `add_handler`
corrispondenti per riattivarli in un ambiente di test.

---

## 4. Struttura del repository

```
ilabs-ultron-bot/
├── iLabsUltronBotRequests.py       Bot sempre attivo: comandi e gestione utenti
├── iLabsUltronTaskScheduler.py     Invio giornaliero: Spazzatura, Posta, Sala riunioni
├── iLabsUltronCartaAcqua.py        Invio giornaliero: Carta igienica e Acqua
├── config.py                       Lettura di token e password da .env
├── iLabsTrashManagerCalendar.csv   Calendario raccolta rifiuti
├── requirements.txt
├── .env.example                    Modello del file di configurazione
└── docs/
    ├── manuale-amministratore.md
    ├── manuale-utente.md
    └── screenshot/telegram.png
```

**File creati dal bot durante l'uso** (esclusi da git perché contengono dati personali):
`personeTotali.csv`, `chatIds.csv`, `amministratore.txt`, `assegnatiOggi.txt`,
`listaSpazzatura.txt`, `listaPosta.txt`, `listaAcqua.txt`, `listaRiunioni.txt` e i
corrispondenti `ultimo*.txt`.

---

## 5. Installazione e configurazione

### 5.1 Requisiti

- Python 3.10 o superiore
- Un bot Telegram creato con [@BotFather](https://t.me/BotFather) (fornisce il token)

### 5.2 Installazione

```bash
git clone https://github.com/DerefDev/ilabs-ultron-bot.git
cd ilabs-ultron-bot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 5.3 Configurazione dei segreti

```bash
cp .env.example .env             # Windows: copy .env.example .env
```

Poi modifica `.env`:

```ini
TELEGRAM_BOT_TOKEN=123456789:token-rilasciato-da-botfather
PASSWORD_REGISTRAZIONE=password-da-comunicare-ai-colleghi
```

> 🔒 Il file `.env` è escluso da git e **non va mai committato**. In alternativa le due
> variabili possono essere impostate direttamente come variabili d'ambiente del sistema.
> Se una delle due manca, gli script si fermano con un messaggio esplicito.

### 5.4 Primo avvio

```bash
python iLabsUltronBotRequests.py
```

Da Telegram, il primo utente che esegue `/registrati` diventa amministratore.

---

## 6. Messa in produzione

Servono tre processi sulla stessa macchina, tutti con la cartella del progetto come
directory di lavoro.

### Windows (Utilità di pianificazione) 

1. Avviare `iLabsUltronBotRequests.py` come servizio in background (ad es. con
   [NSSM](https://nssm.cc/)).
2. Creare un'attività giornaliera (es. 16:45) che esegue
   `python C:\percorso\ilabs-ultron-bot\iLabsUltronTaskScheduler.py`.
3. Creare una seconda attività, a un orario diverso, per
   `python C:\percorso\ilabs-ultron-bot\iLabsUltronCartaAcqua.py`.

### Linux (systemd + cron)

```cron
# crontab -e   (lun–ven; weekend e festivi sono comunque filtrati dal codice)
45 16 * * 1-5  cd /opt/ilabs-ultron-bot && .venv/bin/python iLabsUltronTaskScheduler.py
00 10 * * 1-5  cd /opt/ilabs-ultron-bot && .venv/bin/python iLabsUltronCartaAcqua.py
```

Il bot sempre attivo può girare come servizio systemd con
`ExecStart=/opt/ilabs-ultron-bot/.venv/bin/python iLabsUltronBotRequests.py` e
`Restart=always`.

---

## 7. Manutenzione

- **Calendario rifiuti:** va aggiornato ogni anno in `iLabsTrashManagerCalendar.csv`
  (il bot lo ricorda ogni lunedì di dicembre). Le date senza voce non generano errori.
- **Amministratore perso:** se l'admin esce e `amministratore.txt` resta vuoto, scrivere
  a mano nel file il nome di un utente registrato.
- **Cambio token o password:** basta modificare `.env` e riavviare il bot.
- **Profilo del bot** (nome, foto, descrizione, lista comandi): si gestisce da BotFather,
  vedi il [capitolo 2 del manuale amministratore](docs/manuale-amministratore.md#2-gestione-del-bot-tramite-botfather).

---

## 8. Autori

- **Lorenzo Federici**
- **Giovanni Fabrizi**
