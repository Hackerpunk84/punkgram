#!/usr/bin/env python3
"""
PunkGram — HackerPunk Telegram OSINT Toolkit
============================================
Version : 0.4.2-test (flood-safe · input-gate · local web UI)
Author  : @hackerpunk2019 — PhD Curzi Fernando L.
Lab     : HackerPunk Lab

Based on methodology from Hackers-Arise (Telegram OSINT toolkit article).
Authorized OSINT / lab use only.
"""

from __future__ import annotations

import asyncio
import re
from datetime import datetime
from pathlib import Path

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
    """Resolve CLI/menu target through the input gate — invalid → no search."""
    from modules.input_gate import InputRejected, require_target

    if target:
        try:
            return require_target(target)
        except InputRejected as e:
            ui.err(str(e))
            raise click.ClickException(i18n.t("input_abort_search")) from e

    ui.section(i18n.t("act_target"), i18n.t("insert_subject"))
    gated = ui.prompt_target_gated()
    if not gated:
        raise click.ClickException(i18n.t("input_abort_search"))
    return gated


def _safe_run_investigation(label: str, runner) -> bool:
    """Run an investigation callback; catch input/runtime errors without crash."""
    from modules.input_gate import InputRejected

    try:
        runner()
        return True
    except InputRejected as e:
        ui.err(i18n.t("input_blocked", detail=str(e)))
        return False
    except click.ClickException as e:
        ui.err(str(e))
        return False
    except KeyboardInterrupt:
        ui.warn(i18n.t("input_interrupted"))
        return False
    except Exception as e:
        ui.err(i18n.t("error", e=f"{type(e).__name__}: {e}"))
        ui.tip(i18n.t("input_recover_tip"))
        return False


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
    """PunkGram v0.4.2-test — HackerPunk Telegram OSINT Toolkit.

    \b
    Avvio semplice:  python punkgram.py
    (logo + menu numerato — pipeline strutturali)

    Comandi diretti (opzionali):
      python punkgram.py profile  -t @username
      python punkgram.py members  -t @somepublicgroup --max-members 5
      python punkgram.py messages -t @somepublicgroup --limit 5
      python punkgram.py media    -t @somepublicgroup --limit 2
      python punkgram.py channel-intel -t 'https://t.me/+INVITE'
      python punkgram.py people-hunt   -t 'https://t.me/+INVITE'
      python punkgram.py cybercrime --pack fraud --deep
      python punkgram.py chain -p fraud --pick 2
      python punkgram.py watchlist list
      python punkgram.py watchlist hunt --pack fraud
      python punkgram.py track add -t @canale
      python punkgram.py track resolve -i CHANNEL_ID
      python punkgram.py pivot -u username --save
      python punkgram.py config
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(menu)


@cli.command("credits")
def show_credits():
    """Mostra autore e note d'uso."""
    ui.banner()
    click.echo(CREDITS)


@cli.command("guides")
@click.option(
    "--topic",
    "-t",
    default=None,
    help="overview|known|discover|hidden|monitor|reports|pivot (default: interactive)",
)
def guides_cmd(topic):
    """Playbook: come procedere nelle ricerche OSINT."""
    from modules.research_guide import PLAYBOOK_ORDER, print_playbook, show_guides_interactive

    ui.banner()
    if topic:
        key = topic.strip().lower()
        if key not in PLAYBOOK_ORDER:
            ui.err(f"Topic sconosciuto. Usa: {', '.join(PLAYBOOK_ORDER)}")
            return
        print_playbook(key)
    else:
        show_guides_interactive()


@cli.command("config")
def config_cmd():
    """Interactive wizard to configure the .env file."""
    ui.banner()
    ui.configure_env_wizard()


@cli.command("session-reclaim")
@click.option(
    "--no-compact",
    is_flag=True,
    default=False,
    help="Skip VACUUM on canonical .session",
)
def session_reclaim_cmd(no_compact):
    """Delete run session clones, scrub orphans, VACUUM auth DB (disk/RAM reclaim)."""
    from client import reclaim_session_storage, session_storage_bytes

    ui.banner()
    ui.section(i18n.t("act_session_reclaim"), i18n.t("session_reclaim_sub"))
    stats = reclaim_session_storage(compact=not no_compact, verbose=False)
    usage = session_storage_bytes()
    ui.ok(
        i18n.t(
            "session_reclaim_ok",
            freed_kib=stats["freed_bytes"] / 1024,
            run=stats["run_removed"],
            orphans=stats["orphans_removed"],
            left=stats["run_files_left"],
        )
    )
    ui.info(
        i18n.t(
            "session_reclaim_usage",
            canon_kib=usage["canonical_bytes"] / 1024,
            run_kib=usage["run_bytes"] / 1024,
            files=usage["run_files"],
        )
    )


@cli.command("web")
@click.option("--host", default="127.0.0.1", show_default=True, help="Bind address (lab: localhost)")
@click.option("--port", default=8787, show_default=True, type=int)
@click.option("--debug", is_flag=True, default=False, help="Flask debug server")
def web_cmd(host, port, debug):
    """Local web UI (Flask) — dashboard, jobs, cases, session reclaim."""
    ui.banner()
    ui.section("WEB UI", f"http://{host}:{port}/")
    ui.tip("Solo lab locale. Input gate attivo sulle API /api/run/*.")
    from web.app import main as web_main

    web_main(host=host, port=port, debug=debug)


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


def _run_session_reclaim(*, verbose: bool = True) -> dict:
    """Manual / menu session disk+RAM reclaim (no Telegram connect required)."""
    from client import reclaim_session_storage, session_storage_bytes

    ui.banner()
    ui.section(i18n.t("act_session_reclaim"), i18n.t("session_reclaim_sub"))
    stats = reclaim_session_storage(compact=True, verbose=False)
    usage = session_storage_bytes()
    if verbose:
        ui.ok(
            i18n.t(
                "session_reclaim_ok",
                freed_kib=stats["freed_bytes"] / 1024,
                run=stats["run_removed"],
                orphans=stats["orphans_removed"],
                left=stats["run_files_left"],
            )
        )
        ui.info(
            i18n.t(
                "session_reclaim_usage",
                canon_kib=usage["canonical_bytes"] / 1024,
                run_kib=usage["run_bytes"] / 1024,
                files=usage["run_files"],
            )
        )
        compact = stats.get("canonical_compact") or {}
        if compact.get("ok"):
            ui.info(
                f"VACUUM canonical: {compact.get('before', 0) // 1024}→"
                f"{compact.get('after', 0) // 1024} KiB"
            )
        elif compact.get("reason"):
            ui.warn(f"VACUUM skipped: {compact['reason']}")
    return stats


async def _run_test_connection():
    from client import get_run_session_info, cleanup_orphan_run_sessions

    ui.banner()
    ui.section(i18n.t("act_test_conn"), i18n.t("test_conn_sub"))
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
    """Investigation-first menu — guided cases + advanced tools."""
    import config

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
            choices=["0", "1", "2", "3", "4", "5", "6", "9"],
            default="1",
            guide_text=i18n.t("guide_menu"),
        )

        if choice == "0":
            ui.ok(i18n.t("goodbye"))
            return

        if choice == "1":
            _menu_investigate_known()
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                ui.ok(i18n.t("goodbye"))
                return
            continue

        if choice == "2":
            _menu_investigate_discovery()
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                ui.ok(i18n.t("goodbye"))
                return
            continue

        if choice == "3":
            _menu_monitor_operators()
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                ui.ok(i18n.t("goodbye"))
                return
            continue

        if choice == "4":
            _menu_browse_cases()
            click.pause(info=i18n.t("press_enter"))
            continue

        if choice == "5":
            stay = _advanced_menu_loop()
            if stay is False:
                ui.ok(i18n.t("goodbye"))
                return
            continue

        if choice == "6":
            from modules.research_guide import show_guides_interactive

            show_guides_interactive()
            continue

        if choice == "9":
            stay = _system_menu_loop()
            if stay is False:
                ui.ok(i18n.t("goodbye"))
                return
            continue


def _menu_investigate_known():
    """Wizard: known channel/group/user → case folder."""
    from modules.research_guide import print_playbook

    ui.section(i18n.t("inv_known_title"), i18n.t("inv_known_sub"))
    print_playbook("known")
    target = ui.prompt_target_gated(
        example="@channel | t.me/+INVITE | 'NoName057(16)'"
    )
    if not target:
        return
    join_invite = ui.ask_join_if_needed(target)

    def _run():
        async def work(client):
            from modules.investigation import investigate_known_target

            await utils.init_db()
            return await investigate_known_target(
                client, target, join_invite=join_invite, message_limit=60, media_files=4
            )

        asyncio.run(_with_client(work))

    _safe_run_investigation("known", _run)


def _menu_investigate_discovery():
    """Wizard: pack → chain → case."""
    from modules.research_guide import print_playbook

    ui.section(i18n.t("inv_disc_title"), i18n.t("inv_disc_sub"))
    print_playbook("discover")
    from modules.cybercrime import print_packs_catalog

    print_packs_catalog()
    pack = ui.prompt_pack_gated(default="fraud")
    if not pack:
        return
    pick = ui.prompt_int_gated(
        i18n.t("chain_pick"), 2, minimum=1, maximum=10, field="pick"
    )
    if pick is None:
        return
    images_only = ui.prompt_yes_no(i18n.t("chain_images"), default=True)

    def _run():
        async def work(client):
            from modules.investigation import investigate_discovery

            await utils.init_db()
            return await investigate_discovery(
                client,
                pack=pack,
                pick=pick,
                deep=True,
                max_queries=6,
                images_only=images_only,
            )

        asyncio.run(_with_client(work))

    _safe_run_investigation("discover", _run)


def _monitor_show_submenu(count: int) -> None:
    """Numbered Monitor submenu — plain language, not list|add|hunt jargon."""
    from rich.table import Table
    from rich import box as rbox

    ui.tip(i18n.t("monitor_status", n=count))
    if count == 0:
        ui.warn(i18n.t("monitor_empty"))
    else:
        ui.tip(i18n.t("monitor_howto"))

    t = Table(
        box=rbox.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        title=f"[bold cyan]{i18n.t('act_monitor')}[/bold cyan]",
        expand=True,
        pad_edge=True,
        padding=(0, 1),
    )
    t.add_column("#", style="bold cyan", justify="right", width=3)
    t.add_column(i18n.t("monitor_action"), style="bold white", min_width=22)
    t.add_column(i18n.t("col_desc"), style="white", ratio=1, overflow="fold")
    rows = (
        ("1", "monitor_opt_1", "monitor_desc_1", count > 0),
        ("2", "monitor_opt_2", "monitor_desc_2", True),
        ("3", "monitor_opt_3", "monitor_desc_3", count > 0),
        ("4", "monitor_opt_4", "monitor_desc_4", count > 0),
        ("0", "monitor_opt_0", "menu_back", True),
    )
    for num, name_k, desc_k, enabled in rows:
        if enabled:
            style_num = (
                f"[bold bright_green]{num}[/bold bright_green]"
                if num in ("2", "3")
                else num
            )
            t.add_row(style_num, i18n.t(name_k), i18n.t(desc_k))
        else:
            t.add_row(
                f"[dim]{num}[/dim]",
                f"[dim]{i18n.t(name_k)}[/dim]",
                f"[dim]—[/dim]",
            )
    ui.console.print(t)


async def _monitor_count() -> int:
    from modules.watchlist import list_watchlist

    await utils.init_db()
    return len(await list_watchlist())


def _monitor_list() -> None:
    from modules.watchlist import display_watchlist, list_watchlist

    async def _wl():
        await utils.init_db()
        only_high = ui.prompt_yes_no(i18n.t("monitor_filter_high"), default=False)
        rows = await list_watchlist(
            min_confidence="medium" if only_high else "low"
        )
        if only_high:
            # medium filter still includes high/confirmed; tighten to high+confirmed
            rank = {"high": 0, "confirmed": 0, "medium": 1, "low": 2}
            rows = [r for r in rows if rank.get(r.get("confidence") or "low", 9) == 0]
        if not rows:
            ui.warn(i18n.t("monitor_empty"))
            return
        display_watchlist(rows)

    asyncio.run(_wl())


def _monitor_add_loop() -> bool:
    """Guided add — only @/id required. Returns True if at least one saved."""
    from modules.watchlist import (
        WatchResolveError,
        display_watchlist,
        list_watchlist,
        resolve_watch_person,
        upsert_watch_user,
    )

    saved_any = False
    while True:
        ui.tip(i18n.t("monitor_add_prompt"))
        target = ui.prompt_target_gated(example="@SomeOp | 217556109")
        if not target:
            return saved_any

        async def _add_one():
            await utils.init_db()

            async def work(client):
                try:
                    person = await resolve_watch_person(
                        client, target, confidence="high"
                    )
                except WatchResolveError as e:
                    ui.err(str(e))
                    return None
                via = person.pop("via", None)
                if via and str(via).startswith("local"):
                    ui.warn(
                        f"Resolved via {via} "
                        "(Telegram resolve skipped/blocked)"
                    )
                return await upsert_watch_user(
                    person,
                    source="menu_monitor",
                    labels=["operator"],
                    note=None,
                )

            return await _with_client(work)

        row = asyncio.run(_add_one())
        if row:
            saved_any = True
            ui.ok(
                i18n.t(
                    "monitor_add_ok",
                    id=row["user_id"],
                    user=row.get("username") or "-",
                )
            )
        if not ui.prompt_yes_no(i18n.t("monitor_add_another"), default=False):
            break
    if saved_any:
        async def _show():
            await utils.init_db()
            display_watchlist(await list_watchlist(min_confidence="high"))

        asyncio.run(_show())
    return saved_any


def _monitor_run_hunt(*, deep: bool = False) -> None:
    """Quick = dialogs only; deep = optional pack + extras + fingerprints."""
    if deep:
        ui.tip(i18n.t("monitor_hunt_deep_tip"))
        pack = (
            ui.prompt_str(
                i18n.t("monitor_hunt_pack"),
                default="",
                empty_hint=ui.guide(i18n.t("empty_none")),
            )
            or None
        )
        extra = ui.prompt_str(
            i18n.t("monitor_hunt_extra"),
            default="",
            empty_hint=ui.guide(i18n.t("empty_none")),
        )
        extras = [x.strip() for x in extra.split(",") if x.strip()]
        max_soft = ui.prompt_int(i18n.t("monitor_hunt_max"), 15)
        use_fp = True
        use_common = True
        min_conf = "medium"
        msg_limit = 60
    else:
        max_soft = 8
        ui.tip(i18n.t("monitor_hunt_quick_tip", n=max_soft))
        pack = None
        extras = []
        use_fp = False
        use_common = True
        min_conf = "high"
        msg_limit = 40

    asyncio.run(
        _run_watch_hunt(
            extra_targets=extras,
            pack=pack,
            max_soft=max_soft,
            message_limit=msg_limit,
            min_confidence=min_conf,
            use_common_chats=use_common,
            use_dialogs=True,
            use_fingerprints=use_fp,
            output=None,
            force_save=True,
            no_save=False,
        )
    )
    ui.ok(i18n.t("monitor_hunt_done"))
    if ui.prompt_yes_no(i18n.t("inv_offer_pivot"), default=False):
        asyncio.run(
            _run_pivot(
                tool="sherlock",
                source=None,
                usernames=[],
                json_paths=[],
                limit=3,
                min_confidence="medium",
                include_bots=False,
                concurrency=1,
                delay=1.0,
                timeout=60,
                nsfw=False,
                output=None,
                force_save=True,
                no_save=False,
                extract_only=False,
            )
        )


def _menu_monitor_operators():
    """Guided Monitor (menu 3): see list · save · find again."""
    from modules.research_guide import print_brief

    ui.section(i18n.t("act_monitor"), i18n.t("monitor_sub"))
    try:
        print_brief("monitor")
    except Exception:
        pass

    try:
        while True:
            count = asyncio.run(_monitor_count())
            _monitor_show_submenu(count)
            if count == 0:
                choice = ui.prompt_choice(
                    i18n.t("choose_option"),
                    choices=["0", "2"],
                    default="2",
                    guide_text="[0·2 · default 2]",
                )
            else:
                choice = ui.prompt_choice(
                    i18n.t("choose_option"),
                    choices=["0", "1", "2", "3", "4"],
                    default="3",
                    guide_text=i18n.t("monitor_guide"),
                )
            if choice == "0":
                return
            if choice == "1":
                if count == 0:
                    ui.warn(i18n.t("monitor_empty"))
                else:
                    _monitor_list()
            elif choice == "2":
                saved = _monitor_add_loop()
                if saved and ui.prompt_yes_no(
                    i18n.t("monitor_offer_hunt"), default=True
                ):
                    _monitor_run_hunt(deep=False)
            elif choice == "3":
                if count == 0:
                    ui.warn(i18n.t("monitor_empty"))
                    if ui.prompt_yes_no(
                        i18n.t("monitor_need_save_first"), default=True
                    ):
                        saved = _monitor_add_loop()
                        if saved:
                            _monitor_run_hunt(deep=False)
                else:
                    _monitor_run_hunt(deep=False)
            elif choice == "4":
                if count == 0:
                    ui.warn(i18n.t("monitor_empty"))
                else:
                    _monitor_run_hunt(deep=True)
            # Loop back to Monitor submenu until user picks 0
    except Exception as e:
        ui.err(i18n.t("error", e=e))


def _menu_browse_cases():
    from modules.investigation import display_cases, list_cases, show_case_detail

    rows = list_cases()
    display_cases(rows)
    if not rows:
        return
    idx = ui.prompt_int("#", 1)
    if 1 <= idx <= len(rows):
        show_case_detail(rows[idx - 1])


def _system_menu_loop() -> bool | None:
    """Returns False if user wants full exit, True/None to return to main."""
    while True:
        ui.banner()
        ui.show_system_menu()
        choice = ui.prompt_choice(
            i18n.t("choose_option"),
            choices=["0", "11", "12", "13", "14", "16"],
            default="0",
            guide_text="[0·11-14·16]",
        )
        if choice == "0":
            return True
        if choice == "14":
            click.echo(CREDITS)
            click.pause(info=i18n.t("press_enter"))
            continue
        if choice == "12":
            ui.configure_env_wizard()
            click.pause(info=i18n.t("press_enter"))
            continue
        if choice == "13":
            ui.configure_language_wizard()
            click.pause(info=i18n.t("press_enter"))
            continue
        if choice == "16":
            _run_session_reclaim(verbose=True)
            click.pause(info=i18n.t("press_enter"))
            continue
        if choice == "11":
            try:
                asyncio.run(_run_test_connection())
            except Exception as e:
                ui.err(i18n.t("test_fail", e=e))
            click.pause(info=i18n.t("press_enter"))
            continue


def _advanced_menu_loop() -> bool | None:
    """Raw modules submenu. Returns False to quit app, True to main menu."""

    while True:
        ui.banner()
        ui.show_advanced_menu()
        choice = ui.prompt_choice(
            i18n.t("choose_option"),
            choices=[
                "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
                "10", "15",
            ],
            default="6",
            guide_text=i18n.t("guide_advanced"),
        )
        if choice == "0":
            return True

        # --- 7 CYBERCRIME ---
        if choice == "7":
            from modules.cybercrime import KEYWORD_PACKS, print_packs_catalog

            ph = ui.PLACEHOLDERS()
            ui.section(i18n.t("act_cybercrime"), i18n.t("cyber_sub"))
            print_packs_catalog()
            ui.tip(ph["cybercrime"])
            ui.tip(i18n.t("cyber_packs", packs=", ".join(KEYWORD_PACKS.keys()) + ", all"))
            pack = ui.prompt_pack_gated(default="fraud")
            if not pack:
                continue
            extra = ui.prompt_str(
                i18n.t("cyber_extra"),
                default="",
                empty_hint=ui.guide(i18n.t("empty_none")),
            )
            extra_list = [x.strip() for x in extra.split(",") if x.strip()]
            max_q = ui.prompt_int_gated(
                i18n.t("cyber_max_q"), 8, minimum=1, maximum=40, field="max_queries"
            )
            if max_q is None:
                continue
            do_fp = ui.prompt_yes_no(i18n.t("cyber_fp"), default=True)
            do_deep = ui.prompt_yes_no(i18n.t("cyber_deep"), default=True)

            def _cyber():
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

            _safe_run_investigation("cybercrime", _cyber)
            click.echo("")
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                return True
            continue

        # --- 8 CHAIN ---
        if choice == "8":
            from modules.input_gate import validate_target

            ph = ui.PLACEHOLDERS()
            ui.section(i18n.t("act_chain"), i18n.t("chain_sub"))
            ui.tip(ph["chain"])
            pack = ui.prompt_pack_gated(default="fraud")
            if not pack:
                continue
            single_raw = ui.prompt_str(
                i18n.t("chain_target_opt"),
                default="",
                empty_hint=ui.guide(i18n.t("empty_none")),
            )
            single = None
            if single_raw:
                tr = validate_target(single_raw)
                if not tr.ok:
                    ui.err(tr.error or i18n.t("input_abort_search"))
                    continue
                single = str(tr.value)
            pick = (
                1
                if single
                else ui.prompt_int_gated(
                    i18n.t("chain_pick"), 2, minimum=1, maximum=10, field="pick"
                )
            )
            if pick is None:
                continue
            images_only = ui.prompt_yes_no(i18n.t("chain_images"), default=True)

            def _chain():
                from modules.investigation import new_case_dir

                case_dir = new_case_dir(single or pack, kind="chain")
                asyncio.run(
                    _run_osint_chain(
                        pack=pack,
                        max_queries=6,
                        deep=True,
                        pick=pick,
                        target=single,
                        message_limit=80,
                        max_members=200,
                        media_files=8,
                        images_only=images_only,
                        out_dir=str(case_dir),
                    )
                )

            _safe_run_investigation("chain", _chain)
            click.echo("")
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                return True
            continue

        # --- 9 WATCHLIST ---
        if choice == "9":
            ph = ui.PLACEHOLDERS()
            ui.section(i18n.t("act_watchlist"), i18n.t("watch_sub"))
            ui.tip(ph["watch"])
            action = ui.prompt_str(
                i18n.t("watch_action"),
                default="hunt",
                show_default=True,
                empty_hint=ui.guide("[list|add|hunt]"),
            ).lower()
            if action not in ("list", "add", "hunt"):
                action = "hunt"
            try:
                if action == "list":
                    from modules.watchlist import display_watchlist, list_watchlist

                    async def _wl():
                        await utils.init_db()
                        rows = await list_watchlist()
                        display_watchlist(rows)

                    asyncio.run(_wl())
                elif action == "add":
                    target = ui.prompt_target_gated(example="@BlgFat | 5489297224")
                    if not target:
                        continue
                    labels = ui.prompt_str(
                        i18n.t("watch_labels"),
                        default="operator",
                        show_default=True,
                    )
                    note = ui.prompt_str(
                        i18n.t("watch_note"),
                        default="",
                        empty_hint=ui.guide(i18n.t("empty_none")),
                    ) or None
                    from modules.input_gate import validate_confidence

                    conf_r = validate_confidence(
                        ui.prompt_str(
                            i18n.t("watch_confidence"),
                            default="high",
                            show_default=True,
                        )
                    )
                    if not conf_r.ok:
                        ui.err(conf_r.error or i18n.t("input_abort_search"))
                        continue
                    conf = str(conf_r.value)
                    label_list = [x.strip() for x in labels.split(",") if x.strip()]

                    async def _add():
                        from modules.watchlist import (
                            WatchResolveError,
                            display_watchlist,
                            list_watchlist,
                            resolve_watch_person,
                            upsert_watch_user,
                        )

                        await utils.init_db()

                        async def work(client):
                            try:
                                person = await resolve_watch_person(
                                    client, target, confidence=conf
                                )
                            except WatchResolveError as e:
                                ui.err(str(e))
                                return None
                            via = person.pop("via", None)
                            if via and str(via).startswith("local"):
                                ui.warn(
                                    f"Resolved via {via} "
                                    "(Telegram resolve skipped/blocked)"
                                )
                            return await upsert_watch_user(
                                person,
                                source="menu_add",
                                labels=label_list or ["operator"],
                                note=note,
                            )

                        row = await _with_client(work)
                        if row:
                            ui.ok(
                                f"Watchlist ← id={row['user_id']} "
                                f"@{row.get('username') or '-'}"
                            )
                            display_watchlist(await list_watchlist())

                    asyncio.run(_add())
                else:  # hunt
                    pack = ui.prompt_str(
                        i18n.t("watch_hunt_pack"),
                        default="fraud",
                        show_default=True,
                        empty_hint=ui.guide(i18n.t("empty_none")),
                    ) or None
                    extra = ui.prompt_str(
                        i18n.t("watch_hunt_targets"),
                        default="",
                        empty_hint=ui.guide(i18n.t("empty_none")),
                    )
                    extras = [x.strip() for x in extra.split(",") if x.strip()]
                    max_soft = ui.prompt_int(i18n.t("watch_max_soft"), 20)
                    asyncio.run(
                        _run_watch_hunt(
                            extra_targets=extras,
                            pack=pack,
                            max_soft=max_soft,
                            message_limit=80,
                            min_confidence="low",
                            use_common_chats=True,
                            use_dialogs=True,
                            use_fingerprints=True,
                            output=None,
                            force_save=False,
                            no_save=False,
                        )
                    )
            except Exception as e:
                ui.err(i18n.t("error", e=e))
            click.echo("")
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                return True
            continue

        # --- 10 TRACK ---
        if choice == "10":
            ph = ui.PLACEHOLDERS()
            ui.section(i18n.t("act_track"), i18n.t("track_sub"))
            ui.tip(ph["track"])
            action = ui.prompt_str(
                i18n.t("track_action"),
                default="list",
                show_default=True,
                empty_hint=ui.guide("[add|list|resolve|show|purge]"),
            ).lower()
            if action not in ("add", "list", "resolve", "show", "purge"):
                action = "list"
            try:
                if action == "list":
                    asyncio.run(_run_track_list(label=None))
                elif action == "purge":
                    asyncio.run(_run_track_purge())
                elif action == "add":
                    target = ui.prompt_target_gated(example=i18n.t("track_example"))
                    if not target:
                        continue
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
                return True
            continue

        # --- 15 PIVOT (Sherlock) ---
        if choice == "15":
            ph = ui.PLACEHOLDERS()
            ui.section(i18n.t("act_pivot_sherlock"), i18n.t("pivot_sub"))
            ui.tip(ph["pivot"])
            mode = ui.prompt_str(
                i18n.t("pivot_mode"),
                default="db",
                show_default=True,
                empty_hint=ui.guide("[db|user|json]"),
            ).lower()
            usernames_cli: list[str] = []
            json_paths: list[str] = []
            source = None
            if mode.startswith("u"):
                raw = ui.prompt_str(
                    i18n.t("pivot_usernames"),
                    default="",
                    empty_hint=ui.guide("user1,user2"),
                )
                usernames_cli = [x.strip() for x in raw.replace(";", ",").split(",") if x.strip()]
            elif mode.startswith("j"):
                jp = ui.prompt_str(
                    i18n.t("pivot_json"),
                    default="",
                    empty_hint=ui.guide("output/people_hunt_….json"),
                )
                if jp:
                    json_paths = [jp]
            else:
                source = ui.prompt_str(
                    i18n.t("pivot_source"),
                    default="",
                    empty_hint=ui.guide("@group (optional filter)"),
                ) or None
            limit = ui.prompt_int(i18n.t("pivot_limit"), 3)
            try:
                asyncio.run(
                    _run_pivot(
                        tool="sherlock",
                        source=source,
                        usernames=usernames_cli,
                        json_paths=json_paths,
                        limit=limit,
                        min_confidence="low",
                        include_bots=False,
                        concurrency=1,
                        delay=1.0,
                        timeout=60,
                        nsfw=False,
                        output=None,
                        force_save=True,
                        no_save=False,
                        extract_only=False,
                    )
                )
            except Exception as e:
                ui.err(i18n.t("error", e=e))
            click.echo("")
            if not ui.prompt_yes_no(i18n.t("return_menu"), default=True):
                return True
            continue

        # --- 1-6 modules that need a target ---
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
            "1": i18n.t("act_profile"),
            "2": i18n.t("act_members"),
            "3": i18n.t("act_messages"),
            "4": i18n.t("act_media"),
            "5": i18n.t("act_intel"),
            "6": i18n.t("act_people"),
        }

        ui.section(titles[choice], i18n.t("enter_target"))
        target = ui.prompt_target_gated(example=examples[choice])
        if not target:
            continue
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
            return True


# ---------------------------------------------------------------------------
# Async runners (shared by CLI flags + menu)
# ---------------------------------------------------------------------------

async def _with_client(coro_factory):
    """Start Telethon on isolated run-session; disconnect + reclaim disk/RAM."""
    from client import reclaim_session_storage

    client = get_client()
    try:
        await start_client(client)
        return await coro_factory(client)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
        # Sync auth → canonical, delete run clone + journals, VACUUM, gc
        try:
            reclaim_session_storage(compact=True, verbose=True)
        except Exception:
            pass


async def _run_profile(target, join_invite, output, force_save, no_save, db):
    from modules.profile import lookup_target, display_profile

    ui.banner()
    ui.section(i18n.t("act_profile"), f"Target → {target}")
    ui.tip(ui.PLACEHOLDERS()["profile"])

    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Lookup entità")
        return await lookup_target(client, target, join_invite=join_invite)

    data = await _with_client(work)
    if not data:
        ui.err("Nessun dato profilo.")
        return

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
    ui.section(i18n.t("act_members"), i18n.t("sec_members_sub"))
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
    ui.section(i18n.t("act_messages"), f"Target → {target}  ·  limit={limit}")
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
        i18n.t("act_media"),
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
    ui.section(i18n.t("act_intel"), i18n.t("sec_intel_sub"))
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
    display_channel_intel(report)
    ui.maybe_save_json(
        report,
        f"output/channel_intel_{safe_target_slug(target)}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
    )


async def _run_people_hunt(
    target,
    join_invite,
    limit,
    alphabet,
    enrich,
    output,
    force_save,
    no_save,
    advanced=True,
    peek_session=None,
    invite_link=None,
):
    from modules.people_hunt import gather_people_hunt, display_people_hunt, INVITE_PEEK_WARNING

    ui.banner()
    ui.section(i18n.t("act_people"), i18n.t("sec_people_sub"))
    ui.tip(ui.PLACEHOLDERS()["people"])
    ui.tip(f"Target → {target}")
    if advanced:
        ui.warn(INVITE_PEEK_WARNING)

    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "People-hunt suite" + (" + advanced" if advanced else ""))
        return await gather_people_hunt(
            client,
            target,
            join_invite=join_invite,
            message_limit=limit,
            alphabet=alphabet,
            enrich=enrich,
            advanced=advanced,
            peek_session=peek_session,
            invite_link=invite_link,
        )

    report = await _with_client(work)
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
    from modules.input_gate import require_int, require_pack

    pack = require_pack(pack)
    max_queries = require_int(max_queries, field="max_queries", minimum=1, maximum=40)

    ui.banner()
    ui.section(
        i18n.t("act_cybercrime"),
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
    ui.section(i18n.t("act_track_add"), f"Target → {target}")
    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Build fingerprint")
        fp = await build_fingerprint(
            client, target, join_invite=join_invite, labels=labels
        )
        await save_fingerprint(fp, source="track_add")
        return fp

    fp = await _with_client(work)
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
    ui.section(i18n.t("act_track_list"), "Fingerprint in SQLite")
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
    ui.section(i18n.t("act_track_purge"), "Rimuove FP spurii cybercrime→drugs")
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
    ui.section(i18n.t("act_track_resolve"), f"Ri-trova channel_id={channel_id}")
    await utils.init_db()

    async def work(client):
        ui.step(1, 2, "Re-resolve suite")
        return await resolve_tracked(client, channel_id)

    result = await _with_client(work)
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
@click.option(
    "--no-advanced",
    is_flag=True,
    default=False,
    help="Salta reactions / forwards / homonym+replies / peek avanzato",
)
@click.option(
    "--peek-session",
    default=None,
    help=(
        "Seconda sessione Telethon NON joinata al canale (per invite peek sample). "
        "In alternativa: esci dal canale su questo account prima del peek."
    ),
)
@click.option(
    "--invite-link",
    default=None,
    help="Link t.me/+HASH per invite peek (se -t è solo titolo/id)",
)
@save_options()
def people_hunt(
    target,
    join_invite,
    limit,
    no_alphabet,
    no_enrich,
    no_advanced,
    peek_session,
    invite_link,
    output,
    force_save,
    no_save,
):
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
            advanced=not no_advanced,
            peek_session=peek_session,
            invite_link=invite_link,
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


async def _run_osint_chain(
    pack,
    max_queries,
    deep,
    pick,
    target,
    message_limit,
    max_members,
    media_files,
    images_only,
    out_dir,
):
    from modules.osint_chain import run_osint_chain

    ui.banner()
    ui.section(i18n.t("sec_osint_chain"), i18n.t("sec_chain_zero"))
    ui.tip(
        "Phone hidden = atteso senza numero in rubrica. "
        "GPS solo se EXIF presente su foto (video/doc di solito no)."
    )
    await utils.init_db()

    async def work(client):
        return await run_osint_chain(
            client,
            pack=pack,
            max_queries=max_queries,
            deep=deep,
            pick=pick,
            target=target,
            message_limit=message_limit,
            max_members=max_members,
            media_files=media_files,
            images_only=images_only,
            out_dir=out_dir,
        )

    return await _with_client(work)


@cli.command("chain")
@click.option("--pack", "-p", default="fraud", show_default=True, help="Pack cybercrime di partenza")
@click.option("--max-queries", default=6, show_default=True)
@click.option("--deep/--no-deep", default=True, show_default=True, help="Deep discovery")
@click.option("--pick", default=2, show_default=True, help="Quanti target top (megagroup-first)")
@click.option("--target", "-t", default=None, help="Salta discovery: usa questo target")
@click.option("--message-limit", default=80, show_default=True)
@click.option("--max-members", default=200, show_default=True)
@click.option("--media-files", default=8, show_default=True)
@click.option(
    "--images-only/--all-media",
    default=True,
    show_default=True,
    help="Scarica solo foto/image/* per EXIF/GPS (default on)",
)
@click.option(
    "--out-dir",
    default=None,
    help="Cartella dossier (default: output/cases/chain_<stamp>/)",
)
def chain_cmd(
    pack,
    max_queries,
    deep,
    pick,
    target,
    message_limit,
    max_members,
    media_files,
    images_only,
    out_dir,
):
    """[8] Catena OSINT: discovery → members/people/intel → profile → media → dossier."""
    from modules.input_gate import InputRejected, require_int, require_pack, require_target

    try:
        pack = require_pack(pack)
        max_queries = require_int(max_queries, field="max_queries", minimum=1, maximum=40)
        pick = require_int(pick, field="pick", minimum=1, maximum=10)
        if target:
            target = require_target(target)
    except InputRejected as e:
        ui.err(str(e))
        raise click.ClickException(i18n.t("input_abort_search")) from e

    if not out_dir:
        from modules.investigation import new_case_dir

        out_dir = str(new_case_dir(target or pack, kind="chain"))
    asyncio.run(
        _run_osint_chain(
            pack=pack,
            max_queries=max_queries,
            deep=deep,
            pick=pick,
            target=target,
            message_limit=message_limit,
            max_members=max_members,
            media_files=media_files,
            images_only=images_only,
            out_dir=out_dir,
        )
    )


@cli.group(invoke_without_command=True)
@click.pass_context
@click.option(
    "--min-confidence",
    default="low",
    show_default=True,
    type=click.Choice(["low", "medium", "high"]),
    help="Filtra per confidence minima (list)",
)
def watchlist(ctx, min_confidence):
    """[9] Operator watchlist — list / add / hunt cross-canale.

    \b
      python punkgram.py watchlist
      python punkgram.py watchlist list
      python punkgram.py watchlist hunt --pack fraud
      python punkgram.py watchlist hunt -t @publicmegagroup
      python punkgram.py watchlist add -t @BlgFat --label operator
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(watchlist_list, min_confidence=min_confidence)


@watchlist.command("list")
@click.option(
    "--min-confidence",
    default="low",
    show_default=True,
    type=click.Choice(["low", "medium", "high"]),
)
def watchlist_list(min_confidence):
    """Mostra user id / @ da rintracciare."""

    async def _run():
        from modules.watchlist import display_watchlist, list_watchlist

        ui.banner()
        await utils.init_db()
        rows = await list_watchlist(min_confidence=min_confidence)
        display_watchlist(rows)

    asyncio.run(_run())


@watchlist.command("add")
@target_option()
@click.option("--label", "-L", multiple=True, default=["operator"], help="Label watch")
@click.option("--note", default=None, help="Nota operativa")
@click.option(
    "--confidence",
    default="high",
    show_default=True,
    type=click.Choice(["low", "medium", "high"]),
)
def watchlist_add(target, label, note, confidence):
    """Add @user / numeric id to the watchlist."""
    target = resolve_target(target)

    async def _run():
        from modules.watchlist import (
            WatchResolveError,
            display_watchlist,
            list_watchlist,
            resolve_watch_person,
            upsert_watch_user,
        )

        ui.banner()
        await utils.init_db()

        async def work(client):
            try:
                person = await resolve_watch_person(
                    client, target, confidence=confidence
                )
            except WatchResolveError as e:
                ui.err(str(e))
                return None
            via = person.pop("via", None)
            if via and str(via).startswith("local"):
                ui.warn(f"Resolved via {via} (Telegram resolve skipped/blocked)")
            return await upsert_watch_user(
                person,
                source="cli_add",
                labels=list(label) or ["operator"],
                note=note,
            )

        row = await _with_client(work)
        if not row:
            raise click.ClickException(i18n.t("input_abort_search"))
        ui.ok(
            f"Watchlist ← id={row['user_id']} "
            f"@{row.get('username') or '-'} reappeared={row.get('reappeared')}"
        )
        display_watchlist(await list_watchlist())

    asyncio.run(_run())


@watchlist.command("hunt")
@click.option(
    "--target",
    "-t",
    multiple=True,
    help=(
        "Extra soft CHANNEL da scansionare (ripetibile). "
        "Se passi un @user, viene auto-aggiunto alla watchlist e cacciato."
    ),
)
@click.option(
    "--pack",
    "-p",
    default=None,
    help="Pack cybercrime per discovery soft (es. fraud)",
)
@click.option("--max-soft", default=25, show_default=True, help="Max soft target da probe")
@click.option("--message-limit", default=80, show_default=True)
@click.option(
    "--min-confidence",
    default="low",
    show_default=True,
    type=click.Choice(["low", "medium", "high"]),
)
@click.option("--no-common", is_flag=True, default=False, help="Salta GetCommonChats")
@click.option("--no-dialogs", is_flag=True, default=False, help="Salta dialog soft")
@click.option("--no-fingerprints", is_flag=True, default=False, help="Salta fingerprint DB")
@save_options()
def watchlist_hunt(
    target,
    pack,
    max_soft,
    message_limit,
    min_confidence,
    no_common,
    no_dialogs,
    no_fingerprints,
    output,
    force_save,
    no_save,
):
    """Cerca watched id/@ in canali/gruppi meno protetti (common chats, megagroup, msg)."""
    asyncio.run(
        _run_watch_hunt(
            extra_targets=list(target),
            pack=pack,
            max_soft=max_soft,
            message_limit=message_limit,
            min_confidence=min_confidence,
            use_common_chats=not no_common,
            use_dialogs=not no_dialogs,
            use_fingerprints=not no_fingerprints,
            output=output,
            force_save=force_save,
            no_save=no_save,
        )
    )


async def _run_watch_hunt(
    *,
    extra_targets: list[str],
    pack: str | None,
    max_soft: int,
    message_limit: int,
    min_confidence: str,
    use_common_chats: bool,
    use_dialogs: bool,
    use_fingerprints: bool,
    output,
    force_save,
    no_save,
):
    from modules.watch_hunt import display_watch_hunt, hunt_watchlist

    ui.banner()
    ui.section(i18n.t("sec_watch_hunt"), i18n.t("monitor_sub"))
    await utils.init_db()

    async def work(client):
        return await hunt_watchlist(
            client,
            extra_targets=extra_targets or None,
            pack=pack,
            max_soft=max_soft,
            message_limit=message_limit,
            use_common_chats=use_common_chats,
            use_dialogs=use_dialogs,
            use_fingerprints=use_fingerprints,
            min_confidence=min_confidence,
            persist=True,
        )

    report = await _with_client(work)
    display_watch_hunt(report)
    ui.maybe_save_json(
        report,
        f"output/watch_hunt_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json",
        output=output,
        force_save=force_save,
        no_save=no_save,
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
    from modules.input_gate import InputRejected, require_int, require_pack

    try:
        pack = require_pack(pack)
        max_queries = require_int(
            max_queries, field="max_queries", minimum=1, maximum=40
        )
    except InputRejected as e:
        ui.err(str(e))
        raise click.ClickException(i18n.t("input_abort_search")) from e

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


@cli.command("pivot")
@click.option(
    "--tool",
    default="sherlock",
    show_default=True,
    type=click.Choice(["sherlock"], case_sensitive=False),
    help="External pivot tool (Sherlock default; extensible)",
)
@click.option(
    "--source",
    "-s",
    default=None,
    help="Filter DB usernames by group/target substring (e.g. @publicgroup)",
)
@click.option(
    "--username",
    "-u",
    "usernames",
    multiple=True,
    help="Username esplicito (ripetibile) — salta extract DB",
)
@click.option(
    "--from-json",
    "json_paths",
    multiple=True,
    help="JSON report PunkGram (people-hunt / dossier / chain)",
)
@click.option("--limit", "-l", default=10, show_default=True, help="Max usernames to pivot")
@click.option(
    "--min-confidence",
    default="low",
    show_default=True,
    type=click.Choice(["low", "medium", "high"], case_sensitive=False),
)
@click.option("--include-bots", is_flag=True, default=False, help="Includi @ bot")
@click.option("--concurrency", default=1, show_default=True, help="Sherlock paralleli")
@click.option("--delay", default=1.0, show_default=True, help="Pausa secondi tra run")
@click.option("--timeout", default=60, show_default=True, help="Timeout HTTP Sherlock (s)")
@click.option("--nsfw", is_flag=True, default=False, help="Includi siti NSFW Sherlock")
@click.option(
    "--extract-only",
    is_flag=True,
    default=False,
    help="Solo export usernames.txt (no Sherlock)",
)
@save_options()
def pivot_cmd(
    tool,
    source,
    usernames,
    json_paths,
    limit,
    min_confidence,
    include_bots,
    concurrency,
    delay,
    timeout,
    nsfw,
    extract_only,
    output,
    force_save,
    no_save,
):
    """[15] Pivot username → Sherlock (cross-platform enumeration)."""
    asyncio.run(
        _run_pivot(
            tool=tool,
            source=source,
            usernames=list(usernames),
            json_paths=list(json_paths),
            limit=limit,
            min_confidence=min_confidence,
            include_bots=include_bots,
            concurrency=concurrency,
            delay=delay,
            timeout=timeout,
            nsfw=nsfw,
            output=output,
            force_save=force_save,
            no_save=no_save,
            extract_only=extract_only,
        )
    )


async def _run_pivot(
    *,
    tool: str,
    source,
    usernames: list[str],
    json_paths: list[str],
    limit: int,
    min_confidence: str,
    include_bots: bool,
    concurrency: int,
    delay: float,
    timeout: int,
    nsfw: bool,
    output,
    force_save,
    no_save,
    extract_only: bool,
):
    from modules.sherlock_pivot import (
        display_pivot,
        export_pivot_csv,
        find_sherlock,
        run_sherlock_batch,
        summarise_pivot,
    )
    from modules.username_extractor import (
        display_extracted,
        export_usernames_txt,
        extract_usernames,
        normalize_username,
    )

    ui.banner()
    ui.section(i18n.t("act_pivot"), i18n.t("pivot_sub"))
    ui.tip(i18n.t("howto_pivot"))

    await utils.init_db()

    rows = []
    if usernames:
        for u in usernames:
            nu = normalize_username(u)
            if nu:
                rows.append(
                    {
                        "username": nu,
                        "confidence": "high",
                        "sources": ["cli"],
                        "source_count": 1,
                        "contexts": [],
                    }
                )
    else:
        ui.step(1, 3 if not extract_only else 2, "Extract usernames")
        rows = await extract_usernames(
            source_filter=source,
            min_confidence=min_confidence,
            limit=limit,
            include_bots=include_bots,
            # When pivoting a specific report, don't flood with whole watchlist
            include_watchlist=not bool(json_paths),
            json_paths=json_paths or None,
        )

    display_extracted(rows)
    if not rows:
        return

    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("output/pivot")
    out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = out_dir / f"usernames_{stamp}.txt"
    export_usernames_txt(rows, txt_path)
    ui.ok(i18n.t("pivot_usernames_saved", path=str(txt_path)))

    if extract_only:
        payload = {"scraped_at": datetime.utcnow().isoformat() + "Z", "usernames": rows}
        ui.maybe_save_json(
            payload,
            str(out_dir / f"usernames_{stamp}.json"),
            output=output,
            force_save=True if force_save or output else True,
            no_save=no_save,
        )
        return

    if tool.lower() != "sherlock":
        ui.err(f"Tool non supportato: {tool}")
        return

    if not find_sherlock():
        ui.err(i18n.t("pivot_sherlock_missing"))
        ui.tip("Install: pipx install sherlock-project   OR   pip install sherlock-project")
        return

    ui.step(2, 3, f"Sherlock × {len(rows)}")
    names = [r["username"] for r in rows]
    results = await run_sherlock_batch(
        names,
        concurrency=concurrency,
        delay=delay,
        timeout=timeout,
        nsfw=nsfw,
    )
    display_pivot(results)

    summary = summarise_pivot(results)
    report = {
        "scraped_at": datetime.utcnow().isoformat() + "Z",
        "tool": "sherlock",
        "source_filter": source,
        "usernames_extracted": rows,
        "results": results,
        "summary": summary,
    }
    default_json = str(out_dir / f"pivot_results_{stamp}.json")
    # Pivot results are the deliverable — save by default unless --no-save
    do_save = not no_save
    saved = False
    if do_save:
        saved = ui.maybe_save_json(
            report,
            default_json,
            output=output,
            force_save=True,
            no_save=False,
        )
        json_path = Path(output or default_json)
        csv_path = export_pivot_csv(summary, json_path.with_suffix(".csv"))
        ui.ok(i18n.t("pivot_csv_saved", path=str(csv_path)))
    elif force_save or output:
        saved = ui.maybe_save_json(
            report,
            default_json,
            output=output,
            force_save=force_save,
            no_save=no_save,
        )


@cli.group()
def track():
    """[10] Fingerprint canali + ri-resolve (stile TGStat)."""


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
