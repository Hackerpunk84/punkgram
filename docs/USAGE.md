# PunkGram — Guida d’uso

## Avvio

```bash
cd punkgram
source venv/bin/activate
python punkgram.py
```

All’avvio compare il logo ASCII **PunkGram** e il menu numerato.

![Menu](screenshots/01-menu.png)

---

## Configurazione `.env`

Dal menu scegli **[9] CONFIG .ENV**, oppure:

```bash
python punkgram.py config
```

Inserisci:

| Chiave | Esempio | Note |
|--------|---------|------|
| `API_ID` | `12345678` | Numerico, da my.telegram.org |
| `API_HASH` | `abc...` | Stringa 32 hex |
| `PHONE` | `+39333...` | Formato internazionale |
| `SESSION_NAME` | `punkgram-session` | File `.session` locale |

Poi **[7] TEST CONNESSIONE** per verificare il login (codice SMS / 2FA al primo avvio).

![Setup](screenshots/03-setup.png)

---

## Target ammessi

```
@username
https://t.me/username
https://t.me/+INVITEHASH
'Titolo canale già nei dialog'
-100xxxxxxxxxx
```

Per invite privati non ancora accettati:

```bash
python punkgram.py people-hunt -t 'https://t.me/+HASH' --join-invite
```

---

## Flusso consigliato (canale broadcast tipo NoName)

1. **profile** — metadata, about, conteggio iscritti  
2. **messages** — ultimi post, firme, link  
3. **channel-intel** — pivot bot / URL / linked discussion  
4. **people-hunt** — path API alternate per identità  

![People-hunt](screenshots/02-people-hunt.png)

> **Tip:** lo *invite peek* espone uno sample di utenti **solo prima** del join.  
> Usa una seconda sessione Telethon non ancora membro per catturarlo.

---

## Salvataggio report

Dopo ogni modulo:

- premi **S** / conferma per salvare JSON in `output/`
- oppure flag CLI: `--save` / `-o path.json` / `--no-save`

---

## Limitazioni Telegram

| Scenario | Cosa succede |
|----------|----------------|
| Megagroup con members visibili | `members` enumera admin + iscritti |
| Broadcast + `can_view_participants=False` | `GetParticipants` → `ChatAdminRequired` |
| Già membro via invite | `CheckChatInvite` non dà più lo sample |
| Username pubblico rimosso | resolve via titolo dialog o invite |

Vedi anche [`../ROADMAP_API.txt`](../ROADMAP_API.txt).
