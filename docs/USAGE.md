# PunkGram — Guida d’uso

**Versione:** `v0.4.0-test` — chain · watchlist hunt · menu pipeline strutturale.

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
python punkgram.py          # menu interattivo (default → 8 CHAIN)
python punkgram.py --help   # elenco comandi
python punkgram.py <cmd> -h # flag di un comando
```

All’avvio senza argomenti compare il logo ASCII **PunkGram** e il menu numerato organizzato per **workflow**.

![Menu](screenshots/01-menu.png)

### Menu — mappa rapida

| # | Modulo | Quando usarlo |
|---|--------|---------------|
| 1–4 | PROFILE / MEMBERS / MESSAGES / MEDIA | Target già noto |
| 5–6 | CHANNEL-INTEL / PEOPLE-HUNT | Membri nascosti / broadcast |
| **7** | CYBERCRIME | Discovery per pack (fraud, ransomware, …) |
| **8** | CHAIN | Pipeline automatica end-to-end + dossier |
| **9** | WATCHLIST | Salva operatori e cerca ricomparse su canali soft |
| **10** | TRACK | Fingerprint canale + ri-resolve dopo rename |
| 11–14 | TEST / CONFIG / LANGUAGE / CREDITS | Sistema |

**Workflow consigliati (pannello verde nel menu):**

1. Target noto → `1 → 3 → 4`
2. Membri nascosti → `5 → 6 → 10`
3. Hunt strutturale → `7 → 8 → 9 hunt`
4. Rintraccio operatori → `9 add` → `9 hunt`

---

## Configurazione `.env`

```bash
python punkgram.py config
python punkgram.py lang it          # oppure: en
```

| Chiave | Esempio | Note |
|--------|---------|------|
| `API_ID` | `12345678` | Numerico, da my.telegram.org |
| `API_HASH` | `abc...` | Stringa 32 hex |
| `PHONE` | `+39333...` | Formato internazionale |
| `SESSION_NAME` | `punkgram-session` | File `.session` canonico |
| `LANGUAGE` | `it` \| `en` | UI |

**Sessioni isolate:** ogni processo clona `SESSION_NAME.session` in `sessions/<name>/run_<pid>_*.session`, lavora sul clone e synca l’auth alla canonica in uscita. Run precedenti/crash non bloccano più il SQLite Telethon.

Verifica login dal menu **[11] TEST** (primo avvio: codice SMS / 2FA). Config wizard: **[12]**.

![Setup](screenshots/03-setup.png)

---

## Target ammessi (`-t` / `--target`)

```
@username
https://t.me/username
https://t.me/+INVITEHASH
'Titolo canale già nei dialog'
-100xxxxxxxxxx
```

Per invite privati non ancora accettati aggiungi `--join-invite`.

---

## Flag comuni (salvataggio)

Quasi tutti i moduli accettano:

| Flag | Effetto |
|------|---------|
| `--save` | Salva JSON senza chiedere |
| `--no-save` | Non salvare mai |
| `-o`, `--output PATH` | Path JSON esplicito (implica salvataggio) |
| `--db` | Anche SQLite (dove supportato: profile, members, messages) |
| `--join-invite` | Auto-join su `t.me/+HASH` |

Default senza flag: a fine run il tool chiede se salvare in `output/`.

---

## Comandi CLI e flag

### 1 — `profile`

Scheda user / bot / canale / gruppo.

```bash
python punkgram.py profile -t @username
python punkgram.py profile -t 'https://t.me/+HASH' --join-invite --save
python punkgram.py profile -t @canale -o output/profile.json --db
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite privato |
| `--save` / `--no-save` / `-o` | ask | Salvataggio JSON |
| `--db` | off | Persistenza SQLite |

---

### 2 — `members`

Enum iscritti/admin (megagroup). Su broadcast chiusi propone channel-intel.

```bash
python punkgram.py members -t @gruppo --max-members 50 --preview 20 --save
python punkgram.py members -t @canale --no-intel --no-save
python punkgram.py members -t @canale --intel --intel-limit 100
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite |
| `--max-members` | `5000` | Limite iscritti |
| `--preview` | `50` | Righe a video |
| `--no-intel` | off | Non offrire channel-intel |
| `--intel` | off | Offri channel-intel (default Sì) |
| `--intel-limit` | `200` | Post analizzati in intel |
| `--save` / `--no-save` / `-o` / `--db` | | Salvataggio |

---

### 3 — `messages`

Harvest messaggi con filtri.

```bash
python punkgram.py messages -t @canale -l 50
python punkgram.py messages -t @canale -k ransomware --since 2024-01-01 --until 2025-12-31 --save
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite |
| `-l`, `--limit` | `100` | Max messaggi |
| `-k`, `--keyword` | — | Filtro testo |
| `--since` / `--until` | — | `YYYY-MM-DD` |
| `--preview` | `30` | Righe a video |
| `--save` / `--no-save` / `-o` / `--db` | | Salvataggio |

---

### 4 — `media`

Download media + EXIF/GPS.

```bash
python punkgram.py media -t @canale -l 5 --output-dir output/media --save
python punkgram.py media -t @canale -l 10 --max-mb 20 --timeout 180 --no-exif
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite |
| `-l`, `--limit` | `5` | Max **file** media (non n. messaggi) |
| `--output-dir` | `output/media` | Cartella download |
| `--no-exif` | off | Salta EXIF/GPS |
| `--max-mb` | `15.0` | Skip file più grandi (MiB); `0` = illimitato |
| `--timeout` | `120` | Timeout secondi per file |
| `--preview` | `30` | Righe a video |
| `--save` / `--no-save` / `-o` | | Report JSON |

---

### 5 — `channel-intel`

Pivot broadcast: linked chat, bot, firme, URL, dialog correlati.

```bash
python punkgram.py channel-intel -t 'https://t.me/+INVITE' --join-invite -l 200 --save
python punkgram.py channel-intel -t @canale --linked-members 100 -o output/intel.json
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite |
| `-l`, `--limit` | `200` | Post recenti da analizzare |
| `--linked-members` | `200` | Max members dal gruppo discussion |
| `--save` / `--no-save` / `-o` | | Salvataggio |

---

### 6 — `people-hunt`

Path API alternate su canali broadcast / NoName-style.

```bash
python punkgram.py people-hunt -t 'https://t.me/+HASH' --join-invite --save
python punkgram.py people-hunt -t @canale -l 150 --no-alphabet --no-enrich -o output/people.json

# Advanced: reactions + forwards + homonym/replies + invite peek 2ª sessione
python punkgram.py people-hunt -t 'NoName057(16)🇷🇺' \
  --invite-link 'https://t.me/+HASH' \
  --peek-session seconda-sessione-osint \
  --save
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite |
| `-l`, `--limit` | `150` | Post da scansionare |
| `--no-alphabet` | off | Salta alphabet search |
| `--no-enrich` | off | Salta `GetFullUser` |
| `--no-advanced` | off | Salta reactions/forwards/homonym/peek 2ª sessione |
| `--peek-session` | — | Seconda sessione Telethon **non joinata** |
| `--invite-link` | — | `t.me/+HASH` per peek se `-t` è titolo/id |
| `--save` / `--no-save` / `-o` | | Salvataggio |

![People-hunt](screenshots/02-people-hunt.png)

> **Invite peek:** lo sample members appare **solo** se l’account **non** è ancora nel canale.  
> Opzioni: (1) `--peek-session` con un **nuovo account** non joinato, oppure (2) **esci dal canale** su questo account e rilancia con `t.me/+HASH` prima di rientrare.

---

### 7 — `cybercrime`

Discovery canali threat-intel via keyword packs + fingerprint opzionale.

**API gratis (sempre):** `contacts.Search` + `messages.SearchGlobal` (+ hashtag + web `site:t.me`).  
**Premium opzionale:** `channels.SearchPosts` — se l’account non è Premium viene disabilitato **una sola volta** per run (le API gratis restano attive).

```bash
# Pack tipici
python punkgram.py cybercrime --pack hacktivism --max-queries 10 --save
python punkgram.py cybercrime --pack drugs --max-queries 8 --save
python punkgram.py cybercrime --pack terrorism --max-queries 8 --save
python punkgram.py cybercrime --pack ransomware -q lockbit -q cl0p --save

# Ricerca approfondita (varianti query + username probe + dialog scan + pivot)
python punkgram.py cybercrime --pack hacktivism --deep --max-queries 6 --save

# Solo search gratis (niente SearchPosts Premium)
python punkgram.py cybercrime --pack ddos --no-posts --max-queries 6

# Solo contacts.Search (no SearchGlobal)
python punkgram.py cybercrime --pack carding --no-global --max-queries 5

# Senza web / hashtag / about / fingerprint
python punkgram.py cybercrime --pack crypto --no-web --no-hashtag --no-about --no-fingerprint --save

# Query custom
python punkgram.py cybercrime --pack custom -q 'NoName057' -q killnet --max-queries 5 -o output/custom.json
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-p`, `--pack` | `hacktivism` | Pack: `ransomware` `stealers` `access` `carding` `ddos` `leaks` `malware` `hacktivism` `crypto` `drugs` `weapons` `documents` `terrorism` `fraud` `counterfeit` `all` `custom` |
| `-q`, `--query` | — | Query extra (ripetibile) |
| `--max-queries` | `10` | Limite query eseguite |
| `--no-global` | off | Solo `contacts.Search` |
| `--no-posts` | off | Disabilita `SearchPosts` (Premium) |
| `--no-hashtag` | off | Disabilita SearchGlobal `#hashtag` |
| `--no-web` | off | Disabilita DuckDuckGo `site:t.me` |
| `--no-about` | off | Disabilita enrich `GetFullChannel` about |
| `--no-fingerprint` | off | Non salvare firme in TRACK DB |
| `--deep` | off | Varianti query su miss, `@username` probe, scan dialog, pivot dai hit |
| `--save` / `--no-save` / `-o` | | Report JSON |

**Nota narcotici / terrorismo:** Telegram sopprime molte keyword classiche (`cocaine shop`, `terrorist propaganda` → 0 hit). I pack usano termini che ancora surfaceano (`psychedelic`/`thc`/`narco`, `terror news`/`isis`). Hit cybersec-news vengono filtrati dal relevance filter.

---

### 8 — `chain`

Catena OSINT **non interattiva**: discovery (o target fisso) → members / people-hunt / channel-intel → profile operatori → media (images-only) → dossier Markdown + seed watchlist.

```bash
# Discovery pack → top megagroup → dossier completo
python punkgram.py chain -p fraud --pick 2

# Un solo target (salta discovery)
python punkgram.py chain -t '@phishing_kit' --images-only

# Pack + più target soft
python punkgram.py chain -p hacktivism --pick 3 --out-dir output/osint_chain/run1
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-p`, `--pack` | `fraud` | Pack cybercrime di partenza |
| `--max-queries` | `6` | Query discovery |
| `--deep` / `--no-deep` | deep on | Deep discovery |
| `--pick` | `2` | Quanti target top (megagroup-first) |
| `-t`, `--target` | — | Salta discovery: usa questo target |
| `--message-limit` | `80` | Post per intel/people |
| `--max-members` | `200` | Cap members |
| `--media-files` | `8` | File media da scaricare |
| `--images-only` / `--all-media` | images-only | Preferisci foto per EXIF/GPS |
| `--out-dir` | `output/osint_chain` | Cartella dossier |

Output tipico: `output/osint_chain/<slug>/dossier_*.md` + JSON intermedi. Gli operatori high-confidence finiscono in **watchlist**.

---

### 9 — `watchlist` (sottocomandi)

Persistenza **user id** (anche senza @) + hunt cross-canale su superfici soft.

```bash
python punkgram.py watchlist                 # = list
python punkgram.py watchlist list --min-confidence medium
python punkgram.py watchlist add -t @BlgFat -L operator --confidence high
python punkgram.py watchlist add -t 6880735297 --note 'creator OTP no @'
python punkgram.py watchlist hunt --pack fraud --save
python punkgram.py watchlist hunt -t @publicmegagroup -t @altrogruppo --max-soft 20 --save
python punkgram.py watchlist hunt --no-common --no-fingerprints -t @gruppo
```

#### `watchlist list`

| Flag | Default | Descrizione |
|------|---------|-------------|
| `--min-confidence` | `low` | `low` \| `medium` \| `high` |

#### `watchlist add`

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | `@user` o user id numerico |
| `-L`, `--label` | `operator` | Label (ripetibile) |
| `--note` | — | Nota operativa |
| `--confidence` | `high` | Confidence iniziale |

#### `watchlist hunt`

Cerca i watched users in:

1. **GetCommonChats** (co-presenza con la sessione)
2. Soft dialogs (megagroup / public)
3. Fingerprint DB soft
4. Pack discovery opzionale (`--pack`)
5. Target CLI extra (`-t` ripetibile)
6. Probe: **GetParticipant** · **ParticipantsSearch** · messaggi (sender / @mention / forward)

Ogni hit aggiorna `user_watchlist` + riga in `user_watchlist_sightings`.

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | — | Soft group extra (ripetibile) |
| `-p`, `--pack` | — | Pack cybercrime soft discovery |
| `--max-soft` | `25` | Max soft target da probe |
| `--message-limit` | `80` | Messaggi per canale |
| `--min-confidence` | `low` | Filtra watched da cacciare |
| `--no-common` | off | Salta GetCommonChats |
| `--no-dialogs` | off | Salta soft dialogs |
| `--no-fingerprints` | off | Salta fingerprint DB |
| `--save` / `--no-save` / `-o` | | Report JSON |

---

### 10 — `track` (sottocomandi)

Fingerprint multi-segnale (ID stabile, username history, title/about, content hashes) + ri-resolve.

```bash
python punkgram.py track add -t @canale -L watched --save
python punkgram.py track add -t 'https://t.me/+HASH' --join-invite -L noname -L watched
python punkgram.py track list
python punkgram.py track list -L cybercrime
python punkgram.py track show -i 3857300424
python punkgram.py track resolve -i 3857300424
python punkgram.py track purge
```

#### `track add`

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Canale da firmare |
| `--join-invite` | off | Join invite |
| `-L`, `--label` | `watched` | Label (ripetibile) |
| `--save` / `--no-save` / `-o` | | JSON fingerprint |

#### `track list`

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-L`, `--label` | — | Filtra per label |

All’elenco viene eseguito un **auto-purge** dei fingerprint spurii (cybersec news etichettati `drugs`/`weapons` da vecchie run).

#### `track show` / `track resolve`

| Flag | Descrizione |
|------|-------------|
| `-i`, `--id` | `channel_id` numerico (**obbligatorio**) |

`resolve` prova: entity id → username history → `contacts.Search` (match stretto) → `SearchGlobal` su snippet. Candidati senza overlap sul titolo vengono scartati.

#### `track purge`

Rimuove solo i fingerprint spurii cybercrime→noise (stesso criterio dell’auto-purge in `list`).

---

### Sistema

```bash
python punkgram.py config          # wizard .env  (menu [12])
python punkgram.py lang it         # UI italiana  (menu [13])
python punkgram.py lang en
python punkgram.py credits         # menu [14]
python punkgram.py menu            # forza menu numerato
```

Il **TEST connessione** è disponibile dal menu **[11]** (mostra anche `run_id` della sessione isolata).

---

## Flussi consigliati

### A — Hunt strutturale (fraud / OTP / phishing)

```bash
python punkgram.py cybercrime --pack fraud --deep --max-queries 8 --save
python punkgram.py chain -p fraud --pick 2
python punkgram.py watchlist hunt --pack fraud --save
python punkgram.py watchlist list
```

### B — Canale broadcast tipo NoName

1. **profile** — metadata, about, iscritti  
2. **messages** — ultimi post, firme, link  
3. **channel-intel** — pivot bot / URL / linked discussion  
4. **people-hunt** — path API alternate per identità  
5. **watchlist add** — salva creator/admin id  
6. **track add** — firma per ri-resolve dopo rename  

```bash
python punkgram.py profile -t 'NoName057(16)🇮🇹' --save
python punkgram.py messages -t 'NoName057(16)🇮🇹' -l 30 --save
python punkgram.py channel-intel -t 'NoName057(16)🇮🇹' --save
python punkgram.py people-hunt -t 'https://t.me/+HASH' --join-invite --save
python punkgram.py watchlist add -t 6880735297 --note 'creator'
python punkgram.py track add -t 'NoName057(16)🇮🇹' -L noname
```

### C — Operatore già noto

```bash
python punkgram.py profile -t @BlgFat --save
python punkgram.py watchlist add -t @BlgFat -L vendor
python punkgram.py watchlist hunt -t @MarquisChannel --pack fraud --save
```

---

## Limitazioni Telegram

| Scenario | Cosa succede |
|----------|----------------|
| Megagroup con members visibili | `members` enumera admin + iscritti |
| Broadcast + `can_view_participants=False` | `GetParticipants` → `ChatAdminRequired` → usa people-hunt |
| Già membro via invite | `CheckChatInvite` non dà più lo sample |
| Username pubblico rimosso | resolve via titolo dialog / invite / `track resolve` |
| Telefono / GPS | quasi sempre privacy-hidden / EXIF strip — non aspettarti anagrafica |
| Keyword narcotici “classiche” | search pubblica spesso **0 hit** (soppressione TG) |
| `SearchPosts` senza Premium | saltato; restano contacts + SearchGlobal |
| Titolo ambiguo (`NoName057(16)` IT/RU) | chiede titolo esatto (con flag) o id numerico |

Vedi anche [`../ROADMAP_API.txt`](../ROADMAP_API.txt).
