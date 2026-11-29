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
python punkgram.py          # menu interattivo
python punkgram.py --help   # elenco comandi
python punkgram.py <cmd> -h # flag di un comando
```

All’avvio senza argomenti compare il logo ASCII **PunkGram** e il menu numerato.

![Menu](screenshots/01-menu.png)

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

Verifica login dal menu **[9] TEST** (primo avvio: codice SMS / 2FA).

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
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target |
| `--join-invite` | off | Join invite (utile per peek pre-join) |
| `-l`, `--limit` | `150` | Post da scansionare per mention |
| `--no-alphabet` | off | Salta alphabet search |
| `--no-enrich` | off | Salta `GetFullUser` |
| `--save` / `--no-save` / `-o` | | Salvataggio |

![People-hunt](screenshots/02-people-hunt.png)

> **Tip:** lo *invite peek* espone uno sample di utenti **solo prima** del join.  
> Usa una seconda sessione Telethon non ancora membro per catturarlo.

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

### 8 — `track` (sottocomandi)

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
python punkgram.py config          # wizard .env
python punkgram.py lang it         # UI italiana
python punkgram.py lang en
python punkgram.py credits
python punkgram.py menu            # forza menu numerato
```

Il **TEST connessione** è disponibile dal menu **[9]** (mostra anche `run_id` della sessione isolata).

---

## Flusso consigliato (canale broadcast tipo NoName)

1. **profile** — metadata, about, iscritti  
2. **messages** — ultimi post, firme, link  
3. **channel-intel** — pivot bot / URL / linked discussion  
4. **people-hunt** — path API alternate per identità  
5. **track add** — firma per ri-resolve dopo rename  

```bash
python punkgram.py profile -t 'NoName057(16)🇮🇹' --save
python punkgram.py messages -t 'NoName057(16)🇮🇹' -l 30 --save
python punkgram.py channel-intel -t 'NoName057(16)🇮🇹' --save
python punkgram.py people-hunt -t 'https://t.me/+HASH' --join-invite --save
python punkgram.py track add -t 'NoName057(16)🇮🇹' -L noname
```

---

## Limitazioni Telegram

| Scenario | Cosa succede |
|----------|----------------|
| Megagroup con members visibili | `members` enumera admin + iscritti |
| Broadcast + `can_view_participants=False` | `GetParticipants` → `ChatAdminRequired` |
| Già membro via invite | `CheckChatInvite` non dà più lo sample |
| Username pubblico rimosso | resolve via titolo dialog / invite / `track resolve` |
| Keyword narcotici “classiche” | search pubblica spesso **0 hit** (soppressione TG) |
| `SearchPosts` senza Premium | saltato; restano contacts + SearchGlobal |
| Titolo ambiguo (`NoName057(16)` IT/RU) | chiede titolo esatto (con flag) o id numerico |

Vedi anche [`../ROADMAP_API.txt`](../ROADMAP_API.txt).
