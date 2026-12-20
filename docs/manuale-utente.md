# Manuale Utente — iLabs Ultron Bot

Guida per i dipendenti che usano il bot Telegram **@iLabsUltron_bot** per le mansioni
quotidiane dell'ufficio.

## Indice

1. [Cos'è il bot e a cosa serve](#1-cosè-il-bot-e-a-cosa-serve)
2. [Come installare Telegram](#2-come-installare-telegram)
3. [Come registrarsi al bot](#3-come-registrarsi-al-bot)
4. [Come funzionano le mansioni](#4-come-funzionano-le-mansioni)
5. [Come uscire dalla lista](#5-come-uscire-dalla-lista)
6. [Tutti i comandi disponibili](#6-tutti-i-comandi-disponibili)
7. [Domande frequenti](#7-domande-frequenti)

---

## 1. Cos'è il bot e a cosa serve

iLabs Ultron è un assistente automatico su Telegram che nei giorni lavorativi invia a tutti
gli iscritti il messaggio con le mansioni da svolgere in ufficio. Ogni mansione viene
assegnata **a rotazione** a una persona diversa, in modo equo.

| Mansione | Cosa fare |
|---|---|
| 🗑️ **Spazzatura** | Portare fuori i rifiuti secondo il calendario della raccolta |
| 📬 **Posta** | Controllare la cassetta della posta |
| 🛒 **Carta igienica e Acqua** | Controllare le scorte e acquistare se finite |
| 🧹 **Sala riunioni** | Pulire e riordinare la sala riunioni |

> ℹ️ Il bot non invia messaggi il sabato, la domenica e nei giorni festivi italiani.

![Esempio di chat con il bot](screenshot/telegram.png)

---

## 2. Come installare Telegram

1. Apri l'**App Store** (iPhone) o **Google Play** (Android).
2. Cerca **Telegram** e installalo.
3. Apri Telegram, inserisci il tuo numero di telefono e conferma con il codice ricevuto via SMS.

> 💻 Telegram si può usare anche dal computer, da [web.telegram.org](https://web.telegram.org)
> o con l'app desktop.

---

## 3. Come registrarsi al bot

La registrazione si fa una sola volta.

1. In Telegram tocca la **lente di ricerca** e digita `@iLabsUltron_bot`
   (esattamente così, con la `@`).
2. Apri la chat e premi **Avvia** (Start).
3. Invia il comando `/registrati`.
4. Il bot chiede una **password**: chiedila al tuo responsabile e scrivila esattamente
   come ti viene indicata.
5. Il bot chiede **nome e cognome**: scrivili e invia (es. `Mario Rossi`).
6. Ricevi il messaggio di conferma: sei registrato e inserito in tutte le mansioni.

**Esempio di registrazione**

```
Tu:   /registrati
Bot:  👋 Benvenuto nel sistema iLabs-Ultron!
      Per registrarti inserisci la password:
Tu:   ••••••••••
Bot:  ✅ Password corretta!
      Inserisci il tuo nome e cognome con cui vuoi essere registrato:
Tu:   Mario Rossi
Bot:  🎉 Registrazione completata!
      Benvenuto/a Mario Rossi! Sei stato/a aggiunto/a a tutte le mansioni.
```

> ⚠️ Se la password è sbagliata il bot te lo segnala: ricomincia con `/registrati`.

---

## 4. Come funzionano le mansioni

Dopo la registrazione non devi fare nulla: il bot ti scrive in automatico.

- 🔔 Ogni giorno feriale ricevi il messaggio con le mansioni, ognuna assegnata a un collega
  diverso.
- 👁️ Controlla se accanto a una mansione c'è il tuo nome: se sì, tocca a te.
- 🔄 La rotazione è equa: tutti vengono estratti una volta prima che il giro ricominci, e non
  ricevi la stessa mansione due volte di fila né due mansioni nello stesso giorno.

**Esempio di messaggio giornaliero**

```
🗑️ Spazzatura — domani portano via Plastica
👤 Sara Galli

📬 Posta — controlla la posta
👤 Chiara Pellegrini

🧹 Pulizia sala riunioni
👤 Francesco Lombardi
```

La mansione **Carta igienica e Acqua** arriva in un messaggio separato, a un orario diverso.

> 📅 Il **mercoledì** il messaggio ricorda anche il passaggio dell'impresa di pulizie.
> Il **venerdì** indica sia i rifiuti del sabato sia quelli del lunedì successivo.

---

## 5. Come uscire dalla lista

1. Invia `/esci`.
2. Il bot chiede conferma: rispondi **Sì** (oppure `/annulla` per tornare indietro).
3. Ricevi la conferma: sei rimosso da tutte le mansioni.

Per rientrare in futuro basta usare di nuovo `/registrati`.

> ⚠️ Anche l'amministratore può rimuoverti dalla lista: in quel caso ricevi una notifica e
> non ricevi più messaggi.

---

## 6. Tutti i comandi disponibili

| Comando | Cosa fa |
|---|---|
| `/start` | Avvia la conversazione e mostra il messaggio di benvenuto |
| `/registrati` | Entra nella lista delle mansioni (richiede la password aziendale) |
| `/stato` | Mostra chi resta nel giro corrente di ogni mansione e l'ultimo estratto |
| `/esci` | Esce dalla lista delle mansioni (con conferma) |
| `/annulla` | Annulla l'operazione in corso |
| `/chatid` | Mostra il tuo identificativo Telegram (utile per l'assistenza) |

---

## 7. Domande frequenti

**Non ricevo messaggi dal bot.**
Verifica di aver completato `/registrati` e che Telegram abbia il permesso di inviarti
notifiche. Se il problema resta, contatta l'amministratore.

**Devo rispondere al messaggio giornaliero?**
No, è solo una notifica: leggi la tua mansione e svolgila durante la giornata.

**Ho sbagliato il nome durante la registrazione.**
Usa `/esci` e poi registrati di nuovo con `/registrati`.

**Oggi è festivo ma ho ricevuto il messaggio.**
Il bot riconosce i festivi nazionali italiani, non le chiusure aziendali. Se ricevi un
messaggio in un giorno anomalo, avvisa l'amministratore.

**Cosa significa "giro"?**
È il ciclo in cui ogni iscritto viene estratto una volta per ciascuna mansione. Finito il
giro, si ricomincia con tutti.

> 🎧 Per qualsiasi problema non risolto da questo manuale, contatta il tuo responsabile o
> l'amministratore del bot.
