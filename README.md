# PunkGram

**HackerPunk Telegram OSINT Toolkit** — CLI per profilazione, enum membri, harvest messaggi/media e intel su canali broadcast (membri nascosti).

![PunkGram menu](docs/screenshots/01-menu.png)

| | |
|---|---|
| **Version** | `v0.3.0-test` |
| **Author** | [@hackerpunk](https://github.com/Hackerpunk84) — PhD Curzi Fernando L. |
| **Lab** | HackerPunk Lab |
| **Blog** | [hackerpunk.it](https://hackerpunk.it) |
| **GitHub** | [Hackerpunk84/punkgram](https://github.com/Hackerpunk84/punkgram) |
| **License** | [MIT](LICENSE) |
| **Stack** | Python 3.10+, Telethon, Click, Rich |

> Uso autorizzato / laboratorio OSINT only. Non usare su target senza permesso.

---

## Video demo

Live run su **`@Team1914_official`** — profile, members, messages, media, channel-intel, track:

[![Demo PunkGram @Team1914_official](docs/video/punkgram-team1914.gif)](docs/video/punkgram-team1914.mp4)

📥 [Scarica MP4](docs/video/punkgram-team1914.mp4) · 📖 [Scheda video](docs/VIDEO.md) · 🎙 [Asciinema cast](docs/video/punkgram-team1914.cast)

---

## Screenshot

### Menu principale
![Menu](docs/screenshots/01-menu.png)

### People-hunt (broadcast / NoName-style)
![People-hunt](docs/screenshots/02-people-hunt.png)

### Setup rapido
![Setup](docs/screenshots/03-setup.png)

### Panoramica moduli
![Modules](docs/screenshots/04-modules.png)

---

## Moduli

| # | Comando | Descrizione |
|---|---------|-------------|
| 1 | `profile` | Lookup profilo user / bot / canale / gruppo |
| 2 | `members` | Enum membri + admin (megagroup); offre channel-intel / people-hunt |
| 3 | `messages` | Download / filtro messaggi |
| 4 | `media` | Download media + EXIF / GPS |
| 5 | `channel-intel` | Pivot broadcast: linked chat, bot, firme, dialog correlati |
| 6 | `people-hunt` | Path API alternate per admin/user su canali tipo NoName |
| 7 | `cybercrime` | Discovery canali threat-intel (keyword packs) |
| 8 | `track` | Fingerprint canale + ri-resolve (stile TGStat) |
| 9 | test | Verifica sessione Telethon |
| 11 | `config` | Wizard `.env` (API_ID / API_HASH / PHONE / SESSION) |

Business / monetizzazione: [`BUSINESS_PLAN.md`](BUSINESS_PLAN.md)  
Dettaglio API e roadmap: [`ROADMAP_API.txt`](ROADMAP_API.txt).

---

## Installazione

```bash
git clone https://github.com/Hackerpunk84/punkgram.git
cd punkgram
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Credenziali Telegram

1. Crea un'app su [my.telegram.org/apps](https://my.telegram.org/apps)
2. Configura `.env`:

```bash
python punkgram.py config
# oppure menu → [9] CONFIG .ENV
```

Variabili:

```env
API_ID=12345678
API_HASH=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
PHONE=+391234567890
SESSION_NAME=punkgram-session
```

3. Verifica login:

```bash
python punkgram.py
# menu → [7] TEST CONNESSIONE
```

---

## Uso

### Menu interattivo

```bash
python punkgram.py
```

### Comandi diretti

```bash
python punkgram.py profile  -t @username
python punkgram.py members  -t @somepublicgroup --max-members 50
python punkgram.py messages -t @somepublicgroup --limit 20
python punkgram.py media    -t @somepublicgroup --limit 5
python punkgram.py channel-intel -t 'https://t.me/+INVITE' --join-invite
python punkgram.py people-hunt   -t 'https://t.me/+INVITE' --join-invite --save
```

### Formati target

- `@username`
- `https://t.me/name`
- `https://t.me/+INVITE` (usa `--join-invite` se non sei ancora membro)
- `'Titolo canale'` (se già nei dialog della sessione)

---

## Cybercrime discovery + channel track

```bash
# Keyword packs per categoria (cyber / crypto / drugs / weapons / documents / terrorism / fraud)
python punkgram.py cybercrime --pack drugs --max-queries 8 --save
python punkgram.py cybercrime --pack terrorism --max-queries 8 --save
python punkgram.py cybercrime --pack all --max-queries 20 --save

# Registra firma (ID stabile + about/content hashes + username history)
python punkgram.py track add -t '@canale' -L watched
python punkgram.py track list
python punkgram.py track resolve -i CHANNEL_ID
```

Dopo rename/`@username` rimosso, `track resolve` prova: entity id → username history → `contacts.Search` → `SearchGlobal` su snippet.

## People-hunt (broadcast chiusi)

Su canali `broadcast=True` con `can_view_participants=False` la member list non è esposta. PunkGram prova path alternativi:

1. **Invite peek** — `CheckChatInvite` sample (meglio **prima** del join)
2. **Admins / Bots** filters
3. **Alphabet search** — `ChannelParticipantsSearch(a-z0-9_)`
4. **contacts.Search** — token da titolo/about
5. **Mention harvest** + resolve
6. **GetParticipant** / **GetFullUser**

```bash
python punkgram.py people-hunt -t 'https://t.me/+HASH' --join-invite -o output/people.json --save
```

---

## Output

- Report a video (Rich)
- JSON opzionale in `output/`
- SQLite opzionale (`--db` sui moduli che lo supportano)
- Media in `output/media/`

I path `output/`, `logs/`, `*.session`, `.env` sono in `.gitignore`.

---

## Struttura

```
punkgram/
├── punkgram.py          # CLI + menu (entry point)
├── ui.py                # Branding / menu / prompt
├── i18n.py              # EN/IT strings
├── client.py            # Telethon client + resolve target/invite
├── config.py            # .env wizard
├── utils.py             # JSON / SQLite helpers
├── modules/
│   ├── profile.py
│   ├── members.py
│   ├── messages.py
│   ├── media.py
│   ├── channel_intel.py
│   ├── people_hunt.py
│   ├── cybercrime.py
│   └── channel_track.py
├── docs/
│   ├── USAGE.md         # Guida d’uso (+ video embed)
│   ├── VIDEO.md         # Scheda demo live
│   ├── screenshots/
│   └── video/
│       ├── punkgram-team1914.mp4
│       ├── punkgram-team1914.gif
│       ├── punkgram-team1914.cast
│       └── demo_team1914.sh
├── ROADMAP_API.txt
├── BUSINESS_PLAN.md
├── LICENSE
└── requirements.txt
```

Documentazione video: [`docs/VIDEO.md`](docs/VIDEO.md) · guida: [`docs/USAGE.md`](docs/USAGE.md)

---

## Versioni

| Tag | Note |
|-----|------|
| `v0.1.0-test` | Baseline: profile, members, messages, media, channel-intel |
| `v0.2.0-test` | People-hunt + roadmap API |
| `v0.3.0-test` | Cybercrime discovery + channel fingerprints (TGStat-style) |

Release tarball locali (non versionati): `releases/punkgram-v*.tar.gz`.

---

## Disclaimer

Tool pensato per **esercitazioni OSINT autorizzate** e hardening. L’operatore è responsabile del rispetto di leggi, ToS Telegram e scope autorizzato.

---

## Credits

**PunkGram** — HackerPunk Lab  
Author: **@hackerpunk — PhD Curzi Fernando L.**  
Blog: [https://hackerpunk.it](https://hackerpunk.it)  
GitHub: [https://github.com/Hackerpunk84/punkgram](https://github.com/Hackerpunk84/punkgram)  
Contact: `hackerpunk2020@gmail.com`

Metodologia di riferimento: toolkit OSINT Telegram (Hackers-Arise).
