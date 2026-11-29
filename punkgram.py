#!/usr/bin/env python3
"""
PunkGram — HackerPunk Telegram OSINT Toolkit
============================================
Version : 0.3.0-test (cybercrime + channel fingerprints)
Author  : @hackerpunk — PhD Curzi Fernando L.
Lab     : HackerPunk Lab

Based on methodology from Hackers-Arise (Telegram OSINT toolkit article).
Authorized OSINT / lab use only.
"""

from __future__ import annotations

import asyncio
import re
from datetime import datetime

import click

import i18n
import ui
import utils
from client import get_client, start_client


def safe_target_slug(target: str) -> str:
    """Build a filesystem-safe slug for output filenames."""
    slug = re.sub(r"^https?://", "", target.strip(), flags=re.I)
    slug = slug.lstrip("@").replace("t.me/", "")
    slug = re.sub(r"[^A-Za-z0-9._+-]+", "_", slug).strip("_")
    return slug[:80] or "target"


CREDITS = f"""{ui.TOOL_NAME} v{ui.TOOL_VERSION} ({ui.TOOL_STAGE})
{ui.TOOL_TAGLINE}
Author: {ui.AUTHOR}
Lab: {ui.LAB}
Blog: {ui.BLOG_URL}
GitHub: {ui.GITHUB_URL}
Slug: {ui.TOOL_SLUG}

Naming candidates:
""" + "\n".join(f"  • {n} — {why}" for n, why in ui.NAME_CANDIDATES) + """

Authorized OSINT / lab use only."""


# ---------------------------------------------------------------------------
# Shared option decorators
# ---------------------------------------------------------------------------

def target_option():
    return click.option(
        "--target",
        "-t",
        required=False,
        default=None,
        help="Target — @user | t.me/name | t.me/+INVITE | title",
    )


def join_option():
    return click.option(
        "--join-invite",
        is_flag=True,
        default=False,
        help="Auto-join private invite t.me/+INVITE",
    )


def save_options():
    def wrapper(fn):
        fn = click.option("--output", "-o", default=None, help="Save JSON here (skip prompt)")(fn)
        fn = click.option("--save", "force_save", is_flag=True, default=False, help="Save JSON without asking")(fn)
        fn = click.option("--no-save", is_flag=True, default=False, help="Never save JSON")(fn)
        return fn
    return wrapper


def resolve_target(target: str | None) -> str:
    if target:
        return target.strip()
    ui.section("Target", i18n.t("insert_subject"))
    return ui.prompt_target()


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------

@click.group(
    invoke_without_command=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    epilog=f"Credits: {ui.AUTHOR}",
)
@click.pass_context
def cli(ctx):
    """PunkGram v0.3.0-test — HackerPunk Telegram OSINT Toolkit.

    \b
    Avvio semplice:  python punkgram.py
    (logo + menu numerato)

    Comandi diretti (opzionali):
      python punkgram.py profile  -t @username
      python punkgram.py members  -t @somepublicgroup --max-members 5
      python punkgram.py messages -t @somepublicgroup --limit 5
      python punkgram.py media    -t @somepublicgroup --limit 2
      python punkgram.py channel-intel -t 'https://t.me/+INVITE'
      python punkgram.py people-hunt   -t 'https://t.me/+INVITE'
      python punkgram.py cybercrime --pack hacktivism
      python punkgram.py track add -t @canale
      python punkgram.py track list
      python punkgram.py track resolve -i CHANNEL_ID
      python punkgram.py config
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(menu)


@cli.command("credits")
def show_credits():
    """Mostra autore e note d'uso."""
    ui.banner()
    click.echo(CREDITS)


@cli.command("config")
def config_cmd():
    """Interactive wizard to configure the .env file."""
    ui.banner()
    ui.configure_env_wizard()


@cli.command("lang")
@click.argument("code", required=False, default=None)
def lang_cmd(code):
    """Set UI language: en | it (persisted in .env)."""
    import config

    ui.banner()
    if code:
        code = code.lower()
        if code not in ("en", "it"):
            ui.err("Use: en | it")
            return
        i18n.set_lang(code)
        current = config.read_env_file()
        current["LANGUAGE"] = code
        if not current.get("SESSION_NAME"):
            current["SESSION_NAME"] = config.SESSION_NAME or "osint_session"
        config.write_env_file(current)
        ui.ok(i18n.t("lang_saved", lang=code))
    else:
        ui.configure_language_wizard()


async def _run_test_connection():
    from client import get_run_session_info, cleanup_orphan_run_sessions

    ui.banner()
    ui.section("TEST CONNESSIONE", "Verifica sessione Telethon / account")
    await utils.init_db()
    n = cleanup_orphan_run_sessions()
    if n:
        ui.info(f"Puliti {n} file orfani da run precedenti")

    async def work(client):
        me = await client.get_me()
        info = get_run_session_info()
        ui.ok(
            f"Connesso come: {me.first_name} "
            f"(@{me.username or '-'})  id={me.id}"
        )
        ui.info(
            f"Sessione isolata: {info.get('run_id')}  ·  "
            f"canonical={info.get('canonical')}"
        )
        return me

    await _with_client(work)


@cli.command("menu")
def menu():
    """Numbered menu — main toolkit UI."""
    import config

    # First-run / incomplete credentials → offer setup immediately
    cfg = config.reload_config()
    if not cfg["configured"]:
        ui.banner()
        ui.warn(i18n.t("env_missing"))
        ui.show_env_status()
        if ui.prompt_yes_no(i18n.t("env_setup_now"), default=True):
            ui.configure_env_wizard()

    while True:
        ui.banner()
        cfg = config.reload_config()
        if cfg["configured"]:
            ui.tip(i18n.t("env_ok", phone=cfg["PHONE"], session=cfg["SESSION_NAME"]))
        else:
            ui.warn(i18n.t("env_incomplete"))
        ui.show_main_menu()

        choice = ui.prompt_choice(
            i18n.t("choose_option"),
            choices=["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
            default="1",
        )

        if choice == "0":
            ui.ok(i18n.t("goodbye"))
            return

        if choice == "10":
            click.echo(CREDITS)
            click.pause(info=i18n.t("press_enter"))
            continue

        if choice == "11":
            ui.configure_env_wizard()
            click.pause(info=i18n.t("press_enter"))
            continue

        if choice == "12":
            ui.configure_language_wizard()
            click.pause(info=i18n.t("press_enter"))
            continue

        if choice == "9":
            try:
                asyncio.run(_run_test_connection())
            except Exception as e:
                ui.err(i18n.t("test_fail", e=e))
            click.pause(info=i18n.t("press_enter"))
            continue

        if choice == "7":
            from modules.cybercrime import KEYWORD_PACKS, print_packs_catalog

            ph = ui.PLACEHOLDERS()
            ui.section("CYBERCRIME", i18n.t("cyber_sub"))
            print_packs_catalog()
            ui.tip(ph["cybercrime"])
            ui.tip(i18n.t("cyber_packs", packs=", ".join(KEYWORD_PACKS.keys()) + ", all"))
            pack = ui.prompt_str("Pack", default="hacktivism", show_default=True)
            extra = ui.prompt_str(
                i18n.t("cyber_extra"),
                default="",
                empty_hint=ui.guide(i18n.t("empty_none")),
            )
            extra_list = [x.strip() for x in extra.split(",") if x.strip()]
            max_q = ui.prompt_int(i18n.t("cyber_max_q"), 8)
            do_fp = ui.prompt_yes_no(i18n.t("cyber_fp"), default=True)
            do_deep = ui.prompt_yes_no("Deep search (varianti + pivot + dialog)?", default=True)
            try:
                asyncio.run(
                    _run_cybercrime(
                        pack=pack,
                        extra=extra_list,
                        max_queries=max_q,
                        fingerprint=do_fp,
                        use_global=True,
                        output=None,
                        force_save=False,
                        no_save=False,
                        deep=do_deep,
                    )
                )
            except Exception as e:
                ui.err(i18n.t("error", e=e))
            click.echo("")
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                ui.ok(i18n.t("goodbye"))
                return
            continue

        if choice == "8":
            ph = ui.PLACEHOLDERS()
            ui.section("TRACK", i18n.t("track_sub"))
            ui.tip(ph["track"])
            action = ui.prompt_str(
                i18n.t("track_action"),
                default="list",
                show_default=True,
                empty_hint=ui.guide("[add|list|resolve|show]"),
            ).lower()
            if action not in ("add", "list", "resolve", "show"):
                action = "list"
            try:
                if action == "list":
                    asyncio.run(_run_track_list(label=None))
                elif action == "add":
                    target = ui.prompt_target(example=i18n.t("track_example"))
                    join_invite = ui.ask_join_if_needed(target)
                    labels = ui.prompt_str(
                        i18n.t("track_labels"),
                        default="watched",
                        show_default=True,
                    )
                    label_list = [x.strip() for x in labels.split(",") if x.strip()]
                    asyncio.run(
                        _run_track_add(
                            target=target,
                            join_invite=join_invite,
                            labels=label_list,
                            output=None,
                            force_save=True,
                            no_save=False,
                        )
                    )
                elif action in ("resolve", "show"):
                    cid = ui.prompt_int(i18n.t("track_id"), 0)
                    if not cid:
                        ui.err(i18n.t("track_id_req"))
                    elif action == "show":
                        asyncio.run(_run_track_show(cid))
                    else:
                        asyncio.run(_run_track_resolve(cid))
            except Exception as e:
                ui.err(i18n.t("error", e=e))
            click.echo("")
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                ui.ok(i18n.t("goodbye"))
                return
            continue

        # --- modules that need a target ---
        ph = ui.PLACEHOLDERS()
        examples = {
            "1": ph["profile"],
            "2": ph["members"],
            "3": ph["messages"],
            "4": ph["media"],
            "5": ph["intel"],
            "6": ph["people"],
        }
        titles = {
            "1": "PROFILE",
            "2": "MEMBERS",
            "3": "MESSAGES",
            "4": "MEDIA",
            "5": "CHANNEL-INTEL",
            "6": "PEOPLE-HUNT",
        }

        ui.section(titles[choice], i18n.t("enter_target"))
        target = ui.prompt_target(example=examples[choice])
        join_invite = ui.ask_join_if_needed(target)

        try:
            if choice == "1":
                asyncio.run(
                    _run_profile(
                        target=target,
                        join_invite=join_invite,
                        output=None,
                        force_save=False,
                        no_save=False,
                        db=False,
                    )
                )
            elif choice == "2":
                max_members = ui.prompt_int(i18n.t("max_members"), 5)
                asyncio.run(
                    _run_members(
                        target=target,
                        join_invite=join_invite,
                        max_members=max_members,
                        preview=50,
                        skip_intel=False,
                        force_intel=False,
                        intel_limit=200,
                        output=None,
                        force_save=False,
                        no_save=False,
                        db=False,
                    )
                )
            elif choice == "3":
                limit = ui.prompt_int(i18n.t("msg_limit"), 5)
                keyword = ui.prompt_str(
                    i18n.t("msg_keyword"),
                    default="",
                    empty_hint=ui.guide(i18n.t("empty_none")),
                ) or None
                asyncio.run(
                    _run_messages(
                        target=target,
                        join_invite=join_invite,
                        limit=limit,
                        keyword=keyword,
                        since=None,
                        until=None,
                        preview=30,
                        output=None,
                        force_save=False,
                        no_save=False,
                        db=False,
                    )
                )
            elif choice == "4":
                limit = ui.prompt_int(i18n.t("media_limit"), 2)
                output_dir = ui.prompt_str(
                    i18n.t("media_dir"),
                    default="output/media",
                    show_default=True,
                )
                asyncio.run(
                    _run_media(
                        target=target,
                        join_invite=join_invite,
                        limit=limit,
                        output_dir=output_dir,
                        no_exif=False,
                        preview=30,
                        output=None,
                        force_save=False,
                        no_save=False,
                    )
                )
            elif choice == "5":
                limit = ui.prompt_int(i18n.t("intel_posts"), 200)
                asyncio.run(
                    _run_channel_intel(
                        target=target,
                        join_invite=join_invite,
                        limit=limit,
                        linked_members=200,
                        output=None,
                        force_save=False,
                        no_save=False,
                    )
                )
            elif choice == "6":
                limit = ui.prompt_int(i18n.t("people_posts"), 150)
                alphabet = ui.prompt_yes_no(i18n.t("people_alphabet"), default=True)
                asyncio.run(
                    _run_people_hunt(
                        target=target,
                        join_invite=join_invite,
                        limit=limit,
                        alphabet=alphabet,
                        enrich=True,
                        output=None,
                        force_save=False,
                        no_save=False,
                    )
                )
        except Exception as e:
            ui.err(i18n.t("error", e=e))

        click.echo("")
        if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
            ui.ok(i18n.t("goodbye"))
            return


# ---------------------------------------------------------------------------
# Async runners (shared by CLI flags + menu)
# ---------------------------------------------------------------------------

async def _with_client(coro_factory):
    """Start Telethon on isolated run-session; disconnect, sync auth, release lock."""
    from client import release_session_lock, sync_run_session_to_canonical

    client = get_client()
    try:
        await start_client(client)
        return await coro_factory(client)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
        # Persist auth/entity cache back to canonical before unlocking this run
        try:
            sync_run_session_to_canonical()
        except Exception:
            pass
        release_session_lock()


async def _run_profile(target, join_invite, output, force_save, no_save, db):
    from modules.profile import lookup_target, display_profile

    ui.banner()
    ui.section("PROFILE", f"Target → {target}")
    ui.tip(ui.PLACEHOLDERS()["profile"])

    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Lookup entità")
        return await lookup_target(client, target, join_invite=join_invite)

    data = await _with_client(work)
    if not data:
        ui.err("Nessun dato profilo.")
        return

    ui.step(2, 2, "Report")
    display_profile(data)
    ui.maybe_save_json(
        data,
        f"output/profile_{safe_target_slug(target)}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )
    if db:
        await utils.save_profile_db(data)


async def _run_members(
    target,
    join_invite,
    max_members,
    preview,
    skip_intel,
    force_intel,
    intel_limit,
    output,
    force_save,
    no_save,
    db,
):
    from modules.members import scrape_members, display_members

    ui.banner()
    ui.section(
        "MEMBERS",
        "Enumera iscritti/admin. Su canali broadcast la lista può essere nascosta.",
    )
    ui.tip(ui.PLACEHOLDERS()["members"])
    ui.tip(f"Target → {target}  ·  max={max_members}")

    slug = safe_target_slug(target)
    await utils.init_db()

    async def work(client):
        ui.step(1, 3, "Scrape members / admin")
        data = await scrape_members(
            client,
            target,
            max_members=max_members,
            join_invite=join_invite,
        )

        if data:
            ui.step(2, 3, "Report members")
            display_members(target, data, preview=preview)
            ui.maybe_save_json(
                data,
                f"output/members_{slug}.json",
                output=output,
                force_save=force_save,
                no_save=no_save,
            )
            if db:
                await utils.save_members_db(data)

            if skip_intel:
                ui.tip("Channel-intel disabilitato (--no-intel).")
                return

            # Always offer advanced intel after a regular members run
            ui.step(3, 3, "Opzione channel-intel")
            await ui.offer_channel_intel(
                client,
                target,
                join_invite=join_invite,
                intel_limit=intel_limit,
                linked_member_limit=min(max_members, 500),
                output=output,
                force_save=force_save,
                no_save=no_save,
                default_yes=bool(force_intel),
                slug=slug,
            )
            return

        # Empty / hidden member list
        ui.warn(
            "Member list vuota o nascosta (tipico dei canali broadcast). "
            "La lista iscritti non è esposta via API senza privilegi admin."
        )
        if skip_intel:
            ui.tip("Fallback intel disabilitato (--no-intel).")
            return

        ui.step(2, 3, "Channel-intel consigliato")
        await ui.offer_channel_intel(
            client,
            target,
            join_invite=join_invite,
            intel_limit=intel_limit,
            linked_member_limit=min(max_members, 500),
            output=output,
            force_save=force_save,
            no_save=no_save,
            default_yes=True,
            slug=slug,
        )
        ui.step(3, 3, "People-hunt consigliato")
        await ui.offer_people_hunt(
            client,
            target,
            join_invite=join_invite,
            message_limit=intel_limit,
            alphabet=True,
            enrich=True,
            output=output,
            force_save=force_save,
            no_save=no_save,
            default_yes=True,
            slug=slug,
        )

    await _with_client(work)


async def _run_messages(
    target, join_invite, limit, keyword, since, until, preview, output, force_save, no_save, db
):
    from modules.messages import scrape_messages, display_messages, serializable_messages

    ui.banner()
    ui.section("MESSAGES", f"Target → {target}  ·  limit={limit}")
    ui.tip(ui.PLACEHOLDERS()["messages"])

    since_dt = datetime.fromisoformat(since) if since else None
    until_dt = datetime.fromisoformat(until) if until else None

    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Harvest messaggi")
        return await scrape_messages(
            client,
            target,
            keyword=keyword,
            since=since_dt,
            until=until_dt,
            limit=limit,
            join_invite=join_invite,
        )

    data = await _with_client(work)
    if not data:
        ui.err("Nessun messaggio raccolto.")
        return

    ui.step(2, 2, "Report")
    display_messages(target, data, preview=preview)
    clean = serializable_messages(data)
    ui.maybe_save_json(
        clean,
        f"output/messages_{safe_target_slug(target)}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )
    if db:
        await utils.save_messages_db(clean)


async def _run_media(
    target,
    join_invite,
    limit,
    output_dir,
    no_exif,
    preview,
    output,
    force_save,
    no_save,
    max_mb=15,
    timeout_s=120,
):
    from modules.messages import scrape_messages
    from modules.media import download_media_from_messages, display_media
    from client import resolve_entity

    # Scan more messages than media-files wanted (many posts have no media)
    scan_limit = max(limit * 15, 40)

    ui.banner()
    ui.section(
        "MEDIA",
        f"Target → {target}  ·  max_files={limit}  ·  scan={scan_limit}  ·  "
        f"max_mb={max_mb}  ·  timeout={timeout_s}s",
    )
    ui.tip(ui.PLACEHOLDERS()["media"])
    ui.tip(
        "Video grandi su altro DC Telegram sembrano 'bloccati' senza progress — "
        "ora c'è barra + skip oltre max-mb + timeout."
    )

    await utils.init_db()

    async def work(client):
        ui.step(1, 3, "Resolve + scrape messaggi (cerca media)")
        entity = await resolve_entity(client, target, join_invite=join_invite)
        msgs = await scrape_messages(
            client, target, limit=scan_limit, join_invite=join_invite
        )
        ui.step(2, 3, "Download media / EXIF")
        return await download_media_from_messages(
            client,
            msgs,
            entity,
            output_dir=output_dir,
            analyze_exif=not no_exif,
            max_files=limit,
            max_bytes=int(max_mb * 1024 * 1024) if max_mb > 0 else 0,
            timeout_s=float(timeout_s),
        )

    results = await _with_client(work)
    if not results:
        ui.warn("Nessun media scaricato.")
        return

    ui.step(3, 3, "Report")
    display_media(target, results, preview=preview)
    ui.maybe_save_json(
        results,
        f"output/media_meta_{safe_target_slug(target)}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )


async def _run_channel_intel(
    target, join_invite, limit, linked_members, output, force_save, no_save
):
    from modules.channel_intel import gather_channel_intel, display_channel_intel

    ui.banner()
    ui.section(
        "CHANNEL-INTEL",
        "Modulo avanzato per canali broadcast / members nascosti.",
    )
    ui.tip(ui.PLACEHOLDERS()["intel"])
    ui.tip(f"Target → {target}")

    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Raccolta intel")
        return await gather_channel_intel(
            client,
            target,
            join_invite=join_invite,
            message_limit=limit,
            linked_member_limit=linked_members,
        )

    report = await _with_client(work)
    ui.step(2, 2, "Report")
    display_channel_intel(report)
    ui.maybe_save_json(
        report,
        f"output/channel_intel_{safe_target_slug(target)}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )


async def _run_people_hunt(
    target, join_invite, limit, alphabet, enrich, output, force_save, no_save
):
    from modules.people_hunt import gather_people_hunt, display_people_hunt

    ui.banner()
    ui.section(
        "PEOPLE-HUNT",
        "Path API alternate per admin / user / bot su canali tipo NoName "
        "(invite peek, bots, alphabet search, contacts.Search, mentions, GetParticipant).",
    )
    ui.tip(ui.PLACEHOLDERS()["people"])
    ui.tip(f"Target → {target}")

    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "People-hunt suite")
        return await gather_people_hunt(
            client,
            target,
            join_invite=join_invite,
            message_limit=limit,
            alphabet=alphabet,
            enrich=enrich,
        )

    report = await _with_client(work)
    ui.step(2, 2, "Report")
    display_people_hunt(report)
    ui.maybe_save_json(
        report,
        f"output/people_hunt_{safe_target_slug(target)}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )


async def _run_cybercrime(
    pack,
    extra,
    max_queries,
    fingerprint,
    use_global,
    output,
    force_save,
    no_save,
    use_posts=True,
    use_hashtag=True,
    use_web=True,
    use_about=True,
    deep=False,
):
    from modules.cybercrime import discover_cybercrime, display_cybercrime

    ui.banner()
    ui.section(
        "CYBERCRIME",
        f"pack={pack}  ·  max_queries={max_queries}  ·  fingerprint={fingerprint}  ·  "
        f"posts={use_posts} hashtag={use_hashtag} web={use_web} about={use_about}  ·  "
        f"deep={deep}",
    )
    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Multi-API keyword discovery" + (" + DEEP" if deep else ""))
        return await discover_cybercrime(
            client,
            pack=pack,
            extra_queries=extra or None,
            use_global=use_global,
            use_posts=use_posts,
            use_hashtag=use_hashtag,
            use_web=use_web,
            use_about=use_about,
            deep=deep,
            max_queries=max_queries,
            fingerprint=fingerprint,
        )

    report = await _with_client(work)
    ui.step(2, 2, "Report")
    display_cybercrime(report)
    ui.maybe_save_json(
        report,
        f"output/cybercrime_{pack}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )


async def _run_track_add(target, join_invite, labels, output, force_save, no_save):
    from modules.channel_track import build_fingerprint, save_fingerprint, display_fingerprint

    ui.banner()
    ui.section("TRACK ADD", f"Target → {target}")
    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Build fingerprint")
        fp = await build_fingerprint(
            client, target, join_invite=join_invite, labels=labels
        )
        await save_fingerprint(fp, source="track_add")
        return fp

    fp = await _with_client(work)
    ui.step(2, 2, "Report")
    display_fingerprint(fp)
    ui.ok(f"Fingerprint salvato → channel_id={fp.get('channel_id')}")
    ui.maybe_save_json(
        fp,
        f"output/fingerprint_{fp.get('channel_id')}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )


async def _run_track_list(label=None):
    from modules.channel_track import (
        list_fingerprints,
        display_track_list,
        purge_polluted_fingerprints,
    )

    ui.banner()
    ui.section("TRACK LIST", "Fingerprint in SQLite")
    await utils.init_db()
    # Always scrub cybersec-news FPs mislabeled as drugs/weapons by early cybercrime runs
    scrub = await purge_polluted_fingerprints()
    n_rm = len(scrub.get("removed") or [])
    if n_rm:
        ui.warn(
            f"Purgati {n_rm} fingerprint spurii (cybersec news etichettati drugs/weapons)."
        )
        for r in scrub["removed"][:8]:
            ui.info(f"  − {r.get('title')} @{r.get('username')} labels={r.get('labels')}")
    rows = await list_fingerprints(label=label)
    display_track_list(rows)
    if not rows:
        ui.warn("Nessuna firma in DB. Usa track add o cybercrime con fingerprint.")


async def _run_track_purge():
    from modules.channel_track import purge_polluted_fingerprints

    ui.banner()
    ui.section("TRACK PURGE", "Rimuove FP spurii cybercrime→drugs")
    await utils.init_db()
    scrub = await purge_polluted_fingerprints()
    removed = scrub.get("removed") or []
    ui.ok(f"Rimossi {len(removed)} · mantenuti {scrub.get('kept', 0)}")
    for r in removed[:20]:
        ui.info(f"  − id={r.get('channel_id')} {(r.get('title') or '')[:40]} labels={r.get('labels')}")
    if not removed:
        ui.info("Nessun fingerprint spurio da rimuovere.")


async def _run_track_show(channel_id: int):
    from modules.channel_track import get_fingerprint, display_fingerprint

    ui.banner()
    await utils.init_db()
    fp = await get_fingerprint(channel_id)
    if not fp:
        ui.err(f"Nessun fingerprint per id={channel_id}")
        return
    display_fingerprint(fp)


async def _run_track_resolve(channel_id: int):
    from modules.channel_track import resolve_tracked, display_resolve

    ui.banner()
    ui.section("TRACK RESOLVE", f"Ri-trova channel_id={channel_id}")
    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Re-resolve suite")
        return await resolve_tracked(client, channel_id)

    result = await _with_client(work)
    ui.step(2, 2, "Report")
    display_resolve(result)


# ---------------------------------------------------------------------------
# Click commands
# ---------------------------------------------------------------------------

@cli.command()
@target_option()
@join_option()
@save_options()
@click.option("--db", is_flag=True, default=False, help="Salva anche su SQLite")
def profile(target, join_invite, output, force_save, no_save, db):
    """[1] Scheda profilo user/bot/canale/gruppo."""
    target = resolve_target(target)
    asyncio.run(
        _run_profile(target, join_invite, output, force_save, no_save, db)
    )


@cli.command()
@target_option()
@join_option()
@click.option("--max-members", default=5000, show_default=True, help="Limite iscritti da raccogliere")
@click.option("--preview", default=50, show_default=True, help="Righe mostrate a video")
@click.option("--no-intel", "skip_intel", is_flag=True, default=False, help="Non offrire channel-intel a fine run")
@click.option("--intel", "force_intel", is_flag=True, default=False, help="Offri channel-intel con default Sì")
@click.option("--intel-limit", default=200, show_default=True, help="Post da analizzare in channel-intel")
@save_options()
@click.option("--db", is_flag=True, default=False, help="Salva members anche su SQLite")
def members(
    target,
    join_invite,
    max_members,
    preview,
    skip_intel,
    force_intel,
    intel_limit,
    output,
    force_save,
    no_save,
    db,
):
    """[2] Enumera members/admin, poi chiede se avanzare con channel-intel."""
    target = resolve_target(target)
    asyncio.run(
        _run_members(
            target,
            join_invite,
            max_members,
            preview,
            skip_intel,
            force_intel,
            intel_limit,
            output,
            force_save,
            no_save,
            db,
        )
    )


@cli.command("channel-intel")
@target_option()
@join_option()
@click.option("--limit", "-l", default=200, show_default=True, help="Post recenti da analizzare")
@click.option("--linked-members", default=200, show_default=True, help="Max members dal gruppo discussion")
@save_options()
def channel_intel(target, join_invite, limit, linked_members, output, force_save, no_save):
    """[5] Intel avanzata: linked chat, bot, pivot, firme, dialog correlati."""
    target = resolve_target(target)
    asyncio.run(
        _run_channel_intel(
            target, join_invite, limit, linked_members, output, force_save, no_save
        )
    )


@cli.command("people-hunt")
@target_option()
@join_option()
@click.option("--limit", "-l", default=150, show_default=True, help="Post da scansionare per mention")
@click.option("--no-alphabet", is_flag=True, default=False, help="Salta alphabet search")
@click.option("--no-enrich", is_flag=True, default=False, help="Salta GetFullUser")
@save_options()
def people_hunt(target, join_invite, limit, no_alphabet, no_enrich, output, force_save, no_save):
    """[6] Admin/user/bot hunt via API alternate (broadcast / invite / NoName)."""
    target = resolve_target(target)
    asyncio.run(
        _run_people_hunt(
            target,
            join_invite,
            limit,
            alphabet=not no_alphabet,
            enrich=not no_enrich,
            output=output,
            force_save=force_save,
            no_save=no_save,
        )
    )


@cli.command()
@target_option()
@join_option()
@click.option("--limit", "-l", default=100, show_default=True)
@click.option("--keyword", "-k", default=None, help="Filtro testo opzionale")
@click.option("--since", default=None, help="Data minima YYYY-MM-DD")
@click.option("--until", default=None, help="Data massima YYYY-MM-DD")
@click.option("--preview", default=30, show_default=True)
@save_options()
@click.option("--db", is_flag=True, default=False)
def messages(target, join_invite, limit, keyword, since, until, preview, output, force_save, no_save, db):
    """[3] Harvest messaggi con filtri opzionali."""
    target = resolve_target(target)
    asyncio.run(
        _run_messages(
            target, join_invite, limit, keyword, since, until, preview, output, force_save, no_save, db
        )
    )


@cli.command()
@target_option()
@join_option()
@click.option(
    "--limit",
    "-l",
    default=5,
    show_default=True,
    help="Max file media da scaricare (non n. messaggi)",
)
@click.option("--output-dir", default="output/media", show_default=True)
@click.option("--no-exif", is_flag=True, default=False, help="Salta analisi EXIF/GPS")
@click.option(
    "--max-mb",
    default=15.0,
    show_default=True,
    help="Skip file più grandi (MiB). 0 = nessun limite",
)
@click.option(
    "--timeout",
    default=120,
    show_default=True,
    help="Timeout secondi per singolo download",
)
@click.option("--preview", default=30, show_default=True)
@save_options()
def media(
    target,
    join_invite,
    limit,
    output_dir,
    no_exif,
    max_mb,
    timeout,
    preview,
    output,
    force_save,
    no_save,
):
    """[4] Download media + EXIF/GPS."""
    target = resolve_target(target)
    asyncio.run(
        _run_media(
            target,
            join_invite,
            limit,
            output_dir,
            no_exif,
            preview,
            output,
            force_save,
            no_save,
            max_mb=max_mb,
            timeout_s=timeout,
        )
    )


@cli.command("cybercrime")
@click.option(
    "--pack",
    "-p",
    default="hacktivism",
    show_default=True,
    help=(
        "ransomware|stealers|access|carding|ddos|leaks|malware|hacktivism|"
        "crypto|drugs|weapons|documents|terrorism|fraud|counterfeit|all|custom"
    ),
)
@click.option("--query", "-q", multiple=True, help="Query extra (ripetibile)")
@click.option("--max-queries", default=10, show_default=True)
@click.option("--no-global", is_flag=True, default=False, help="Solo contacts.Search")
@click.option("--no-posts", is_flag=True, default=False, help="Disabilita channels.SearchPosts (Premium)")
@click.option("--no-hashtag", is_flag=True, default=False, help="Disabilita SearchGlobal #hashtag")
@click.option("--no-web", is_flag=True, default=False, help="Disabilita web site:t.me (DuckDuckGo)")
@click.option("--no-about", is_flag=True, default=False, help="Disabilita GetFullChannel about enrich")
@click.option("--no-fingerprint", is_flag=True, default=False, help="Non salvare firme")
@click.option(
    "--deep",
    is_flag=True,
    default=False,
    help="Ricerca approfondita: varianti query, username probe, dialog scan, pivot",
)
@save_options()
def cybercrime(
    pack,
    query,
    max_queries,
    no_global,
    no_posts,
    no_hashtag,
    no_web,
    no_about,
    no_fingerprint,
    deep,
    output,
    force_save,
    no_save,
):
    """[7] Discovery canali cybercrime / threat-intel + fingerprint opzionale."""
    asyncio.run(
        _run_cybercrime(
            pack=pack,
            extra=list(query),
            max_queries=max_queries,
            fingerprint=not no_fingerprint,
            use_global=not no_global,
            output=output,
            force_save=force_save,
            no_save=no_save,
            use_posts=not no_posts,
            use_hashtag=not no_hashtag,
            use_web=not no_web,
            use_about=not no_about,
            deep=deep,
        )
    )


@cli.group()
def track():
    """[8] Fingerprint canali + ri-resolve (stile TGStat)."""


@track.command("add")
@target_option()
@join_option()
@click.option("--label", "-L", multiple=True, default=["watched"], help="Label firma")
@save_options()
def track_add(target, join_invite, label, output, force_save, no_save):
    """Registra fingerprint di un canale."""
    target = resolve_target(target)
    asyncio.run(
        _run_track_add(
            target,
            join_invite,
            list(label) or ["watched"],
            output,
            force_save if force_save or output else True,
            no_save,
        )
    )


@track.command("list")
@click.option("--label", "-L", default=None, help="Filtra per label")
def track_list(label):
    """Elenca fingerprint salvati (auto-purge noise cybercrime)."""
    asyncio.run(_run_track_list(label=label))


@track.command("show")
@click.option("--id", "-i", "channel_id", required=True, type=int)
def track_show(channel_id):
    """Mostra fingerprint per channel_id."""
    asyncio.run(_run_track_show(channel_id))


@track.command("resolve")
@click.option("--id", "-i", "channel_id", required=True, type=int)
def track_resolve(channel_id):
    """Ri-trova un canale dalla firma salvata."""
    asyncio.run(_run_track_resolve(channel_id))


@track.command("purge")
def track_purge():
    """Rimuove fingerprint spurii (cybersec news etichettati drugs/weapons)."""
    asyncio.run(_run_track_purge())


if __name__ == "__main__":
    cli()
