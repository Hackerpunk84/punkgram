# PunkGram — Guida d’uso

**Versione:** `v0.4.2-test` — flood-safe · linked merge · unicode resolve.  
**Repo:** [github.com/hackerpunk2019/punkgram](https://github.com/hackerpunk2019/punkgram) · **Author:** [@hackerpunk2019](https://github.com/hackerpunk2019)  
**Changelog:** [`../CHANGELOG.md`](../CHANGELOG.md)

## Video demo

Demo in **due parti**:

### Parte 1
[![PunkGram demo — Parte 1](video/punkgram-demo-parte1.gif)](video/punkgram-demo-parte1.mp4)

- **MP4:** [punkgram-demo-parte1.mp4](video/punkgram-demo-parte1.mp4)

### Parte 2
[![PunkGram demo — Parte 2](video/punkgram-demo-parte2.gif)](video/punkgram-demo-parte2.mp4)

- **MP4:** [punkgram-demo-parte2.mp4](video/punkgram-demo-parte2.mp4)

📖 [Scheda video](VIDEO.md)

---

## Avvio

```bash
cd punkgram
source venv/bin/activate
python punkgram.py          # menu indagini (default → 1 Known target)
python punkgram.py --help   # elenco comandi
python punkgram.py <cmd> -h # flag di un comando
python punkgram.py session-reclaim   # libera clone in sessions/ + VACUUM
python punkgram.py web               # UI locale http://127.0.0.1:8787/
```

### Web UI locale

```bash
python punkgram.py web                 # 127.0.0.1:8787
python punkgram.py web --port 8787
```

Dashboard: avvia profile / members / channel-intel / people-hunt / cybercrime; lista jobs e cases; reclaim sessioni.  
API: `GET /api/health`, `POST /api/run/<kind>`, `POST /api/session/reclaim`. Input gate attivo (target/pack invalidi → 400, nessuna ricerca).

Dopo ogni indagine CLI/menu, PunkGram **elimina automaticamente** il clone `sessions/<name>/run_*` (sync auth → `.session` canonical, scrub journal, `gc`).  
Pulizia manuale: menu **9 System → 16**, oppure `session-reclaim`. Il file canonical `SESSION_NAME.session` resta (login); i clone run non devono accumularsi.

### Gate input (prima della ricerca)

Target / pack / numeri fuori range **non avviano** Telethon: messaggio di errore + ritento (menu) o exit CLI.  
Accettati: `@user`, `t.me/…`, `t.me/+INVITE`, id numerico, titolo dialog. Rifiutati: vuoto, URL non-Telegram, spazzatura.

All’avvio senza argomenti compare il logo ASCII **PunkGram** e il menu **Indagini guidate**.

![Menu](screenshots/01-menu.png)

### Menu principale — indagini

| # | Voce | Quando usarlo |
|---|------|---------------|
| **1** | Known target | Hai già `@` / invite / titolo / id |
| **2** | Discover | Non sai il canale: pack keyword → chain |
| **3** | Monitor | Operatori in watchlist / ricomparse |
| **4** | My cases | Riapri dossier e grafi HTML |
| **5** | Advanced | Moduli singoli (power user) |
| **6** | Guides | Playbook: come procedere nelle ricerche |
| **9** | System | test / config / lingua / crediti |

Output tipico di 1/2: `output/cases/<slug>_<timestamp>/` con `manifest.json`, report JSON, `dossier.md`, grafo HTML.

All’avvio di **1 / 2 / 3** compare il playbook della situazione. Catalogo completo: menu **6** o `python punkgram.py guides`.

**Percorsi tipici:**

1. Target noto → **1** (caso guidato end-to-end)
2. Membri nascosti → **1** (auto intel + people-hunt)
3. Superficie sconosciuta → **2 Discover**
4. Rintraccio → **3 Monitor** → pivot opzionale
5. Non sai da dove partire → **6 Guides**

### Cartella caso (`output/cases/`)

Ogni indagine **1** / **2** (e `chain` senza `--out-dir`) crea:

```
output/cases/<kind>_<slug>_<timestamp>/
├── manifest.json      # target, passi, conteggi, path artefatti
├── dossier.md         # riepilogo leggibile
├── 01_profile.json …
├── *_graph.html       # grafo interattivo (browser)
└── media/             # eventuali foto EXIF
```

Menu **4 My cases** elenca i manifest e mostra i path grafo/dossier.

---

## Come usare PunkGram (guida rapida)

PunkGram non è un “elenco membri Telegram”: su molti canali criminali la lista iscritti è **nascosta**. Il tool ricostruisce **piste** (persone, bot, link, ricomparse) e le salva in una cartella caso leggibile.

### In 4 passi

| Passo | Cosa fai | Cosa ottieni |
|------:|----------|--------------|
| **0** | (opzionale) menu **6 Guides** o `punkgram.py guides` | Playbook consigliati (overview, known, discover, hidden, monitor, report, pivot) |
| **1** | `python punkgram.py` → scegli **1 Known target** (o INVIO) | Wizard + playbook a schermo → profilo → people → grafo |
| **2** | Inserisci `@canale`, link `t.me/+…`, **titolo** dialog o **id** | Resolve anche se `@` pubblico è morto / FloodWait |
| **3** | Segui i prompt (salva JSON = sì se serve archivio) | Cartella `output/cases/…` |
| **4** | Apri `dossier.md` e `*_graph.html` nel browser | Sintesi + grafo canale↔persone |

Se **non** hai un target: menu **2 Discover** (pack keyword → chain automatica).  
Se hai già degli operatori: menu **3 Monitor** (watchlist + hunt + Sherlock opzionale).

```bash
python punkgram.py guides                 # menu interattivo
python punkgram.py guides -t overview     # una guida sola
python punkgram.py guides -t hidden
```

### Quando usare cosa

| Situazione | Usa |
|------------|-----|
| Hai un canale / gruppo sospetto | **1 Known target** |
| Cerchi superficie fraud / ransomware / … | **2 Discover** o `cybercrime` + `chain` |
| Membri nascosti (broadcast tipo NoName) | People-hunt (dentro 1, o Advanced → people-hunt) |
| Vuoi seguire un operatore nel tempo | Watchlist add → Monitor / `watchlist hunt` |
| Username Telegram → altri siti | `pivot` (Sherlock) o offerta a fine indagine |
| Riaprire un lavoro già fatto | **4 My cases** |

### CLI vs menu

- **Menu** = flusso guidato (consigliato per LE / primo uso).
- **CLI** = stesso motore, senza wizard (`python punkgram.py people-hunt -t '…' --save`).

Dettaglio flag: sezioni comandi più sotto.

---

## Identità aggregate e come leggere i report

### Cosa significa «Identità aggregate»

Nella tabella **Identità aggregate (N)** non stai guardando «tutti gli iscritti ufficiali» del canale.

Su broadcast / canali chiusi Telegram spesso **non espone** la member list. PunkGram allora:

1. raccoglie indizi da **più fonti API** (admin, anteprima invite, mention nei post, forward, reaction, ricerca partecipanti, discussion collegata, …);
2. **unisce** le occorrenze dello stesso utente (`user_id` unico);
3. mostra l’elenco risultante come **identità aggregate**.

Quindi: **piste collegate al canale**, non un roster completo. Non tutti sono staff; non tutti sono necessariamente membri.

### Confidenza (ALTA / MEDIA / BASSA)

| Livello | Significato | Cosa fare |
|---------|-------------|-----------|
| **ALTA** | Admin/creator **oppure** membership **confermata** nel canale | Priorità: watchlist, profile, track |
| **MEDIA** | Pista utile: mention, peek invite, forward, reaction, GetParticipant, linked discussion (senza ruolo staff) | Lead da sviluppare (non prova piena da sola) |
| **BASSA** | Legame debole (search per brand / omonimi) | Verificare prima di agire — spesso rumore |

Su broadcast con **gruppo discussion collegato**, i membri scrapeati da lì entrano come fonte `linked_discussion` e, se membership confermata, salgono a **ALTA**.

Regola pratica: **parti dalle ALTE / confermati**. Le BASSE restano in fondo finché non le confermi.

### Colonna «In canale» (membership)

| Segno | Significato |
|-------|-------------|
| **✔ confermato** | Verificato come presente in *questo* target |
| **? non verificato** | Trovato via altre path; non abbiamo prova di membership |
| **✖ NON è in questo canale** | Controllato e escluso |
| **sconosciuta** | Non abbiamo potuto verificare |

### Fonti (sources)

Le **fonti** dicono *come* abbiamo trovato la persona — **non** equivalgono a «è admin» o «è iscritto».

| Fonte (tipica) | In parole semplici |
|----------------|--------------------|
| listed as admin/owner | Staff esposto dall’API |
| linked discussion / dal gruppo discussion | Roster (o staff) del megagroup collegato al broadcast |
| invite preview | Visto nello sample anteprima *prima* di entrare |
| mentioned in posts/about | Citato nei contenuti del canale |
| forward / reaction | Origine di un inoltro o ha reagito a un post |
| participant search | Trovato cercando nella lista partecipanti (se API lo permette) |
| similar name in Telegram search | Match debole per nome/brand |

### Tipi di file report

| File | A cosa serve |
|------|----------------|
| Tabella terminale | Blocchi **REPORT #n** nello stesso caso, con pannello «Cosa stai leggendo» + collegamento al report successivo |
| `dossier.md` | Riepilogo caso in Markdown (staff, umani per confidenza, telefoni, GPS, pivot) |
| `*.json` | Stessi dati macchina-leggibili / archivio |
| `*_graph.html` | Grafo interattivo canale↔persone (apri nel browser) |
| `manifest.json` | Indice della cartella caso (passi, conteggi, path) |

In indagine guidata compare prima il pannello **CASO DI INDAGINE** (stesso target): ogni report ha un numero e spiega se segue PROFILE / INTEL / PEOPLE… I **caricamenti** (`···`) restano in grigio tenue rispetto ai blocchi REPORT.

Nel `dossier.md` trovi anche: **staff** (owner/admin se esposti), **umani aggregati**, conteggio **alta confidenza**, telefoni/GPS se emersi.

### Ordine di lavoro consigliato sul report

1. Leggi il pannello **Come leggere** e la **legenda**.
2. Filtra mentalmente: **ALTA + ✔** prima di tutto.
3. Salva quegli id in **watchlist** (menu 3 o `watchlist add`).
4. Apri il **grafo HTML** per vedere chi è legato a cosa.
5. Opzionale: **pivot** Sherlock sugli `@` utili.
6. **Monitor / hunt** per vedere se ricompaiono su altri gruppi soft.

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

Verifica login: menu **9 System → 11 TEST** (primo avvio: codice SMS / 2FA). Config: **9 → 12**.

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

Path API alternate su canali broadcast / NoName-style. Su broadcast con discussion collegata, lo step **2b** merge i membri del linked group nelle identità aggregate (spesso la fonte più ricca).

```bash
python punkgram.py people-hunt -t 'https://t.me/+HASH' --join-invite --save
python punkgram.py people-hunt -t @canale -l 150 --no-alphabet --no-enrich -o output/people.json

# Titolo unicode / dialog (fold ASCII + match dialog)
python punkgram.py people-hunt -t 'SILENT TRACE' --no-advanced --save

# Advanced: reactions + forwards + homonym/replies + invite peek 2ª sessione
python punkgram.py people-hunt -t 'NoName057(16)🇷🇺' \
  --invite-link 'https://t.me/+HASH' \
  --peek-session seconda-sessione-osint \
  --save
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-t`, `--target` | (prompt) | Target (`@`, invite, titolo — anche unicode — o id) |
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
>
> **FloodWait:** Telethon non dorme in loop (`flood_sleep_threshold=0`). Su rate-limit people-hunt/members **skip** lo step e proseguono con i dati già raccolti.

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
| `--out-dir` | `output/cases/chain_<stamp>/` | Cartella dossier (case folder) |

Output tipico: `output/cases/…/` con `manifest.json`, `dossier_*.md`, JSON intermedi + **grafo HTML** apribile nel browser. Gli operatori high-confidence finiscono in **watchlist**.

Nei report terminal (people-hunt / channel-intel / watch-hunt / chain / indagine 1) trovi guida «Come leggere», legenda confidenza e path del grafo canale↔utente.  
Significato di **identità aggregate** / confidenza / fonti: sezione [Identità aggregate e come leggere i report](#identità-aggregate-e-come-leggere-i-report).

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

### 15 — `pivot` (Sherlock)

Pivot cross-platform degli `@` Telegram con **Sherlock** (metodologia [Hackers-Arise](https://hackers-arise.com/python-for-hackers-integrate-sherlock-into-your-telegram-osint-toolkit-for-automated-username-pivoting/)).

```bash
# Username noti
python punkgram.py pivot -u marik_crow -u DubaiMarquis --save

# Estrae da DB (members / profiles / messages / watchlist), filtra per gruppo
python punkgram.py pivot -s @publicgroup --limit 5 --save

# Da report people-hunt / dossier
python punkgram.py pivot --from-json output/people_hunt_NoName.json --limit 3 --save

# Solo lista username (no Sherlock)
python punkgram.py pivot --extract-only -s @gruppo --limit 50
```

| Flag | Default | Descrizione |
|------|---------|-------------|
| `-u`, `--username` | — | Username espliciti (ripetibile) |
| `-s`, `--source` | — | Filtro substring su `group_target` / messaggi |
| `--from-json` | — | JSON PunkGram (people / chain / dossier) |
| `-l`, `--limit` | `10` | Max username |
| `--min-confidence` | `low` | `low` / `medium` / `high` |
| `--tool` | `sherlock` | Tool pivot (estensibile) |
| `--concurrency` | `1` | Run paralleli |
| `--delay` | `1.0` | Pausa tra username |
| `--timeout` | `60` | Timeout HTTP Sherlock |
| `--nsfw` | off | Includi siti NSFW |
| `--extract-only` | off | Solo `usernames_*.txt` |

Output: `output/pivot/usernames_*.txt` · `pivot_results_*.json` · `pivot_results_*.csv`.

Richiede `sherlock` nel PATH (`pipx install sherlock-project`).

---

### Sistema

Dal menu principale → **9 System**, oppure CLI:

```bash
python punkgram.py config          # wizard .env
python punkgram.py lang it         # UI italiana
python punkgram.py lang en
python punkgram.py credits
python punkgram.py menu            # menu indagini guidate
```

**TEST connessione** = System → 11 (mostra anche `run_id` della sessione isolata).

---

## Flussi consigliati

Prima di interpretare le tabelle: [Come usare PunkGram](#come-usare-punkgram-guida-rapida) e [Identità aggregate](#identità-aggregate-e-come-leggere-i-report).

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
7. **pivot** — Sherlock sugli `@` trovati (`pivot --from-json …` o `-u`)  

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
| Broadcast + `can_view_participants=False` | `GetParticipants` → `ChatAdminRequired` → usa people-hunt (+ linked discussion se presente) |
| Broadcast con linked megagroup | people-hunt merge roster discussion → fonte `linked_discussion` |
| FloodWait su GetParticipants / search | abort/skip dello step (niente hang 14–30s in loop) |
| Già membro via invite | `CheckChatInvite` non dà più lo sample |
| Username pubblico rimosso | resolve via titolo dialog (anche unicode-fold) / invite / `track resolve` |
| Titolo stilizzato (SILENT TRACE, lookalike) | `ascii_fold_title` + match dialog title |
| Telefono / GPS | quasi sempre privacy-hidden / EXIF strip — non aspettarti anagrafica |
| Keyword narcotici “classiche” | search pubblica spesso **0 hit** (soppressione TG) |
| `SearchPosts` senza Premium | saltato; restano contacts + SearchGlobal |
| Titolo ambiguo (`NoName057(16)` IT/RU) | chiede titolo esatto (con flag) o id numerico |

Vedi anche [`../ROADMAP_API.txt`](../ROADMAP_API.txt).
