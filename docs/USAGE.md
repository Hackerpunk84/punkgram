# PunkGram — Guida d’uso

## Video demo

Registrazione live su `@Team1914_official` (profile → members → messages → media → channel-intel → track):

![Demo live PunkGram](video/punkgram-team1914.gif)

- **MP4:** [punkgram-team1914.mp4](video/punkgram-team1914.mp4)
- **Dettagli / comandi:** [VIDEO.md](VIDEO.md)

<video controls width="100%" src="video/punkgram-team1914.mp4">
  <a href="video/punkgram-team1914.mp4">Scarica il video demo</a>
</video>

---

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

Dal menu scegli **[11] CONFIG**, oppure:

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

Poi **[9] TEST** per verificare il login (codice SMS / 2FA al primo avvio).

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
