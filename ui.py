"""Credits: @hackerpunk — PhD Curzi Fernando L. Professional terminal UI helpers for PunkGram."""

from __future__ import annotations

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

import i18n

console = Console()

# Interactive guide color (violet / magenta) — y/n, defaults, choose option, empty hints
GUIDE_FG = "bright_magenta"

# --- Identity ---------------------------------------------------------------
TOOL_NAME = "PunkGram"
TOOL_SLUG = "punkgram"
TOOL_TAGLINE = "HackerPunk Telegram OSINT Toolkit"
TOOL_VERSION = "0.3.0-test"
TOOL_STAGE = "cybercrime hunt + channel fingerprints"
AUTHOR = "@hackerpunk — PhD Curzi Fernando L."
LAB = "HackerPunk Lab"
BLOG_URL = "https://hackerpunk.it"
GITHUB_URL = "https://github.com/Hackerpunk84/punkgram"

NAME_CANDIDATES = [
    ("PunkGram", "current — HackerPunk + Telegram brand"),
    ("PunkSight", "vision/intel variant on the same brand"),
    ("PunkWire", "operator / wiretap metaphor"),
    ("PunkLens", "analysis/lens focus on chats"),
    ("GramPunk", "inverted; less natural in CLI"),
]

# Split so only PUNK is violet; GRAM stays cyan
LOGO_PUNK = [
    "██████╗ ██╗   ██╗███╗   ██╗██╗  ██╗",
    "██╔══██╗██║   ██║████╗  ██║██║ ██╔╝",
    "██████╔╝██║   ██║██╔██╗ ██║█████╔╝ ",
    "██╔═══╝ ██║   ██║██║╚██╗██║██╔═██╗ ",
    "██║     ╚██████╔╝██║ ╚████║██║  ██╗",
    "╚═╝      ╚═════╝ ╚═╝  ╚═══╝╚═╝  ╚═╝",
]
LOGO_GRAM = [
    " ██████╗ ██████╗  █████╗ ███╗   ███╗",
    "██╔════╝ ██╔══██╗██╔══██╗████╗ ████║",
    "██║  ███╗██████╔╝███████║██╔████╔██║",
    "██║   ██║██╔══██╗██╔══██║██║╚██╔╝██║",
    "╚██████╔╝██║  ██║██║  ██║██║ ╚═╝ ██║",
    " ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝",
]


def PLACEHOLDERS() -> dict[str, str]:
    """Language-aware placeholders (call each time, not a frozen dict)."""
    return i18n.placeholders()


def guide(text: str) -> str:
    """High-visibility magenta/violet guide for interactive prompts."""
    return click.style(text, fg=GUIDE_FG, bold=True)


def print_logo():
    """ASCII logo: PUNK in violet/magenta, GRAM in cyan."""
    for punk, gram in zip(LOGO_PUNK, LOGO_GRAM):
        console.print(
            Text.assemble(
                (punk, "bold bright_magenta"),
                (gram, "bold cyan"),
            )
        )


def banner():
    """Startup logo + identity + author credits."""
    print_logo()
    console.print()

    meta = Table.grid(padding=(0, 2))
    meta.add_column(style="bold white")
    meta.add_column(style="cyan")
    meta.add_row("Tool", f"{TOOL_NAME}")
    meta.add_row("Version", f"v{TOOL_VERSION}  ({TOOL_STAGE})")
    meta.add_row("Tagline", TOOL_TAGLINE)
    meta.add_row("Author", AUTHOR)
    meta.add_row("Lab", LAB)
    meta.add_row("Blog", BLOG_URL)
    meta.add_row("GitHub", GITHUB_URL)
    meta.add_row("Lang", i18n.get_lang().upper())
    meta.add_row("Mode", i18n.t("mode_lab"))

    console.print(
        Panel(
            meta,
            border_style="cyan",
            box=box.DOUBLE,
            title=Text.assemble(
                ("Punk", "bold bright_magenta"),
                ("Gram", "bold cyan"),
            ),
            subtitle="[dim]profile · members · messages · media · intel · people · cybercrime · track[/dim]",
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
    """Categorized menu — full descriptions, tight spacing (one page)."""
    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        title=f"[bold cyan]{i18n.t('menu_title')}[/bold cyan]",
        expand=True,
        pad_edge=True,
        padding=(0, 1),
        show_lines=False,
    )
    table.add_column("#", style="bold cyan", justify="right", width=3, no_wrap=True)
    table.add_column(i18n.t("col_module"), style="bold white", min_width=14, no_wrap=True)
    table.add_column(i18n.t("col_desc"), style="white", ratio=1, overflow="fold")

    def cat(key: str, tip_key: str) -> None:
        table.add_row(
            "",
            "",
            f"[bold magenta]── {i18n.t(key)} ──[/bold magenta]  [dim]{i18n.t(tip_key)}[/dim]",
        )

    def gap() -> None:
        table.add_row("", "", "[dim]········································[/dim]")

    cat("cat_lookup", "cat_lookup_tip")
    table.add_row("1", "PROFILE", i18n.t("menu_1"))
    table.add_row("2", "MEMBERS", i18n.t("menu_2"))
    table.add_row("3", "MESSAGES", i18n.t("menu_3"))
    table.add_row("4", "MEDIA", i18n.t("menu_4"))
    gap()
    cat("cat_intel", "cat_intel_tip")
    table.add_row("5", "CHANNEL-INTEL", i18n.t("menu_5"))
    table.add_row("6", "PEOPLE-HUNT", i18n.t("menu_6"))
    gap()
    cat("cat_discovery", "cat_discovery_tip")
    table.add_row("7", "CYBERCRIME", i18n.t("menu_7"))
    table.add_row("8", "TRACK", i18n.t("menu_8"))
    gap()
    cat("cat_system", "cat_system_tip")
    table.add_row("9", "TEST", i18n.t("menu_9"))
    table.add_row("10", "CREDITS", i18n.t("menu_10"))
    table.add_row("11", "CONFIG", i18n.t("menu_11"))
    table.add_row("12", "LANGUAGE", i18n.t("menu_12"))
    table.add_row("0", "EXIT", i18n.t("menu_0"))
    console.print(table)

    console.print(
        Panel(
            f"[bold]{i18n.t('howto_title')}:[/bold] @user | t.me/name | t.me/+INVITE | 'title'\n"
            f"[bold]{i18n.t('examples')}:[/bold]\n"
            f"  [green]•[/green] {i18n.t('workflow_known')}\n"
            f"  [green]•[/green] {i18n.t('workflow_hidden')}\n"
            f"  [green]•[/green] {i18n.t('workflow_hunt')}\n"
            f"  [yellow]•[/yellow] {i18n.t('hint_members')}\n"
            f"  [yellow]•[/yellow] {i18n.t('hint_track')}\n"
            f"[dim]{i18n.t('hint_quotes')}[/dim]",
            title=i18n.t("placeholders_title"),
            border_style="green",
            box=box.ROUNDED,
            padding=(0, 1),
        )
    )






def prompt_choice(
    label: str | None = None,
    *,
    choices: list[str],
    default: str = "1",
    guide_text: str | None = None,
) -> str:
    """Numbered/menu choice with magenta guide."""
    text = label or i18n.t("choose_option")
    g = guide(guide_text or i18n.t("guide_menu"))
    return click.prompt(
        f"\n{text} {g}",
        type=click.Choice(choices, case_sensitive=False),
        default=default,
        show_choices=False,
        show_default=False,
    )


def prompt_str(
    label: str,
    *,
    default: str | None = None,
    show_default: bool = False,
    empty_hint: str | None = None,
) -> str:
    """String prompt with optional magenta empty/default guide."""
    parts = [label]
    if empty_hint:
        parts.append(guide(empty_hint))
    elif default is not None and show_default:
        parts.append(guide(i18n.t("default_guide", val=default)))
    prompt_text = " ".join(parts)
    kwargs = {"type": str, "show_default": False}
    if default is not None:
        kwargs["default"] = default
    else:
        kwargs["default"] = ""
    return click.prompt(prompt_text, **kwargs).strip().strip('"').strip("'")


def prompt_target(example: str | None = None) -> str:
    tip(i18n.t("target_formats", fmt=PLACEHOLDERS()["target"]))
    if example:
        tip(i18n.t("target_example", ex=example))
    return prompt_str(i18n.t("target_label"), default="", empty_hint=guide("<required>"))


def prompt_yes_no(question: str, *, default: bool = False) -> bool:
    """Yes/no prompt with high-visibility [y/N] guide (magenta/violet)."""
    g = guide("[Y/n]" if default else "[y/N]")
    while True:
        raw = click.prompt(
            f"{question} {g}",
            default="",
            show_default=False,
            type=str,
        ).strip().lower()
        if raw == "":
            return default
        if raw in ("y", "yes", "s", "si", "sí"):
            return True
        if raw in ("n", "no"):
            return False
        console.print(click.style(i18n.t("type_yn"), fg="red", bold=True))


def prompt_int(label: str, default: int) -> int:
    g = guide(i18n.t("default_guide", val=default))
    return click.prompt(
        f"{label} {g}",
        type=int,
        default=default,
        show_default=False,
    )


def ask_join_if_needed(target: str) -> bool:
    if "t.me/+" in target or target.startswith("+"):
        return prompt_yes_no(i18n.t("join_invite"), default=True)
    return False


def show_env_status():
    """Show masked current .env configuration."""
    import config

    cfg = config.reload_config()
    table = Table(
        title=i18n.t("config_title", path=cfg["env_path"]),
        box=box.ROUNDED,
        border_style="cyan",
    )
    table.add_column(i18n.t("config_key"), style="bold cyan")
    table.add_column(i18n.t("config_value"), style="white")
    table.add_row("API_ID", str(cfg["API_ID"] or i18n.t("config_unset")))
    table.add_row("API_HASH", config.mask_secret(cfg["API_HASH"]))
    table.add_row("PHONE", cfg["PHONE"] or i18n.t("config_unset"))
    table.add_row("SESSION_NAME", cfg["SESSION_NAME"] or i18n.t("config_unset"))
    table.add_row("LANGUAGE", cfg.get("LANGUAGE") or "en")
    table.add_row(
        i18n.t("config_status"),
        f"[green]{i18n.t('config_ok')}[/green]"
        if cfg["configured"]
        else f"[red]{i18n.t('config_bad')}[/red]",
    )
    console.print(table)
    tip("API credentials: https://my.telegram.org/apps")


def configure_env_wizard() -> bool:
    """Interactive .env setup from the menu. Returns True if saved."""
    import config

    section("CONFIG .ENV", i18n.t("config_env_sub"))
    show_env_status()

    current = config.read_env_file()
    tip(i18n.t("config_keep_tip") + " " + guide(i18n.t("empty_keep")))

    api_id = prompt_str(
        "API_ID",
        default=current.get("API_ID", ""),
        show_default=bool(current.get("API_ID")),
        empty_hint=guide(i18n.t("empty_keep")) if current.get("API_ID") else None,
    )
    api_hash = prompt_str(
        "API_HASH",
        default=current.get("API_HASH", ""),
        empty_hint=guide(i18n.t("empty_keep")) if current.get("API_HASH") else None,
    )
    phone = prompt_str(
        i18n.t("phone_prompt"),
        default=current.get("PHONE", ""),
        show_default=bool(current.get("PHONE")),
        empty_hint=guide(i18n.t("empty_keep")) if current.get("PHONE") else None,
    )
    session = prompt_str(
        "SESSION_NAME",
        default=current.get("SESSION_NAME", "punkgram-session"),
        show_default=True,
    )
    lang = prompt_str(
        "LANGUAGE",
        default=current.get("LANGUAGE", config.LANGUAGE or "en"),
        show_default=True,
        empty_hint=guide("[en|it]"),
    ).lower()
    if lang not in ("en", "it"):
        lang = "en"

    if not api_id.isdigit():
        err(i18n.t("api_id_num"))
        return False
    if len(api_hash) < 16:
        err(i18n.t("api_hash_short"))
        return False
    if not phone.startswith("+") or len(phone) < 8:
        err(i18n.t("phone_fmt"))
        return False

    values = {
        **current,
        "API_ID": api_id,
        "API_HASH": api_hash,
        "PHONE": phone,
        "SESSION_NAME": session or "osint_session",
        "LANGUAGE": lang,
    }

    console.print(
        Panel(
            f"API_ID={api_id}\n"
            f"API_HASH={config.mask_secret(api_hash)}\n"
            f"PHONE={phone}\n"
            f"SESSION_NAME={values['SESSION_NAME']}\n"
            f"LANGUAGE={lang}\n"
            f"File → {config.ENV_PATH}",
            title=i18n.t("config_confirm"),
            border_style="yellow",
        )
    )
    if not prompt_yes_no(i18n.t("config_save"), default=True):
        tip(i18n.t("config_cancel"))
        return False

    path = config.write_env_file(values)
    ok(i18n.t("config_updated", path=path))
    show_env_status()
    tip(i18n.t("config_test_tip"))
    return True


def configure_language_wizard() -> str:
    """Switch UI language and persist to .env."""
    import config

    section(i18n.t("lang_title"), i18n.t("lang_sub"))
    tip(i18n.t("lang_current", lang=i18n.get_lang()))
    lang = prompt_str(
        i18n.t("lang_choose"),
        default=i18n.get_lang(),
        show_default=True,
        empty_hint=guide("[en|it]"),
    ).lower()
    if lang not in ("en", "it"):
        lang = "en"
    i18n.set_lang(lang)
    current = config.read_env_file()
    current["LANGUAGE"] = lang
    # Keep credentials if present
    if not current.get("SESSION_NAME"):
        current["SESSION_NAME"] = config.SESSION_NAME or "osint_session"
    config.write_env_file(current)
    ok(i18n.t("lang_saved", lang=lang))
    return lang


def maybe_save_json(data, default_out: str, output=None, force_save=False, no_save=False) -> bool:
    import utils

    section(i18n.t("save_report"), i18n.t("path_proposed", path=default_out))
    if no_save:
        tip(i18n.t("json_nosave"))
        return False

    path = output or default_out
    if force_save or output:
        utils.save_json(data, path)
        ok(i18n.t("json_saved", path=path))
        return True

    if prompt_yes_no(i18n.t("save_json", path=path), default=False):
        utils.save_json(data, path)
        ok(i18n.t("json_saved", path=path))
        return True

    tip(i18n.t("json_skipped"))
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

    section(i18n.t("offer_intel"), i18n.t("offer_intel_sub"))
    tip(PLACEHOLDERS()["intel"])

    if not prompt_yes_no(i18n.t("offer_intel_ask"), default=default_yes):
        tip(i18n.t("offer_intel_skip"))
        return None

    step(1, 2, "channel-intel…")
    report = await gather_channel_intel(
        client,
        target,
        join_invite=join_invite,
        message_limit=intel_limit,
        linked_member_limit=linked_member_limit,
    )
    step(2, 2, "channel-intel report")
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

    section(i18n.t("offer_people"), i18n.t("offer_people_sub"))
    tip(PLACEHOLDERS()["people"])

    if not prompt_yes_no(i18n.t("offer_people_ask"), default=default_yes):
        tip(i18n.t("offer_people_skip"))
        return None

    step(1, 2, "people-hunt…")
    report = await gather_people_hunt(
        client,
        target,
        join_invite=join_invite,
        message_limit=message_limit,
        alphabet=alphabet,
        enrich=enrich,
    )
    step(2, 2, "people-hunt report")
    display_people_hunt(report)
    maybe_save_json(
        report,
        f"output/people_hunt_{slug}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )
    return report
