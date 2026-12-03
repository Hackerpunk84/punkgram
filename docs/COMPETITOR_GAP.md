# PunkGram vs competitor OSINT toolkits — gap & backlog

Audit date: 2026-11-30. Repos reviewed:

- [AnuragRoy485/Telegram-OSINT-Toolkit](https://github.com/AnuragRoy485/Telegram-OSINT-Toolkit)
- [frasercrichton/Telepathy](https://github.com/frasercrichton/Telepathy) (Telepathy / jordanwildon lineage)

## Feature matrix

| Capability | PunkGram | TOT | Telepathy | Priority for PunkGram |
|---|---|---|---|---|
| Profile user/channel | ✅ | ✅ | ✅ (`-u`) | — |
| Members enum | ✅ | ✅ | ✅ (≤5k) | — |
| Messages scrape + keyword/date | ✅ | ✅ search / export | ✅ comprehensive | — |
| Media + EXIF | ✅ | ✅ media | ✅ `-m` | — |
| Channel intel / people-hunt (broadcast) | ✅ **stronger** | ❌ | ❌ | keep advancing |
| Cybercrime discovery packs | ✅ **unique** | ❌ | ❌ | — |
| Fingerprint / re-resolve (TGStat-style) | ✅ **unique** | ❌ | ❌ | — |
| OSINT chain + dossier | ✅ **unique** | ❌ | ❌ | — |
| Operator watchlist + cross-channel hunt | ✅ **unique** | ❌ | ❌ | harden anti-FP |
| Bulk search across channel list file | ❌ | ✅ `bulk-search` | ❌ (multi `-t`) | **P1** |
| Live keyword monitor | ❌ | ✅ `monitor` | ❌ | **P1** |
| Forwards edgelist (Gephi) | partial (people-hunt forwards) | ❌ | ✅ `-f` | **P1** |
| Export HTML / CSV report | JSON/MD only | ✅ HTML/CSV | CSV | **P2** |
| Link extraction harvest | partial (intel) | ✅ `--links` | ❌ | **P2** |
| Proxy / Tor SOCKS | ❌ | ✅ `--proxy` | ❌ | **P2** (lab egress via pfSense) |
| Nearby users by geo | ❌ | ❌ | ✅ `-l` | **P3** (privacy-sensitive) |
| Export all dialogs CSV | ❌ | ❌ | ✅ `-e` | **P2** |
| Alt session / multi-account | peek-session only | ❌ | ✅ `-a` | **P1** (extend) |
| DB stats dashboard | ❌ | ✅ `stats` | ❌ | **P2** |
| Join helper CLI | via `--join-invite` | ✅ `join` | ❌ | — |

## Where PunkGram already wins

- Broadcast-closed surfaces (people-hunt advanced paths, invite peek, GetParticipant anti-noise)
- Threat discovery packs + megagroup-first ranking
- Long-term channel identity (fingerprint / resolve)
- Structural pipeline: cybercrime → chain → watchlist hunt

## Highest-value additions (from competitors)

1. **`bulk-search`** — file of `@channels` + keyword/OR → JSON (TOT). Fits fraud hunting across known lists.

**Done (v0.4+):** Sherlock username pivot (`punkgram.py pivot`) — extract from DB/JSON → Sherlock batch → JSON/CSV (Hackers-Arise style).

**Done (v0.4.1):** Guided investigation menu + `output/cases/` manifests + HTML channel↔user graph + plain-language report legends.

**Done (v0.4.2):** FloodWait abort (no silent Telethon sleep loops); people-hunt merges linked discussion roster; unicode title fold for resolve.
2. **`monitor`** — live NewMessage handler + keyword alert (TOT). Catch operator reappearance in real time.
3. **Forwards edgelist export** — CSV `source_chat,target_chat,count` for Gephi (Telepathy). Amplifies cluster mapping (BlgFat / Marquis).
4. **Dialog export CSV** — inventory of joined chats for session OPSEC / second-account sync (Telepathy `-e`).
5. **HTML dossier** — single shareable report (TOT HTML export + PunkGram chain MD).
6. **`--proxy`** — SOCKS5 for guest when pfSense/Proton path is down (optional; lab policy aware).

## Bugs found in this audit (PunkGram)

| Issue | Severity | Status |
|---|---|---|
| `watchlist hunt` SearchGlobal fuzzy FP (e.g. `@marik_crow` matched unrelated RU text) | HIGH | **fixed** — require `@handle` or whole-token username; query only `@user` |
| Soft targets numeric id → `AttributeError: 'int' has no strip` | CRIT (prior) | **fixed** earlier + re-verified OK |
| `hunt -t @user` treated as channel (user never watched) | HIGH UX | **fixed** — auto-watch User |
| Coverage table missing → operator thinks hunt “found” wrong people | MED | **fixed** — Watched coverage HIT/no hit |

## Smoke results (post-modules)

See `output/qa_audit/findings.json` — after FP filter unit tests:

- resolve / profile / members / messages / channel-intel / people-hunt / cybercrime / track / media → OK
- watch_hunt AttributeError → OK
- SearchGlobal precision → unit tests pass; re-hunt verifies weak=0 for fuzzy RU / “Nigerian authorities”
