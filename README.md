# PunkGram

**HackerPunk Telegram OSINT Toolkit** — CLI per profilazione, enum membri, harvest messaggi/media, intel su broadcast, discovery cybercrime, **catena OSINT automatica** e **watchlist operatori** (rintraccio cross-canale).

![PunkGram menu](docs/screenshots/01-menu.png)

| | |
|---|---|
| **Version** | `v0.4.2-test` |
| **Author** | [@hackerpunk2019](https://github.com/hackerpunk2019) — PhD Curzi Fernando L. |
| **Lab** | HackerPunk Lab |
| **Blog** | [hackerpunk.it](https://hackerpunk.it) |
| **GitHub** | [hackerpunk2019/punkgram](https://github.com/hackerpunk2019/punkgram) |
| **License** | [MIT](LICENSE) |
| **Stack** | Python 3.10+, Telethon, Click, Rich |

> Uso autorizzato / laboratorio OSINT only. Non usare su target senza permesso.

---

## Video demo

Demo PunkGram in **due parti** (1080p):

### Parte 1
[![PunkGram demo — Parte 1](docs/video/punkgram-demo-parte1.gif)](docs/video/punkgram-demo-parte1.mp4)

📥 [Scarica Parte 1](docs/video/punkgram-demo-parte1.mp4)

### Parte 2
[![PunkGram demo — Parte 2](docs/video/punkgram-demo-parte2.gif)](docs/video/punkgram-demo-parte2.mp4)

📥 [Scarica Parte 2](docs/video/punkgram-demo-parte2.mp4)

📖 [Scheda video](docs/VIDEO.md)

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

## Indagini guidate (menu principale)

All’avvio `python punkgram.py` apre un menu **procedurale** (non una lista di moduli grezzi):

| # | Voce | Cosa fa |
|---|------|---------|
| **1** | **Known target** | Caso guidato: profile → members/intel/people → media → track → grafo → pivot opz. |
| **2** | **Discover** | Pack cybercrime → chain → dossier in `output/cases/` |
| **3** | **Monitor** | Watchlist list / add / hunt (+ offri Sherlock) |
| **4** | **My cases** | Elenco cartelle caso + path grafo/dossier |
| **5** | **Advanced** | Moduli singoli (profile, people-hunt, pivot, …) |
| **6** | **Guides** | Playbook in-tool: come procedere nelle ricerche |
| **9** | **System** | test / config / lang / credits |

Default INVIO → **1 Known target**. Ogni indagine salva sotto `output/cases/<slug>_<timestamp>/` (`manifest.json`, JSON, `dossier.md`, `*_graph.html`).  
All’avvio di 1/2/3 compare il playbook della situazione; catalogo: menu **6** o `python punkgram.py guides`.

### Come usarlo (in breve)

1. (Opzionale) menu **6 Guides** se non sai da dove partire.
2. `python punkgram.py` → **1 Known target** (o **2 Discover** se non hai un canale).
3. Inserisci `@` / invite `t.me/+…` / titolo / id.
4. Apri in `output/cases/…` il file **`dossier.md`** e il **`*_graph.html`**.
5. Metti in **watchlist** solo gli utenti a confidenza **ALTA** (o membership confermata), poi **3 Monitor**.

Guida completa (identità aggregate, confidenza, membership, fonti): **[`docs/USAGE.md`](docs/USAGE.md)#identità-aggregate-e-come-leggere-i-report**.

### Identità aggregate — in una frase

Su canali con lista membri nascosta PunkGram **non** scarica “tutti gli iscritti”: aggrega **piste** da più API (admin, **linked discussion**, peek invite, mention, forward, reaction…) in un’unica riga per `user_id`.  
**ALTA** = priorità · **MEDIA** = lead · **BASSA** = da verificare · le **fonti** spiegano *come* li abbiamo trovati, non che siano staff.  
Su FloodWait il client **abortisce/skip** (niente hang da sleep Telethon).

---

## Moduli (CLI / menu Advanced)

| Comando | Descrizione |
|---------|-------------|
| `profile` | Lookup profilo user / bot / canale / gruppo (+ common chats) |
| `members` | Enum membri + admin (megagroup) |
| `messages` | Download / filtro messaggi |
| `media` | Download media + EXIF / GPS |
| `channel-intel` | Pivot broadcast: linked chat, bot, firme, dialog correlati |
| `people-hunt` | Path API alternate (linked discussion, reactions, forwards, peek, GetParticipant) |
| `cybercrime` | Discovery canali threat-intel (keyword packs) |
| `chain` | Catena automatica → dossier + grafo (+ case folder) |
| `watchlist` | Operator watchlist — `list` / `add` / **`hunt`** |
| `track` | Fingerprint canale + ri-resolve |
| `pivot` | Username → **Sherlock** (cross-platform) |
| `guides` | Playbook ricerca (interactive o `-t overview|known|…`) |
| `web` | UI locale Flask (`http://127.0.0.1:8787/`) — jobs, cases, reclaim |
| `session-reclaim` | Libera clone `sessions/run_*` + VACUUM |
| `config` / `lang` / `credits` | Sistema |

CLI + flag: [`docs/USAGE.md`](docs/USAGE.md) · Changelog: [`CHANGELOG.md`](CHANGELOG.md) · Business: [`BUSINESS_PLAN.md`](BUSINESS_PLAN.md) · API: [`ROADMAP_API.txt`](ROADMAP_API.txt)

---

## Installazione

```bash
git clone https://github.com/hackerpunk2019/punkgram.git
cd punkgram
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# Telethon, Rich, Pillow/piexif, aiosqlite, sherlock-project (pivot),
# Flask + Waitress (UI locale: python punkgram.py web)
```

### Credenziali Telegram

1. Crea un'app su [my.telegram.org/apps](https://my.telegram.org/apps)
2. Configura `.env`:

```bash
python punkgram.py config
# oppure menu → 9 System → 12 CONFIG
```

```env
API_ID=12345678
API_HASH=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
PHONE=+391234567890
SESSION_NAME=punkgram-session
LANGUAGE=it
```

3. Verifica login:

```bash
python punkgram.py
# menu → 9 System → 11 TEST
```

---

## Uso

Guida completa: **[`docs/USAGE.md`](docs/USAGE.md)**.

### Menu interattivo

```bash
python punkgram.py
python punkgram.py --help
python punkgram.py <comando> -h
```

### Comandi diretti (esempi)

```bash
# Lookup & content
python punkgram.py profile  -t @username --save
python punkgram.py members  -t @gruppo --max-members 50 --preview 20 --save
python punkgram.py messages -t @canale -l 50 -k keyword --since 2024-01-01 --save
python punkgram.py media    -t @canale -l 5 --max-mb 15 --timeout 120 --save

# Broadcast / NoName
python punkgram.py channel-intel -t 'https://t.me/+INVITE' --join-invite -l 200 --save
python punkgram.py people-hunt   -t 'https://t.me/+INVITE' --join-invite --save
python punkgram.py people-hunt -t 'NoName057(16)🇷🇺' --invite-link 'https://t.me/+HASH' --peek-session other-session --save

# Pipeline strutturale
python punkgram.py cybercrime --pack fraud --deep --max-queries 8 --save
python punkgram.py chain -p fraud --pick 2
python punkgram.py chain -t '@phishing_kit' --images-only
python punkgram.py watchlist add -t @BlgFat --label operator
python punkgram.py watchlist hunt --pack fraud --save
python punkgram.py watchlist hunt -t @publicmegagroup --save
python punkgram.py watchlist list

# Fingerprint / re-resolve
python punkgram.py track add -t @canale -L watched --save
python punkgram.py track list -L cybercrime
python punkgram.py track show -i CHANNEL_ID
python punkgram.py track resolve -i CHANNEL_ID
python punkgram.py track purge

# Pivot Sherlock (Hackers-Arise style)
python punkgram.py pivot -u marik_crow --save
python punkgram.py pivot -s @publicgroup --limit 5 --save
python punkgram.py pivot --from-json output/people_hunt_….json --limit 3 --save
python punkgram.py pivot --extract-only -s @gruppo --limit 50

# Sistema
python punkgram.py config
python punkgram.py lang it
python punkgram.py session-reclaim   # libera sessions/run_* + VACUUM
python punkgram.py web               # UI locale http://127.0.0.1:8787/
```

### Flag comuni

| Flag | Effetto |
|------|---------|
| `-t` / `--target` | `@user` · `t.me/…` · `t.me/+INVITE` · titolo dialog · id |
| `--join-invite` | Auto-join invite privato |
| `--save` / `--no-save` / `-o PATH` | Controllo salvataggio JSON |
| `--db` | Anche SQLite (profile / members / messages) |

### Chain — flag principali

| Flag | Default | Note |
|------|---------|------|
| `-p` / `--pack` | `fraud` | Pack discovery di partenza |
| `--pick` | `2` | Quanti target soft top (megagroup-first) |
| `-t` / `--target` | — | Salta discovery: un solo target |
| `--images-only` | on | Solo foto/image/* per EXIF/GPS |
| `--out-dir` | `output/cases/chain_<stamp>/` | Case folder: JSON/MD + grafo HTML |

### Watchlist — sottocomandi

| Comando | Flag | Note |
|---------|------|------|
| `watchlist` / `list` | `--min-confidence` | Elenca operatori salvati |
| `watchlist add` | `-t`, `-L`, `--confidence` | Aggiunge @user / user id |
| `watchlist hunt` | `-t`, `-p`, `--max-soft` | Cerca watched id su common chats, megagroup, msg |

`hunt` usa: **GetCommonChats** · soft dialogs · fingerprint DB · GetParticipant · ParticipantsSearch · message sender/mention/forward → aggiorna `user_watchlist_sightings`.

### Cybercrime — flag principali

| Flag | Default | Note |
|------|---------|------|
| `-p` / `--pack` | `hacktivism` | Pack o `all` / `custom` |
| `-q` / `--query` | — | Query extra (ripetibile) |
| `--max-queries` | `10` | Limite query |
| `--no-posts` | off | Skip `SearchPosts` (Premium) |
| `--deep` | off | Varianti + username probe + dialog scan + pivot |

Ranking hit: **megagroup > no-username > non-broadcast**.

### Track — sottocomandi

| Comando | Flag | Note |
|---------|------|------|
| `track add` | `-t`, `-L`, `--join-invite` | Registra firma |
| `track list` | `-L` | Auto-purge noise cybersec |
| `track show` | `-i ID` | Dettaglio firma |
| `track resolve` | `-i ID` | Ri-trova canale (match stretto) |
| `track purge` | — | Rimuove FP spurii |

### Formati target

- `@username`
- `https://t.me/name`
- `https://t.me/+INVITE` (usa `--join-invite` se non sei ancora membro)
- `'Titolo canale'` (se già nei dialog)
- id numerico user/canale

### Sessioni isolate

Ogni avvio clona `SESSION_NAME.session` in `sessions/<name>/run_<pid>_*.session`. Processi paralleli non condividono il SQLite Telethon; auth syncata alla canonica in uscita.

---

## People-hunt (broadcast chiusi)

Su canali `broadcast=True` con `can_view_participants=False` la member list non è esposta. Path alternativi:

1. **Invite peek** — `CheckChatInvite` sample (meglio **prima** del join)
2. **Admins / Bots** filters
3. **Alphabet search** — `ChannelParticipantsSearch(a-z0-9_)`
4. **contacts.Search** — token da titolo/about
5. **Mention / reactions / forwards** + resolve
6. **GetParticipant** anti-noise + **GetFullUser**

---

## Output

- Report a video (Rich) — guida «Come leggere», confidenza, legenda
- **Casi indagine:** `output/cases/<slug>_<timestamp>/` (`manifest.json`, JSON, `dossier.md`, grafo HTML)
- JSON ad hoc in `output/` (moduli Advanced / CLI)
- Pivot Sherlock: `output/pivot/` (txt / JSON / CSV)
- SQLite: `output/telegram_osint.db` (profile/members + **user_watchlist**)
- Media in `output/media/` o sotto la cartella caso

I path `output/`, `logs/`, `sessions/`, `*.session`, `.env` sono in `.gitignore`.

---

## Struttura

```
punkgram/
├── punkgram.py              # CLI + menu indagini (entry point)
├── ui.py                    # Branding / menu indagini+advanced / prompt
├── i18n.py                  # EN/IT strings
├── client.py                # Telethon + session isolate + resolve
├── config.py                # .env wizard
├── utils.py                 # JSON / SQLite helpers
├── modules/
│   ├── investigation.py     # wizard casi + manifest output/cases/
│   ├── report_guide.py      # legende confidenza / come leggere
│   ├── graph_export.py      # grafo HTML canale↔utente
│   ├── username_extractor.py
│   ├── sherlock_pivot.py    # pivot Sherlock
│   ├── profile.py
│   ├── members.py
│   ├── messages.py
│   ├── media.py
│   ├── channel_intel.py
│   ├── people_hunt.py
│   ├── cybercrime.py
│   ├── channel_track.py
│   ├── osint_chain.py
│   ├── watchlist.py
│   ├── watch_hunt.py
│   └── search_expand.py
├── docs/
│   ├── USAGE.md
│   ├── VIDEO.md
│   ├── screenshots/
│   └── video/
├── ROADMAP_API.txt
├── BUSINESS_PLAN.md
├── LICENSE
└── requirements.txt
```

---

## Versioni

| Tag | Note |
|-----|------|
| `v0.1.0-test` | Baseline: profile, members, messages, media, channel-intel |
| `v0.2.0-test` | People-hunt + roadmap API |
| `v0.3.0-test` | Cybercrime discovery + channel fingerprints |
| `v0.4.0-test` | CHAIN + watchlist hunt + menu pipeline strutturale |
| `v0.4.1-test` | **Indagini guidate**, case folder, grafo HTML, Sherlock pivot, report UX |
| `v0.4.2-test` | FloodWait abort, linked→people, input gate, session reclaim, **web UI** |
| (repo) | Owner GitHub: **hackerpunk2019/punkgram** — vedi [`CHANGELOG.md`](CHANGELOG.md) |

---

## Disclaimer

Tool pensato per **esercitazioni OSINT autorizzate** e hardening. L’operatore è responsabile del rispetto di leggi, ToS Telegram e scope autorizzato.

---

## Credits

**PunkGram** — HackerPunk Lab  
Author: **@hackerpunk2019 — PhD Curzi Fernando L.**  
Blog: [https://hackerpunk.it](https://hackerpunk.it)  
GitHub: [https://github.com/hackerpunk2019/punkgram](https://github.com/hackerpunk2019/punkgram)

Metodologia di riferimento: toolkit OSINT Telegram (Hackers-Arise).
