#!/usr/bin/env python3
"""
PunkGram — HackerPunk Telegram OSINT Toolkit
============================================
Version : 0.2.0-test (people-hunt)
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
        help=f"Target — {ui.PLACEHOLDERS['target']}",
    )


def join_option():
    return click.option(
        "--join-invite",
        is_flag=True,
        default=False,
        help="Entra automaticamente in un link privato t.me/+INVITE",
    )


def save_options():
    def wrapper(fn):
        fn = click.option("--output", "-o", default=None, help="Salva JSON qui (salta il prompt)")(fn)
        fn = click.option("--save", "force_save", is_flag=True, default=False, help="Salva JSON senza chiedere")(fn)
        fn = click.option("--no-save", is_flag=True, default=False, help="Non salvare mai il JSON")(fn)
        return fn
    return wrapper


def resolve_target(target: str | None) -> str:
    if target:
        return target.strip()
    ui.section("Target", "Inserisci il soggetto da analizzare")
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
    """PunkGram v0.2.0-test — HackerPunk Telegram OSINT Toolkit.

    \b
    Avvio semplice:  python main.py
    (logo + menu numerato)

    Comandi diretti (opzionali):
      python main.py profile  -t @username
      python main.py members  -t @somepublicgroup --max-members 5
      python main.py messages -t @somepublicgroup --limit 5
      python main.py media    -t @somepublicgroup --limit 2
      python main.py channel-intel -t 'https://t.me/+INVITE'
      python main.py people-hunt   -t 'https://t.me/+INVITE'
      python main.py config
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
    """Wizard interattivo per configurare il file .env."""
    ui.banner()
    ui.configure_env_wizard()


async def _run_test_connection():
    ui.banner()
    ui.section("TEST CONNESSIONE", "Verifica sessione Telethon / account")
    await utils.init_db()

    async def work(client):
        me = await client.get_me()
        ui.ok(
            f"Connesso come: {me.first_name} "
            f"(@{me.username or '-'})  id={me.id}"
        )
        return me

    await _with_client(work)


@cli.command("menu")
def menu():
    """Menu numerato — interfaccia principale del toolkit."""
    import config

    # First-run / incomplete credentials → offer setup immediately
    cfg = config.reload_config()
    if not cfg["configured"]:
        ui.banner()
        ui.warn("Credenziali .env mancanti o incomplete.")
        ui.show_env_status()
        if ui.prompt_yes_no("Configurare ora .env dal wizard?", default=True):
            ui.configure_env_wizard()

    while True:
        ui.banner()
        cfg = config.reload_config()
        if cfg["configured"]:
            ui.tip(f".env OK — PHONE={cfg['PHONE']}  SESSION={cfg['SESSION_NAME']}")
        else:
            ui.warn(".env incompleto — usa [8] CONFIG .ENV prima dei moduli OSINT")
        ui.show_main_menu()

        choice = click.prompt(
            "\nScegli un numero",
            type=click.Choice(
                ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
                case_sensitive=False,
            ),
            default="1",
            show_choices=False,
        )

        if choice == "0":
            ui.ok("Arrivederci.")
            return

        if choice == "8":
            click.echo(CREDITS)
            click.pause(info="Premi INVIO per tornare al menu...")
            continue

        if choice == "9":
            ui.configure_env_wizard()
            click.pause(info="Premi INVIO per tornare al menu...")
            continue

        if choice == "7":
            try:
                asyncio.run(_run_test_connection())
            except Exception as e:
                ui.err(f"Test fallito: {e}")
            click.pause(info="Premi INVIO per tornare al menu...")
            continue

        # --- moduli che richiedono target ---
        examples = {
            "1": ui.PLACEHOLDERS["profile"],
            "2": ui.PLACEHOLDERS["members"],
            "3": ui.PLACEHOLDERS["messages"],
            "4": ui.PLACEHOLDERS["media"],
            "5": ui.PLACEHOLDERS["intel"],
            "6": ui.PLACEHOLDERS["people"],
        }
        titles = {
            "1": "PROFILE",
            "2": "MEMBERS",
            "3": "MESSAGES",
            "4": "MEDIA",
            "5": "CHANNEL-INTEL",
            "6": "PEOPLE-HUNT",
        }

        ui.section(titles[choice], "Inserisci il target da analizzare")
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
                max_members = ui.prompt_int("Max members da raccogliere", 5)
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
                limit = ui.prompt_int("Quanti messaggi scaricare", 5)
                keyword = click.prompt(
                    "Filtro keyword (vuoto = nessuno)",
                    default="",
                    show_default=False,
                ).strip() or None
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
                limit = ui.prompt_int("Quanti media scaricare", 2)
                output_dir = click.prompt(
                    "Cartella output media",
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
                limit = ui.prompt_int("Post da analizzare", 200)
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
                limit = ui.prompt_int("Post da scansionare per mention", 150)
                alphabet = ui.prompt_yes_no(
                    "Eseguire alphabet search (più lento, a-z0-9)?",
                    default=True,
                )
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
            ui.err(f"Errore: {e}")

        click.echo("")
        if not ui.prompt_yes_no("Tornare al menu principale?", default=True):
            ui.ok("Arrivederci.")
            return


# ---------------------------------------------------------------------------
# Async runners (shared by CLI flags + menu)
# ---------------------------------------------------------------------------

async def _with_client(coro_factory):
    """Start Telethon once, run work, always disconnect (avoids session locks)."""
    client = get_client()
    await start_client(client)
    try:
        return await coro_factory(client)
    finally:
        await client.disconnect()


async def _run_profile(target, join_invite, output, force_save, no_save, db):
    from modules.profile import lookup_target, display_profile

    ui.banner()
    ui.section("PROFILE", f"Target → {target}")
    ui.tip(ui.PLACEHOLDERS["profile"])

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
    ui.tip(ui.PLACEHOLDERS["members"])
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
    ui.tip(ui.PLACEHOLDERS["messages"])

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
    target, join_invite, limit, output_dir, no_exif, preview, output, force_save, no_save
):
    from modules.messages import scrape_messages
    from modules.media import download_media_from_messages, display_media
    from client import resolve_entity

    ui.banner()
    ui.section("MEDIA", f"Target → {target}  ·  limit={limit}")
    ui.tip(ui.PLACEHOLDERS["media"])

    await utils.init_db()

    async def work(client):
        ui.step(1, 3, "Resolve + scrape messaggi")
        entity = await resolve_entity(client, target, join_invite=join_invite)
        msgs = await scrape_messages(client, target, limit=limit, join_invite=join_invite)
        ui.step(2, 3, "Download media / EXIF")
        return await download_media_from_messages(
            client,
            msgs,
            entity,
            output_dir=output_dir,
            analyze_exif=not no_exif,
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
    ui.tip(ui.PLACEHOLDERS["intel"])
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
    ui.tip(ui.PLACEHOLDERS["people"])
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
@click.option("--limit", "-l", default=100, show_default=True)
@click.option("--output-dir", default="output/media", show_default=True)
@click.option("--no-exif", is_flag=True, default=False, help="Salta analisi EXIF/GPS")
@click.option("--preview", default=30, show_default=True)
@save_options()
def media(target, join_invite, limit, output_dir, no_exif, preview, output, force_save, no_save):
    """[4] Download media + EXIF/GPS."""
    target = resolve_target(target)
    asyncio.run(
        _run_media(
            target, join_invite, limit, output_dir, no_exif, preview, output, force_save, no_save
        )
    )


if __name__ == "__main__":
    cli()
