"""Credits: @hackerpunk — PhD Curzi Fernando L. Professional terminal UI helpers for tg-osint."""

from __future__ import annotations

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

console = Console()

# --- Identity (base di test) -------------------------------------------------
TOOL_NAME = "PunkGram"
TOOL_SLUG = "punkgram"
TOOL_TAGLINE = "HackerPunk Telegram OSINT Toolkit"
TOOL_VERSION = "0.2.0-test"
TOOL_STAGE = "iterazione lab — people-hunt"
AUTHOR = "@hackerpunk — PhD Curzi Fernando L."
LAB = "HackerPunk Lab"

# Family / future brand variants under the Punk line
NAME_CANDIDATES = [
    ("PunkGram", "scelta attuale — brand HackerPunk + Telegram"),
    ("PunkSight", "variante 'visione/intel' sullo stesso brand"),
    ("PunkWire", "tono operator / wiretap metaforico"),
    ("PunkLens", "focus analisi/lente su chat e canali"),
    ("GramPunk", "inversione; meno naturale in CLI"),
]

LOGO_ASCII = r"""
██████╗ ██╗   ██╗███╗   ██╗██╗  ██╗ ██████╗ ██████╗  █████╗ ███╗   ███╗
██╔══██╗██║   ██║████╗  ██║██║ ██╔╝██╔════╝ ██╔══██╗██╔══██╗████╗ ████║
██████╔╝██║   ██║██╔██╗ ██║█████╔╝ ██║  ███╗██████╔╝███████║██╔████╔██║
██╔═══╝ ██║   ██║██║╚██╗██║██╔═██╗ ██║   ██║██╔══██╗██╔══██║██║╚██╔╝██║
██║     ╚██████╔╝██║ ╚████║██║  ██╗╚██████╔╝██║  ██║██║  ██║██║ ╚═╝ ██║
╚═╝      ╚═════╝ ╚═╝  ╚═══╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝
"""

PLACEHOLDERS = {
    "target": "@username  |  https://t.me/name  |  https://t.me/+INVITE  |  'Titolo canale'",
    "profile": "es. @username",
    "members": "es. @somepublicgroup",
    "messages": "es. @somepublicgroup",
    "media": "es. @somepublicgroup",
    "intel": "es. https://t.me/+INVITE  (canali broadcast)",
    "people": "es. https://t.me/+INVITE  |  'NoName057(16)'  (admin/user hunt)",
}


def banner():
    """Startup logo + identity + author credits."""
    console.print(Text(LOGO_ASCII, style="bold cyan"))

    meta = Table.grid(padding=(0, 2))
    meta.add_column(style="bold white")
    meta.add_column(style="cyan")
    meta.add_row("Tool", f"{TOOL_NAME}")
    meta.add_row("Version", f"v{TOOL_VERSION}  ({TOOL_STAGE})")
    meta.add_row("Tagline", TOOL_TAGLINE)
    meta.add_row("Author", AUTHOR)
    meta.add_row("Lab", LAB)
    meta.add_row("Mode", "Authorized OSINT / lab use only")

    console.print(
        Panel(
            meta,
            border_style="cyan",
            box=box.DOUBLE,
            title=f"[bold]{TOOL_NAME}[/bold]",
            subtitle="[dim]profile · members · messages · media · channel-intel · people-hunt[/dim]",
            subtitle_align="left",
        )
    )


def section(title: str, subtitle: str | None = None):
    text = f"[bold]{title}[/bold]"
    if subtitle:
        text += f"\n[dim]{subtitle}[/dim]"
    console.print(Panel(text, border_style="blue", box=box.ROUNDED))


def tip(msg: str):
    console.print(f"[dim]ℹ  {msg}[/dim]")


def ok(msg: str):
    console.print(f"[green]✔  {msg}[/green]")


def warn(msg: str):
    console.print(f"[yellow]⚠  {msg}[/yellow]")


def err(msg: str):
    console.print(f"[red]✖  {msg}[/red]")


def step(n: int, total: int, label: str):
    console.print(f"[cyan][{n}/{total}][/cyan] {label}")


def show_main_menu():
    """Simple numbered menu — primary UX."""
    table = Table(
        box=box.ROUNDED,
        show_header=True,
        border_style="cyan",
        title="MENU PRINCIPALE",
        title_style="bold cyan",
        expand=True,
    )
    table.add_column("#", style="bold cyan", width=4, justify="center")
    table.add_column("Modulo", style="bold white", width=16)
    table.add_column("Descrizione", style="white")

    table.add_row("1", "PROFILE", "Ricerca profilo user / bot / canale / gruppo")
    table.add_row("2", "MEMBERS", "Elenco membri + admin (poi offre channel-intel)")
    table.add_row("3", "MESSAGES", "Download / analisi messaggi")
    table.add_row("4", "MEDIA", "Download media + EXIF / GPS")
    table.add_row("5", "CHANNEL-INTEL", "Modulo avanzato (broadcast, pivot, linked chat)")
    table.add_row("6", "PEOPLE-HUNT", "Admin/user/bot via API alternate (broadcast/NoName)")
    table.add_row("7", "TEST CONNESSIONE", "Verifica login Telethon / sessione")
    table.add_row("8", "CREDITS", "Autore e note d'uso")
    table.add_row("9", "CONFIG .ENV", "Configura API_ID / API_HASH / PHONE / SESSION")
    table.add_row("0", "ESCI", "Chiudi il toolkit")
    console.print(table)

    console.print(
        Panel(
            "[bold]Come inserire il target[/bold]\n"
            f"  {PLACEHOLDERS['target']}\n\n"
            "[bold]Esempi[/bold]\n"
            "  [green]1[/green]  profile      →  @username\n"
            "  [green]2[/green]  members      →  @somepublicgroup   (max 5)\n"
            "  [green]3[/green]  messages     →  @somepublicgroup   (limit 5)\n"
            "  [green]4[/green]  media        →  @somepublicgroup   (limit 2)\n"
            "  [green]5[/green]  intel        →  https://t.me/+INVITE\n"
            "  [green]6[/green]  people-hunt  →  https://t.me/+INVITE  |  'NoName057(16)'\n\n"
            "[dim]Suggerimento: metti sempre le virgolette se ci sono spazi o parentesi.[/dim]",
            title="Segnaposto / esempi",
            border_style="green",
            box=box.ROUNDED,
        )
    )


def prompt_target(example: str | None = None) -> str:
    tip(f"Formati: {PLACEHOLDERS['target']}")
    if example:
        tip(f"Esempio: {example}")
    return click.prompt("Target", type=str).strip().strip('"').strip("'")


def show_env_status():
    """Show masked current .env configuration."""
    import config

    cfg = config.reload_config()
    table = Table(title=f"Config attuale — {cfg['env_path']}", box=box.ROUNDED, border_style="cyan")
    table.add_column("Chiave", style="bold cyan")
    table.add_column("Valore", style="white")
    table.add_row("API_ID", str(cfg["API_ID"] or "(non impostato)"))
    table.add_row("API_HASH", config.mask_secret(cfg["API_HASH"]))
    table.add_row("PHONE", cfg["PHONE"] or "(non impostato)")
    table.add_row("SESSION_NAME", cfg["SESSION_NAME"] or "(non impostato)")
    table.add_row(
        "Stato",
        "[green]OK — pronto[/green]" if cfg["configured"] else "[red]INCOMPLETO[/red]",
    )
    console.print(table)
    tip("API credentials: https://my.telegram.org/apps")


def configure_env_wizard() -> bool:
    """Interactive .env setup from the menu. Returns True if saved."""
    import config

    section(
        "CONFIG .ENV",
        "Imposta le credenziali Telegram senza editare il file a mano.\n"
        "Valori vuoti = mantieni quello già presente.",
    )
    show_env_status()

    current = config.read_env_file()
    tip("Lascia vuoto e premi INVIO per mantenere il valore corrente.")

    api_id = click.prompt(
        "API_ID",
        default=current.get("API_ID", ""),
        show_default=bool(current.get("API_ID")),
    ).strip()
    api_hash = click.prompt(
        "API_HASH",
        default=current.get("API_HASH", ""),
        show_default=False,
    ).strip()
    phone = click.prompt(
        "PHONE (es. +39333...)",
        default=current.get("PHONE", ""),
        show_default=bool(current.get("PHONE")),
    ).strip()
    session = click.prompt(
        "SESSION_NAME",
        default=current.get("SESSION_NAME", "hackers-arise-osint-session"),
        show_default=True,
    ).strip()

    if not api_id.isdigit():
        err("API_ID deve essere numerico.")
        return False
    if len(api_hash) < 16:
        err("API_HASH troppo corto / mancante.")
        return False
    if not phone.startswith("+") or len(phone) < 8:
        err("PHONE deve essere in formato internazionale, es. +393331234567")
        return False

    values = {
        **current,
        "API_ID": api_id,
        "API_HASH": api_hash,
        "PHONE": phone,
        "SESSION_NAME": session or "osint_session",
    }

    console.print(
        Panel(
            f"API_ID={api_id}\n"
            f"API_HASH={config.mask_secret(api_hash)}\n"
            f"PHONE={phone}\n"
            f"SESSION_NAME={values['SESSION_NAME']}\n"
            f"File → {config.ENV_PATH}",
            title="Conferma scrittura .env",
            border_style="yellow",
        )
    )
    if not prompt_yes_no("Salvare queste credenziali in .env?", default=True):
        tip("Configurazione annullata.")
        return False

    path = config.write_env_file(values)
    ok(f".env aggiornato → {path}")
    show_env_status()
    tip("Esegui [6] TEST CONNESSIONE per verificare il login.")
    return True


def prompt_yes_no(question: str, *, default: bool = False) -> bool:
    return click.confirm(question, default=default)


def prompt_int(label: str, default: int) -> int:
    return click.prompt(label, type=int, default=default, show_default=True)


def ask_join_if_needed(target: str) -> bool:
    if "t.me/+" in target or target.startswith("+"):
        return prompt_yes_no(
            "Target = invite privato. Entrare automaticamente (--join-invite)?",
            default=True,
        )
    return False


def maybe_save_json(data, default_out: str, output=None, force_save=False, no_save=False) -> bool:
    import utils

    section("Salvataggio report", f"Percorso proposto: {default_out}")
    if no_save:
        tip("JSON non salvato (--no-save).")
        return False

    path = output or default_out
    if force_save or output:
        utils.save_json(data, path)
        ok(f"JSON salvato → {path}")
        return True

    if prompt_yes_no(f"Salvare il report JSON in «{path}»?", default=False):
        utils.save_json(data, path)
        ok(f"JSON salvato → {path}")
        return True

    tip("JSON non salvato.")
    return False


async def offer_channel_intel(
    client,
    target: str,
    *,
    join_invite: bool = False,
    intel_limit: int = 200,
    linked_member_limit: int = 200,
    output=None,
    force_save: bool = False,
    no_save: bool = False,
    default_yes: bool = False,
    slug: str = "target",
):
    from modules.channel_intel import gather_channel_intel, display_channel_intel

    section(
        "CHANNEL-INTEL (opzionale)",
        "Cerca chat collegate, bot/pivot, firme e dialog correlati.\n"
        "Utile se la member list è nascosta (canali broadcast).",
    )
    tip(PLACEHOLDERS["intel"])

    if not prompt_yes_no("Avanzare la ricerca con channel-intel?", default=default_yes):
        tip("Channel-intel saltato.")
        return None

    step(1, 2, "Raccolta intel avanzata...")
    report = await gather_channel_intel(
        client,
        target,
        join_invite=join_invite,
        message_limit=intel_limit,
        linked_member_limit=linked_member_limit,
    )
    step(2, 2, "Report channel-intel")
    display_channel_intel(report)
    maybe_save_json(
        report,
        f"output/channel_intel_{slug}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )
    return report


async def offer_people_hunt(
    client,
    target: str,
    *,
    join_invite: bool = False,
    message_limit: int = 150,
    alphabet: bool = True,
    enrich: bool = True,
    output=None,
    force_save: bool = False,
    no_save: bool = False,
    default_yes: bool = False,
    slug: str = "target",
):
    from modules.people_hunt import gather_people_hunt, display_people_hunt

    section(
        "PEOPLE-HUNT (opzionale)",
        "Path API alternate: invite peek, admins/bots, alphabet search,\n"
        "contacts.Search, mentions, GetParticipant — tipico per broadcast tipo NoName.",
    )
    tip(PLACEHOLDERS["people"])

    if not prompt_yes_no("Lanciare people-hunt?", default=default_yes):
        tip("People-hunt saltato.")
        return None

    step(1, 2, "People-hunt suite...")
    report = await gather_people_hunt(
        client,
        target,
        join_invite=join_invite,
        message_limit=message_limit,
        alphabet=alphabet,
        enrich=enrich,
    )
    step(2, 2, "Report people-hunt")
    display_people_hunt(report)
    maybe_save_json(
        report,
        f"output/people_hunt_{slug}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )
    return report
