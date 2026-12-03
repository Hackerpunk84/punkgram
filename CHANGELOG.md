# Changelog

Repo: [hackerpunk2019/punkgram](https://github.com/hackerpunk2019/punkgram)  
Author: [@hackerpunk2019](https://github.com/hackerpunk2019) — PhD Curzi Fernando L.

Formato: più recente in alto.

## v0.4.2-test — 2026-12-04

- **FloodWait abort**: `flood_sleep_threshold=0` — niente sleep-loop silenziosi su GetParticipants / hunt; skip e continua
- **Linked discussion → people-hunt**: merge membri/staff del gruppo discussion in identità aggregate (fonte `linked_discussion`, confidenza ALTA se membership confermata)
- **Unicode title fold**: `ascii_fold_title` + resolve dialog (titoli stilizzati tipo SILENT TRACE / lookalike)
- Alphabet search ridotta (meno storm GetParticipants)
- **Session reclaim**: dopo ogni indagine elimina clone `sessions/.../run_*`, scrub journal, VACUUM canonical + `gc`; CLI `session-reclaim` / menu System **16**
- **Input gate**: validazione target/pack/numeri prima di Telethon — input errato non avvia la ricerca; recovery eccezioni menu/CLI
- **Web UI locale**: `punkgram.py web` (Flask + Waitress) — dashboard jobs, cases, session reclaim, API `/api/run/*`
- Resolve: fallback dialog `@username` su FloodWait (no hang)
- Anti-FP cybercrime: drop canali “Cybersecurity News” su pack stealers/ransomware/…
- Docs + `requirements.txt` allineati al venv (Flask/Waitress)
- Pick chain: demote Telegram **monoforum** (`CHANNEL_MONOFORUM_UNSUPPORTED`)

## v0.4.1-test — 2026-12-03

- Menu **6 Guides** + `punkgram.py guides` — playbook in-tool su come procedere
- Playbook automatico all’avvio di indagini 1 / 2 / 3 (known, discover, monitor)
- Menu **indagini guidate** (Known target / Discover / Monitor / My cases / Advanced / System)
- Cartelle caso in `output/cases/` con `manifest.json`, `dossier.md`, grafo HTML
- Report in linguaggio chiaro (confidenza ALTA/MEDIA/BASSA, membership, fonti)
- Modulo **identità aggregate** documentato (people-hunt su liste nascoste)
- Export grafo interattivo canale↔persone (`*_graph.html`)
- Pivot **Sherlock** (`pivot`) + `sherlock-project` in requirements
- Guida uso: `docs/USAGE.md` (come usare il tool + come leggere i report)
- GitHub nick / link aggiornati a **hackerpunk2019**

## v0.4.0-test

- Catena OSINT `chain` + dossier Markdown
- Watchlist operatori + `watchlist hunt` cross-canale
- Menu pipeline strutturale

## v0.3.x

- People-hunt (path API alternate su broadcast)
- Channel-intel, cybercrime packs, channel track / fingerprint
- Profile / members / messages / media EXIF-GPS
