# Manuale Amministratore — iLabs Ultron Bot

Guida per amministratori e manutentori del bot Telegram **@iLabsUltron_bot**: ruoli e
comandi avanzati, gestione tramite BotFather, struttura tecnica e messa in produzione.

| | |
|---|---|
| **Progetto** | iLabs Ultron Bot |
| **Versione** | 2.0 |
| **Linguaggio** | Python 3 + python-telegram-bot |
| **Piattaforma** | Telegram Bot API |
| **Sviluppatori** | Lorenzo Federici, Giovanni Fabrizi |

## Indice

1. [Amministratore e comandi avanzati](#1-amministratore-e-comandi-avanzati)
2. [Gestione del bot tramite BotFather](#2-gestione-del-bot-tramite-botfather)
3. [Struttura tecnica del progetto](#3-struttura-tecnica-del-progetto)
4. [Messa in produzione](#4-messa-in-produzione)

---

## 1. Amministratore e comandi avanzati

### 1.1 Utente normale e amministratore

| Funzione | Utente | Admin |
|---|:---:|:---:|
| Registrarsi, vedere lo stato delle mansioni, uscire dalla lista | ✔ | ✔ |
| Vedere tutti gli iscritti | ✘ | ✔ |
| Rimuovere un utente | ✘ | ✔ |
| Inviare messaggi a tutti o a una persona | ✘ | ✔ |
| Trasferire il ruolo di amministratore | ✘ | ✔ |

### 1.2 Primo avvio: assegnazione automatica del ruolo

Non serve configurare l'amministratore a mano: **il primo utente che completa
`/registrati` diventa amministratore**. Il controllo avviene in `gestore_messaggi()`
(`iLabsUltronBotRequests.py`): se `chatIds.csv` è vuoto, il nuovo utente riceve il ruolo.

- Il nome dell'amministratore è salvato in `amministratore.txt`.
- Il ruolo viene verificato a ogni comando: chat_id del mittente → nome in `chatIds.csv` →
  confronto con `amministratore.txt`.

> ⚠️ Se l'amministratore esce (`/esci`) o viene rimosso, `amministratore.txt` viene svuotato
> e nessuno ha più i privilegi. Per ripristinarli scrivere a mano nel file il nome di un
> utente registrato.

### 1.3 Comandi

| Comando | Accesso | Descrizione |
|---|---|---|
| `/start` | Tutti | Messaggio di benvenuto |
| `/registrati` | Tutti | Registrazione con password e nome |
| `/esci` | Tutti | Esce da tutte le mansioni (con conferma) |
| `/annulla` | Tutti | Annulla il flusso in corso |
| `/chatid` | Tutti | Mostra il chat_id dell'utente |
| `/stato` | Tutti | Giri correnti per ogni mansione e ultimo estratto |
| `/amministratore NOME` | Admin | Trasferisce il ruolo a un utente già registrato |
| `/rimuovi NOME` | Admin | Rimuove la persona da tutte le mansioni e la notifica |
| `/iscritti` | Admin | Elenco iscritti con nome e chat_id (l'admin è evidenziato) |
| `/messaggio` | Admin | Messaggio a tutti gli iscritti, escluso l'admin |
| `/messaggio NOME` | Admin | Messaggio privato a un solo utente |

Un utente non amministratore che prova un comando riservato riceve:
*"Solo l'amministratore può eseguire questo comando."*

**`/messaggio`** — senza argomenti chiede il testo e lo invia a tutti con il prefisso
*"Messaggio pubblico dall'amministratore"*; con un nome lo invia solo a quella persona con
il prefisso *"Messaggio privato dall'amministratore"*. In entrambi i casi `/annulla`
interrompe l'invio.

### 1.4 Flussi conversazionali

Alcuni comandi richiedono più passaggi. Lo stato è tenuto nel dizionario in memoria
`_sessioni` (`{chat_id: {"stato": ..., ...}}`).

| Comando | Stato della sessione | Risposta attesa |
|---|---|---|
| `/registrati` | `attesa_password` | Password di registrazione |
| (password corretta) | `attesa_nome` | Nome e cognome |
| `/esci` | `attesa_conferma_esci` | `Sì` |
| `/amministratore NOME` | `attesa_conferma_amministratore` | `Sì` |
| `/rimuovi NOME` | `attesa_conferma_rimuovi` | `Sì` |
| `/messaggio` | `attesa_messaggio_broadcast` | Testo del messaggio |
| `/messaggio NOME` | `attesa_messaggio_privato` | Testo del messaggio |

> ⚠️ Le sessioni non sopravvivono a un riavvio del bot: chi era a metà di un flusso deve
> ricominciare.

---

## 2. Gestione del bot tramite BotFather

[@BotFather](https://t.me/BotFather) è il bot ufficiale di Telegram per creare e
configurare i bot. Può usarlo solo l'account Telegram proprietario del bot.

### 2.1 Accesso

1. Aprire @BotFather e inviare `/mybots`.
2. Selezionare `@iLabsUltron_bot` e usare il menu che compare.

### 2.2 Nome, username e immagine

| Operazione | Come |
|---|---|
| Nome visualizzato | `/mybots` → bot → **Edit Bot** → **Edit Name** |
| Username (`@...bot`) | `/setusername` (deve finire in `bot` ed essere libero) |
| Immagine profilo | `/setuserpic`, poi inviare un'immagine quadrata JPEG/PNG |

> ⚠️ Cambiare lo username invalida i link `t.me/...` e va aggiornata la documentazione.

### 2.3 Descrizione e "about"

- **Descrizione** (`/setdescription`): testo mostrato prima di premere Start.
- **About** (`/setabouttext`): testo breve nel profilo del bot.

Si consiglia di indicare che il bot è riservato ai dipendenti e che la password di
registrazione non va comunicata all'esterno.

### 2.4 Lista comandi del menu

Il menu che compare digitando `/` si imposta con `/setcommands`. BotFather sostituisce
**sempre l'intera lista**, quindi va inviato ogni volta il blocco completo:

```
start - Messaggio di benvenuto
registrati - Permette di registrare un nuovo utente
esci - Rimuoviti dalla lista delle persone
annulla - Annulla qualsiasi operazione in corso
chatid - Mostra il tuo chat_id
stato - Mostra i giri correnti per ogni mansione
amministratore - Trasferisce il ruolo di amministratore a un altro utente specificando il nome
rimuovi - Rimuove una persona dalla lista specificando il nome
iscritti - Mostra nome e chat_id di tutti gli iscritti
messaggio - Invia un messaggio pubblico a tutti oppure un messaggio privato a uno specifico utente
```

### 2.5 Token e trasferimento della proprietà

- Il **token** si ottiene o rigenera da BotFather (`/mybots` → bot → **API Token**). Dopo
  una rigenerazione va aggiornato `TELEGRAM_BOT_TOKEN` nel file `.env` e riavviato il bot.
- **Transfer Ownership** (impostazioni del bot) passa il controllo completo a un altro
  account, token compreso. Farlo solo verso persone autorizzate.

---

## 3. Struttura tecnica del progetto

### 3.1 Panoramica

Il bot è scritto in Python 3 con `python-telegram-bot` e gira come tre processi distinti:

| File | Esecuzione | Ruolo |
|---|---|---|
| `iLabsUltronBotRequests.py` | Sempre attivo (polling) | Comandi Telegram e gestione utenti |
| `iLabsUltronTaskScheduler.py` | One-shot, es. 16:45 | Messaggio con Spazzatura, Posta, Sala riunioni |
| `iLabsUltronCartaAcqua.py` | One-shot, orario separato | Messaggio con Carta igienica e Acqua |
| `config.py` | Importato dai tre script | Legge token e password da `.env` |

### 3.2 File di dati

| File | Contenuto |
|---|---|
| `personeTotali.csv` | Elenco master degli iscritti (colonna `Persona`) |
| `chatIds.csv` | Corrispondenza `ChatId;Persona` |
| `amministratore.txt` | Nome dell'amministratore corrente |
| `assegnatiOggi.txt` | Data odierna + persone già assegnate oggi (condiviso dai due scheduler) |
| `listaSpazzatura.txt`, `listaPosta.txt`, `listaAcqua.txt`, `listaRiunioni.txt` | Persone ancora disponibili nel giro di ogni mansione |
| `ultimoSpazzatura.txt`, `ultimoPosta.txt`, `ultimoAcqua.txt`, `ultimoRiunioni.txt` | Ultimo estratto per mansione |
| `iLabsTrashManagerCalendar.csv` | Calendario annuale della raccolta rifiuti (`Mese;Giorno;Rifiuto`) |

Tutti tranne il calendario vengono creati dal bot e sono **esclusi da git** perché
contengono nomi e chat_id. Vanno modificati solo con un editor di testo (VS Code,
Notepad++), non con Excel.

### 3.3 Sezioni del codice

Ogni file è diviso in sezioni marcate da commenti separatori:

| Sezione | Contenuto |
|---|---|
| `REGISTRAZIONE` | Password (da `.env`) e dizionario `_sessioni` |
| `MANSIONI` | Dizionario con emoji, etichetta e file di ogni mansione |
| `HELPERS FILE` | `_leggi_lista`, `_salva_lista`, `_leggi_ultimo`, `_salva_ultimo` |
| `HELPERS AMMINISTRATORI` | Lettura, salvataggio e verifica del ruolo admin |
| `HELPERS UTENTI` | Aggiunta/rimozione da `personeTotali.csv` e dalle liste |
| `HELPERS MAPPATURA CHAT_ID` | Gestione di `chatIds.csv` |
| `HELPERS ASSEGNATI OGGI` | `assegnatiOggi.txt`, condiviso tra i due scheduler |
| `TrashManager` / `CartaAcqua` | Caricano le persone, scelgono gli assegnatari, compongono e inviano il messaggio |
| `HANDLERS DEI COMANDI` | Una funzione async per ogni comando |
| `GESTORE MESSAGGI` | `gestore_messaggi()` smista le risposte nei flussi |
| `ENTRY POINT` | `avviaPolling()`, `runUltron()`, `runCartaAcqua()` |

### 3.4 Gestione utenti

Alla registrazione l'utente viene aggiunto a `personeTotali.csv`, a `chatIds.csv` e a tutte
e quattro le liste mansioni. All'uscita o alla rimozione viene tolto da tutti i file; se era
l'amministratore, `amministratore.txt` viene svuotato. I file sono riletti a ogni
operazione, quindi restano coerenti anche se modificati a mano.

### 3.5 Assegnazione e anti-ripetizione

`scegliPersona()`:

1. legge i disponibili del giro corrente (`listaX.txt`);
2. esclude l'ultimo estratto (`ultimoX.txt`);
3. esclude chi è già in `assegnatiOggi.txt` (azzerato automaticamente al cambio di data);
4. sceglie a caso tra i rimasti con `random.choice()`;
5. aggiorna lista, ultimo estratto e assegnati di oggi;
6. a giro esaurito riparte da `personeTotali.csv`.

Con 2–3 iscritti, se non resta nessun candidato, viene allentato il vincolo "ultimo
estratto" ma resta sempre "una sola mansione al giorno".

### 3.6 Calendario rifiuti e promemoria

`selezionaRifiuto()` restituisce i rifiuti del **giorno successivo**; il **venerdì**
restituisce sia il sabato sia il lunedì. Le date senza voce non generano errori (nessun
rifiuto segnalato). Ogni **lunedì di dicembre** il messaggio contiene un promemoria per
aggiornare il calendario dell'anno nuovo dal sito del Comune.

### 3.7 Giorni lavorativi

`verificaDataTempo()` blocca l'invio il sabato, la domenica e nei festivi italiani
(libreria `holidays`). Le chiusure aziendali non festive non sono gestite: in quei giorni
disattivare a mano le attività pianificate.

### 3.8 Comandi di test

In `iLabsUltronBotRequests.py` sono presenti comandi di simulazione (`/test [gg/mm/aaaa]`,
`/testLunedi` … `/testVenerdi`, `/testLunediDicembre`, `/testCalendario`), disattivati in
produzione. Per usarli in un ambiente di prova togliere il commento ai rispettivi
`add_handler` in `avviaPolling()`. I messaggi di test sono marcati `[TEST]`.

### 3.9 Formattazione MarkdownV2

I messaggi usano `parse_mode="MarkdownV2"`. I caratteri `_ * [ ] ( ) ~ ` > # + - = | { } . !`
vanno preceduti da `\` quando sono testo normale: se ne occupano `_md_escape()` e `_md()`.

> ⚠️ Ogni testo dinamico (nomi, rifiuti) deve passare da queste funzioni, altrimenti Telegram
> risponde *"Bad Request: can't parse entities"* e il messaggio non parte.

---

## 4. Messa in produzione

### 4.1 Configurazione

Copiare `.env.example` in `.env` e compilare:

```ini
TELEGRAM_BOT_TOKEN=token-rilasciato-da-botfather
PASSWORD_REGISTRAZIONE=password-da-comunicare-ai-colleghi
```

`.env` non va mai committato né condiviso.

### 4.2 Windows

1. Installare `iLabsUltronBotRequests.py` come servizio in background (ad es. con
   [NSSM](https://nssm.cc/)).
2. In **Utilità di pianificazione** creare un'attività giornaliera alle 16:45 che esegue
   `python C:\percorso\ilabs-ultron-bot\iLabsUltronTaskScheduler.py`.
3. Creare una seconda attività, a un orario diverso, per `iLabsUltronCartaAcqua.py`.
4. In entrambe impostare come cartella di lavoro quella del progetto.

### 4.3 Linux

Bot sempre attivo come servizio systemd (`Restart=always`) e i due script via cron:

```cron
45 16 * * 1-5  cd /opt/ilabs-ultron-bot && .venv/bin/python iLabsUltronTaskScheduler.py
00 10 * * 1-5  cd /opt/ilabs-ultron-bot && .venv/bin/python iLabsUltronCartaAcqua.py
```

### 4.4 Checklist

- [ ] `.env` compilato con token e password
- [ ] Bot di polling attivo e raggiungibile (`/start` risponde)
- [ ] Due attività pianificate configurate su orari diversi
- [ ] Calendario rifiuti aggiornato per l'anno in corso
- [ ] Primo utente registrato (diventa amministratore)
