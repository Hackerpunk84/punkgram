"""Credits: @hackerpunk — PhD Curzi Fernando L.

Non-interactive OSINT chain:
  cybercrime discovery → pick best target → members → people-hunt →
  channel-intel → profile (admins/humans) → media EXIF/GPS → dossier export.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import ui
from client import resolve_entity
from modules.channel_intel import gather_channel_intel
from modules.cybercrime import discover_cybercrime
from modules.media import download_media_from_messages
from modules.members import scrape_members
from modules.messages import scrape_messages
from modules.people_hunt import gather_people_hunt
from modules.profile import lookup_target


def _pick_targets(channels: list[dict], limit: int = 3) -> list[dict]:
    """Prefer megagroup / no-username (already ranked by discover)."""
    out = []
    for ch in channels:
        if not ch.get("id"):
            continue
        out.append(ch)
        if len(out) >= limit:
            break
    return out


def _target_ref(ch: dict) -> str:
    if ch.get("username"):
        return f"@{ch['username']}"
    return str(ch.get("id"))


def _person_confidence(person: dict) -> str:
    role = person.get("role") or ""
    memb = person.get("membership") or ""
    sources = set(person.get("sources") or [])
    if person.get("source"):
        sources.add(person["source"])
    if role in ("creator", "admin") or memb == "confirmed":
        return "high"
    if sources & {
        "mention",
        "mention_id",
        "invite_peek",
        "forwards",
        "reactions",
        "get_participant",
        "admins_filter",
    }:
        return "medium"
    return "low"


def build_dossier(entry: dict) -> dict:
    """Compact operator dossier from a chain entry."""
    humans = [
        p
        for p in (entry.get("people") or []) + (entry.get("members") or [])
        if not p.get("is_bot")
    ]
    # dedupe
    seen: set[int] = set()
    uniq = []
    for h in humans:
        hid = h.get("id")
        if not hid or hid in seen:
            continue
        seen.add(hid)
        h = {**h, "confidence": _person_confidence(h)}
        uniq.append(h)
    uniq.sort(
        key=lambda m: (
            {"high": 0, "medium": 1, "low": 2}.get(m.get("confidence"), 9),
            0 if m.get("role") in ("creator", "admin") else 1,
        )
    )

    return {
        "target": entry.get("target"),
        "channel": (entry.get("intel") or {}).get("channel") or entry.get("channel"),
        "staff": [
            m
            for m in (entry.get("members") or [])
            if m.get("role") in ("creator", "admin")
        ],
        "humans": uniq[:40],
        "humans_high": [h for h in uniq if h.get("confidence") == "high"][:20],
        "profiles": entry.get("profiles") or [],
        "pivots": (entry.get("intel") or {}).get("pivots") or [],
        "gps": entry.get("gps_hits") or [],
        "phones": [
            p
            for p in (entry.get("profiles") or [])
            if p.get("phone") and p.get("phone") not in ("hidden", "-", None, "")
        ],
        "notes": entry.get("notes") or [],
        "scraped_at": entry.get("scraped_at"),
    }


def export_dossier(dossier: dict, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dossier, indent=2, ensure_ascii=False, default=str))

    md = path.with_suffix(".md")
    lines = [
        f"# Operator dossier — {dossier.get('target')}",
        "",
        f"- scraped_at: `{dossier.get('scraped_at')}`",
        f"- channel: `{dossier.get('channel')}`",
        f"- staff: **{len(dossier.get('staff') or [])}**",
        f"- humans: **{len(dossier.get('humans') or [])}**",
        f"- phones exposed: **{len(dossier.get('phones') or [])}**",
        f"- GPS hits: **{len(dossier.get('gps') or [])}**",
        "",
        "## Staff",
    ]
    for s in dossier.get("staff") or []:
        lines.append(
            f"- `{s.get('role')}` id=`{s.get('id')}` "
            f"@{s.get('username') or '-'} {s.get('first_name') or ''}"
        )
    lines += ["", "## Humans / operators"]
    for h in (dossier.get("humans") or [])[:30]:
        lines.append(
            f"- [{h.get('confidence') or '?'}] id=`{h.get('id')}` @{h.get('username') or '-'} "
            f"role={h.get('role')} membership={h.get('membership') or '-'} "
            f"src={h.get('sources') or h.get('source')}"
        )
    lines += ["", "## Profiles"]
    for p in dossier.get("profiles") or []:
        lines.append(
            f"- {p.get('handle')} phone=`{p.get('phone')}` "
            f"last={p.get('last_seen')} bio={(p.get('bio') or '')[:80]!r}"
        )
    lines += ["", "## Pivots"]
    for piv in (dossier.get("pivots") or [])[:20]:
        lines.append(f"- {piv.get('kind')}: {piv.get('value')}")
    lines += ["", "## GPS"]
    for g in dossier.get("gps") or []:
        lines.append(f"- {g}")
    lines += ["", "## Notes"]
    for n in dossier.get("notes") or []:
        lines.append(f"- {n}")
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


async def run_osint_chain(
    client,
    *,
    pack: str = "fraud",
    max_queries: int = 6,
    deep: bool = True,
    pick: int = 2,
    target: str | None = None,
    message_limit: int = 80,
    max_members: int = 200,
    media_files: int = 8,
    images_only: bool = True,
    out_dir: str = "output/osint_chain",
) -> dict:
    """Full non-interactive chain. Returns aggregate report."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scraped_at = datetime.utcnow().isoformat() + "Z"
    report: dict = {
        "scraped_at": scraped_at,
        "pack": pack,
        "discovery": {},
        "entries": [],
        "dossiers": [],
    }

    targets: list[str] = []
    if target:
        targets = [target]
    else:
        ui.progress(f"CHAIN cybercrime pack={pack} deep={deep}")
        disc = await discover_cybercrime(
            client,
            pack=pack,
            max_queries=max_queries,
            deep=deep,
            use_posts=False,
            fingerprint=True,
        )
        report["discovery"] = {
            "channels": len(disc.get("channels") or []),
            "noise": disc.get("filtered_noise"),
            "raw": disc.get("raw_hits_total"),
            "top": [
                {
                    "id": c.get("id"),
                    "username": c.get("username"),
                    "title": c.get("title"),
                    "megagroup": c.get("megagroup"),
                    "osint_score": c.get("osint_score"),
                }
                for c in (disc.get("channels") or [])[:10]
            ],
        }
        (out / "discovery.json").write_text(
            json.dumps(disc, indent=2, ensure_ascii=False, default=str)
        )
        picked = _pick_targets(disc.get("channels") or [], limit=pick)
        targets = [_target_ref(c) for c in picked]
        if not targets:
            report["notes"] = ["Nessun target dalla discovery."]
            return report
        ui.progress(f"CHAIN picked → {', '.join(targets)}")

    for t in targets:
        ui.progress(f"CHAIN target {t}")
        entry: dict = {
            "target": t,
            "scraped_at": scraped_at,
            "members": [],
            "people": [],
            "intel": {},
            "profiles": [],
            "gps_hits": [],
            "notes": [],
        }

        try:
            mem = await scrape_members(client, t, max_members=max_members, join_invite=False)
            entry["members"] = mem
        except Exception as e:
            entry["notes"].append(f"members: {type(e).__name__}: {e}")

        try:
            ph = await gather_people_hunt(
                client,
                t,
                join_invite=False,
                message_limit=message_limit,
                alphabet=False,
                enrich=True,
                advanced=True,
            )
            entry["people"] = ph.get("people") or []
            entry["notes"].extend(ph.get("notes") or [])
            entry["api_status"] = ph.get("api_status")
        except Exception as e:
            entry["notes"].append(f"people-hunt: {type(e).__name__}: {e}")

        try:
            intel = await gather_channel_intel(
                client,
                t,
                join_invite=False,
                message_limit=message_limit,
                linked_member_limit=100,
            )
            entry["intel"] = {
                "channel": intel.get("channel"),
                "pivots": intel.get("resolved_pivots") or intel.get("about_pivots"),
                "linked": intel.get("linked_discussion"),
                "notes": intel.get("notes"),
            }
        except Exception as e:
            entry["notes"].append(f"intel: {type(e).__name__}: {e}")

        # Profiles: human staff + confirmed people + pivots users
        to_profile: list[str] = []
        for m in entry["members"]:
            if m.get("is_bot"):
                continue
            # Always profile staff; sample a few regular members without username noise
            if m.get("role") in ("creator", "admin") or (
                m.get("username") and len(to_profile) < 6
            ):
                to_profile.append(
                    f"@{m['username']}" if m.get("username") else str(m.get("id"))
                )
        for p in entry["people"]:
            if p.get("is_bot"):
                continue
            if p.get("membership") == "confirmed" or p.get("role") in ("creator", "admin"):
                to_profile.append(
                    f"@{p['username']}" if p.get("username") else str(p.get("id"))
                )
        for piv in (entry.get("intel") or {}).get("pivots") or []:
            if piv.get("kind") in ("mention", "username", "bot_deeplink") and piv.get(
                "username"
            ):
                to_profile.append(f"@{piv['username'].lstrip('@')}")

        seen_h: set[str] = set()
        for handle in to_profile:
            if not handle or handle in seen_h or handle == "None":
                continue
            seen_h.add(handle)
            if len(seen_h) > 12:
                break
            try:
                prof = await lookup_target(client, handle, join_invite=False)
                if not prof:
                    continue
                entry["profiles"].append(
                    {
                        "handle": handle,
                        "id": prof.get("id"),
                        "phone": prof.get("phone"),
                        "username": prof.get("username"),
                        "bio": prof.get("bio") or prof.get("description"),
                        "last_seen": prof.get("last_seen"),
                        "common_chats_count": prof.get("common_chats_count"),
                        "profile_photo": prof.get("profile_photo"),
                        "photo_gps": (prof.get("profile_photo_exif") or {}).get("maps_url"),
                    }
                )
                if (prof.get("profile_photo_exif") or {}).get("maps_url"):
                    entry["gps_hits"].append(
                        {
                            "source": "profile_photo",
                            "handle": handle,
                            "maps": prof["profile_photo_exif"]["maps_url"],
                        }
                    )
            except Exception as e:
                entry["notes"].append(f"profile {handle}: {type(e).__name__}: {e}")

        # Media GPS on channel
        try:
            entity = await resolve_entity(client, t, join_invite=False)
            msgs = await scrape_messages(client, t, limit=message_limit, join_invite=False)
            media_dir = out / f"media_{t.lstrip('@').replace('/', '_')}"
            results = await download_media_from_messages(
                client,
                msgs,
                entity,
                output_dir=str(media_dir),
                analyze_exif=True,
                max_files=media_files,
                max_bytes=12 * 1024 * 1024,
                timeout_s=90,
                images_only=images_only,
            )
            entry["media_files"] = len(results)
            for r in results:
                ex = r.get("exif_analysis") or {}
                if ex.get("maps_url") or ex.get("gps"):
                    entry["gps_hits"].append(
                        {
                            "source": "channel_media",
                            "path": r.get("path"),
                            "maps": ex.get("maps_url"),
                            "gps": ex.get("gps"),
                            "msg": r.get("message_id"),
                        }
                    )
        except Exception as e:
            entry["notes"].append(f"media: {type(e).__name__}: {e}")

        # Persist high-confidence operators to watchlist
        try:
            from modules.watchlist import watchlist_from_person

            for m in entry.get("members") or []:
                if m.get("is_bot"):
                    continue
                if m.get("role") in ("creator", "admin"):
                    await watchlist_from_person(
                        m, context_target=t, source="members", why=f"staff on {t}"
                    )
            for p in entry.get("people") or []:
                if p.get("is_bot"):
                    continue
                if p.get("membership") == "confirmed" or p.get("role") in (
                    "creator",
                    "admin",
                ):
                    await watchlist_from_person(
                        p, context_target=t, source="people-hunt", why=f"confirmed on {t}"
                    )
            for piv in (entry.get("intel") or {}).get("pivots") or []:
                res = piv.get("resolved") or {}
                if res.get("type") == "User" and res.get("id") and not res.get("bot"):
                    await watchlist_from_person(
                        {
                            "id": res["id"],
                            "username": res.get("username"),
                            "first_name": res.get("title") or "",
                            "source": "pivot",
                            "role": "user",
                        },
                        context_target=t,
                        source="intel-pivot",
                        why=f"pivot {piv.get('kind')} {piv.get('value')}",
                    )
        except Exception as e:
            entry["notes"].append(f"watchlist: {type(e).__name__}: {e}")

        dossier = build_dossier(entry)
        slug = t.lstrip("@").replace("/", "_")[:60] or "target"
        export_dossier(dossier, out / f"dossier_{slug}.json")
        report["entries"].append(entry)
        report["dossiers"].append(dossier)

    (out / "chain_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, default=str)
    )
    ui.report_begin("OSINT CHAIN")
    print(f"targets={len(report['entries'])} pack={pack}")
    for d in report["dossiers"]:
        print(
            f"  {d.get('target')}: staff={len(d.get('staff') or [])} "
            f"humans={len(d.get('humans') or [])} "
            f"phones={len(d.get('phones') or [])} gps={len(d.get('gps') or [])}"
        )
    ui.report_end()
    ui.ok(f"Chain saved → {out}/")
    return report
