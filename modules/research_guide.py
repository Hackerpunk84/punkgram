"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

In-tool research playbooks: how to proceed for OSINT investigations.
Shown from menu GUIDES and as short briefings before wizards.
"""
from __future__ import annotations

from rich.panel import Panel
from rich.table import Table
from rich import box

import i18n
import ui


# Playbook bodies: plain text, Rich markup allowed sparingly.
_PLAYBOOKS: dict[str, dict[str, dict[str, str]]] = {
    "overview": {
        "en": {
            "title": "How to investigate with PunkGram",
            "body": (
                "[bold]Goal[/bold]: build a case folder with [green]HIGH[/green] confidence "
                "operators, not a dump of weak leads.\n\n"
                "[bold]1.[/bold] Pick the right entry:\n"
                "  • You already have @ / invite / title / id → menu [cyan]1 Known target[/cyan]\n"
                "  • You only know a threat theme (fraud, ransomware…) → [cyan]2 Discover[/cyan]\n"
                "  • You already saved operators → [cyan]3 Monitor[/cyan]\n\n"
                "[bold]2.[/bold] Work the report top-down: ALTA / confirmed → watchlist → graph HTML.\n"
                "[bold]3.[/bold] Only then pivot (@ → Sherlock) and hunt reappearances.\n"
                "[bold]4.[/bold] Ignore BASSA confidence until verified.\n\n"
                "[dim]Tip: quote titles with spaces/parentheses, e.g. 'NoName057(16)'.[/dim]"
            ),
        },
        "it": {
            "title": "Come indagare con PunkGram",
            "body": (
                "[bold]Obiettivo[/bold]: costruire una cartella caso con operatori a confidenza "
                "[green]ALTA[/green], non un mucchio di piste deboli.\n\n"
                "[bold]1.[/bold] Scegli l’ingresso giusto:\n"
                "  • Hai già @ / invite / titolo / id → menu [cyan]1 Target noto[/cyan]\n"
                "  • Sai solo il tema (fraud, ransomware…) → [cyan]2 Scopri[/cyan]\n"
                "  • Hai già salvato operatori → [cyan]3 Monitora[/cyan]\n\n"
                "[bold]2.[/bold] Leggi il report dall’alto: ALTA / confermati → watchlist → grafo HTML.\n"
                "[bold]3.[/bold] Solo dopo: pivot (@ → Sherlock) e hunt ricomparse.\n"
                "[bold]4.[/bold] Ignora confidenza BASSA finché non la verifichi.\n\n"
                "[dim]Suggerimento: virgolette sui titoli con spazi/parentesi, es. 'NoName057(16)'.[/dim]"
            ),
        },
    },
    "known": {
        "en": {
            "title": "Playbook · Known target",
            "body": (
                "[bold]When[/bold]: you have a concrete seed (@channel, t.me/+invite, dialog title, id).\n\n"
                "[bold]Recommended sequence[/bold]\n"
                "  1. Menu [cyan]1[/cyan] — let the wizard run profile → members/intel/people → media → track → graph\n"
                "  2. Open [green]dossier.md[/green] + [green]*_graph.html[/green] in the case folder\n"
                "  3. Save only [green]HIGH / confirmed[/green] ids to watchlist (menu 3 → add)\n"
                "  4. Optional: Sherlock pivot on those @handles\n"
                "  5. Later: Monitor → hunt for reappearances on soft groups\n\n"
                "[bold]If members are hidden[/bold] (broadcast / NoName-style): the wizard already runs "
                "channel-intel + people-hunt. Read «aggregated identities» with confidence — not a full roster.\n\n"
                "[bold]If @resolve fails (FloodWait)[/bold]: retry with invite link or exact dialog title."
            ),
        },
        "it": {
            "title": "Playbook · Target noto",
            "body": (
                "[bold]Quando[/bold]: hai un seed concreto (@canale, t.me/+invite, titolo dialog, id).\n\n"
                "[bold]Sequenza consigliata[/bold]\n"
                "  1. Menu [cyan]1[/cyan] — il wizard fa profile → members/intel/people → media → track → grafo\n"
                "  2. Apri [green]dossier.md[/green] + [green]*_graph.html[/green] nella cartella caso\n"
                "  3. Salva in watchlist solo id [green]ALTA / confermati[/green] (menu 3 → add)\n"
                "  4. Opzionale: pivot Sherlock su quegli @\n"
                "  5. Dopo: Monitora → hunt ricomparse sui gruppi soft\n\n"
                "[bold]Se i membri sono nascosti[/bold] (broadcast / stile NoName): il wizard lancia già "
                "channel-intel + people-hunt. Leggi le «identità aggregate» con confidenza — non è l’elenco iscritti.\n\n"
                "[bold]Se @resolve fallisce (FloodWait)[/bold]: riprova con invite o titolo dialog esatto."
            ),
        },
    },
    "discover": {
        "en": {
            "title": "Playbook · Discover surface",
            "body": (
                "[bold]When[/bold]: you do not have a channel yet — only a threat theme.\n\n"
                "[bold]Recommended sequence[/bold]\n"
                "  1. Menu [cyan]2 Discover[/cyan] — choose a keyword pack (fraud, ransomware, …)\n"
                "  2. Review the case dossier: pick channels that look operational (not news mirrors)\n"
                "  3. Re-open interesting hits with menu [cyan]1[/cyan] for a deeper known-target case\n"
                "  4. Seed watchlist with HIGH operators from the chain\n"
                "  5. Menu [cyan]3[/cyan] hunt on soft megagroups\n\n"
                "[bold]Pack tips[/bold]: start narrow (fraud / access). Use [cyan]all[/cyan] only if you accept noise.\n"
                "Classic narcotics/terror keywords are often suppressed by Telegram search — packs already use surviving terms."
            ),
        },
        "it": {
            "title": "Playbook · Scopri superficie",
            "body": (
                "[bold]Quando[/bold]: non hai ancora un canale — solo un tema threat.\n\n"
                "[bold]Sequenza consigliata[/bold]\n"
                "  1. Menu [cyan]2 Scopri[/cyan] — scegli un pack keyword (fraud, ransomware, …)\n"
                "  2. Leggi il dossier caso: tieni i canali operativi (non i mirror di news)\n"
                "  3. Riapri i hit interessanti con menu [cyan]1[/cyan] per un caso target noto più profondo\n"
                "  4. Popola la watchlist con operatori ALTA dalla chain\n"
                "  5. Menu [cyan]3[/cyan] hunt sui megagroup soft\n\n"
                "[bold]Pack[/bold]: parti stretto (fraud / access). Usa [cyan]all[/cyan] solo se accetti rumore.\n"
                "Keyword narcotici/terror «classiche» spesso damo 0 hit — i pack usano termini che ancora surfaceano."
            ),
        },
    },
    "hidden": {
        "en": {
            "title": "Playbook · Hidden members / broadcast",
            "body": (
                "[bold]Problem[/bold]: GetParticipants fails — no classic member list.\n\n"
                "[bold]What PunkGram does[/bold]: aggregates identities from alternate API paths "
                "(admins, invite peek, mentions, forwards, reactions, linked discussion…).\n\n"
                "[bold]How to read[/bold]\n"
                "  • [green]HIGH[/green] = admin/creator or confirmed in channel → act first\n"
                "  • [yellow]MEDIUM[/yellow] = useful lead (mention / peek / forward / reaction)\n"
                "  • [dim]LOW[/dim] = weak brand search — verify before acting\n"
                "  • Sources explain [italic]how[/italic] we found them — not proof of staff role\n\n"
                "[bold]Next[/bold]: watchlist HIGH → Monitor hunt → optional Sherlock on @."
            ),
        },
        "it": {
            "title": "Playbook · Membri nascosti / broadcast",
            "body": (
                "[bold]Problema[/bold]: GetParticipants fallisce — niente member list classica.\n\n"
                "[bold]Cosa fa PunkGram[/bold]: aggrega identità da path API alternate "
                "(admin, peek invite, mention, forward, reaction, discussion collegata…).\n\n"
                "[bold]Come leggere[/bold]\n"
                "  • [green]ALTA[/green] = admin/creator o confermato nel canale → priorità\n"
                "  • [yellow]MEDIA[/yellow] = pista utile (mention / peek / forward / reaction)\n"
                "  • [dim]BASSA[/dim] = search brand debole — verifica prima di agire\n"
                "  • Le fonti dicono [italic]come[/italic] li abbiamo trovati — non che siano staff\n\n"
                "[bold]Dopo[/bold]: watchlist ALTA → Monitor hunt → Sherlock opzionale sugli @."
            ),
        },
    },
    "monitor": {
        "en": {
            "title": "Playbook · Monitor / re-find",
            "body": (
                "[bold]When[/bold]: you already have operator ids or @ worth tracking.\n\n"
                "[bold]In menu [cyan]3[/cyan][/bold]\n"
                "  [green]2[/green] Save an operator (@ or numeric id — prefer id if FloodWait)\n"
                "  [green]3[/green] Find them again (quick) — soft groups in your dialogs\n"
                "  [green]4[/green] Deep hunt — optional pack / extra megagroups\n"
                "  [green]1[/green] See who you're watching\n\n"
                "[bold]After HITs[/bold]: Profile the user; Track the channel; optional Sherlock pivot.\n"
                "[bold]Do not[/bold]: hammer deep hunt on huge packs — respect FloodWait."
            ),
        },
        "it": {
            "title": "Playbook · Monitor / rintraccio",
            "body": (
                "[bold]Quando[/bold]: hai già id o @ operatori da seguire.\n\n"
                "[bold]Nel menu [cyan]3[/cyan][/bold]\n"
                "  [green]2[/green] Salva un operatore (@ o id numerico — preferisci id se FloodWait)\n"
                "  [green]3[/green] Trovali di nuovo (rapido) — gruppi soft nei tuoi dialog\n"
                "  [green]4[/green] Caccia approfondita — pack opzionale / megagroup extra\n"
                "  [green]1[/green] Vedi chi stai seguendo\n\n"
                "[bold]Dopo gli HIT[/bold]: Profile sull’utente; Track sul canale; pivot Sherlock opzionale.\n"
                "[bold]Non[/bold]: martellare la caccia approfondita su pack enormi — rispetta FloodWait."
            ),
        },
    },
    "reports": {
        "en": {
            "title": "Playbook · Reading reports & graphs",
            "body": (
                "[bold]Terminal tables[/bold]: panel «How to read» + legend before people lists.\n"
                "[bold]dossier.md[/bold]: human summary — staff, humans by confidence, phones, GPS, pivots.\n"
                "[bold]*_graph.html[/bold]: channel↔people map — seed pinned at center; use Relayout if crowded.\n"
                "[bold]manifest.json[/bold]: case index (steps, counts, artifact paths).\n\n"
                "[bold]Order of work on a report[/bold]\n"
                "  1. HIGH + confirmed  2. watchlist  3. open graph  4. pivot @  5. monitor hunt\n"
                "Aggregated identities ≠ full member roster when the list is hidden."
            ),
        },
        "it": {
            "title": "Playbook · Leggere report e grafi",
            "body": (
                "[bold]Tabelle terminal[/bold]: pannello «Come leggere» + legenda prima delle liste persone.\n"
                "[bold]dossier.md[/bold]: sintesi umana — staff, umani per confidenza, telefoni, GPS, pivot.\n"
                "[bold]*_graph.html[/bold]: mappa canale↔persone — seed al centro; «Ridistribuisci» se ammucchiati.\n"
                "[bold]manifest.json[/bold]: indice caso (passi, conteggi, path artefatti).\n\n"
                "[bold]Ordine di lavoro sul report[/bold]\n"
                "  1. ALTA + confermati  2. watchlist  3. apri grafo  4. pivot @  5. monitor hunt\n"
                "Identità aggregate ≠ roster completo quando la lista è nascosta."
            ),
        },
    },
    "pivot": {
        "en": {
            "title": "Playbook · Sherlock pivot",
            "body": (
                "[bold]When[/bold]: you have Telegram @ worth checking on other platforms.\n\n"
                "[bold]Recommended sequence[/bold]\n"
                "  1. Finish people-hunt / known case first — collect HIGH @ only\n"
                "  2. Advanced → [cyan]PIVOT[/cyan] or accept the wizard offer after an investigation\n"
                "  3. Treat Sherlock hits as [yellow]leads[/yellow] — verify manually before acting\n"
                "  4. Save confirmed operators back to watchlist\n\n"
                "Needs [cyan]sherlock[/cyan] on PATH ([dim]pipx install sherlock-project[/dim])."
            ),
        },
        "it": {
            "title": "Playbook · Pivot Sherlock",
            "body": (
                "[bold]Quando[/bold]: hai @ Telegram da verificare su altre piattaforme.\n\n"
                "[bold]Sequenza consigliata[/bold]\n"
                "  1. Prima chiudi people-hunt / caso noto — tieni solo @ ALTA\n"
                "  2. Avanzati → [cyan]PIVOT[/cyan] oppure accetta l’offerta del wizard a fine indagine\n"
                "  3. Gli hit Sherlock sono [yellow]piste[/yellow] — verifica a mano prima di agire\n"
                "  4. Rimetti in watchlist gli operatori confermati\n\n"
                "Serve [cyan]sherlock[/cyan] nel PATH ([dim]pipx install sherlock-project[/dim])."
            ),
        },
    },
}

# Brief one-liners / short panels shown before wizards
_BRIEFS: dict[str, dict[str, str]] = {
    "known": {
        "en": (
            "[bold]Brief[/bold]: seed → automatic modules → case folder. "
            "Prioritize [green]HIGH[/green] people; save them to watchlist; open the HTML graph. "
            "Full guide: menu [cyan]6 GUIDES[/cyan]."
        ),
        "it": (
            "[bold]Brief[/bold]: seed → moduli automatici → cartella caso. "
            "Priorità alle persone [green]ALTA[/green]; salvale in watchlist; apri il grafo HTML. "
            "Guida completa: menu [cyan]6 GUIDE[/cyan]."
        ),
    },
    "discover": {
        "en": (
            "[bold]Brief[/bold]: keyword pack → chain → dossier. "
            "Keep operational channels, then deepen with menu 1. "
            "Full guide: menu [cyan]6 GUIDES[/cyan]."
        ),
        "it": (
            "[bold]Brief[/bold]: pack keyword → chain → dossier. "
            "Tieni i canali operativi, poi approfondisci con menu 1. "
            "Guida completa: menu [cyan]6 GUIDE[/cyan]."
        ),
    },
    "monitor": {
        "en": (
            "[bold]Brief[/bold]: [green]2[/green] Save → [green]3[/green] Find again → read HITs. "
            "Full guide: menu [cyan]6[/cyan]."
        ),
        "it": (
            "[bold]Brief[/bold]: [green]2[/green] Salva → [green]3[/green] Trova di nuovo → leggi gli HIT. "
            "Guida: menu [cyan]6[/cyan]."
        ),
    },
}

PLAYBOOK_ORDER = (
    "overview",
    "known",
    "discover",
    "hidden",
    "monitor",
    "reports",
    "pivot",
)


def _lang() -> str:
    lang = i18n.get_lang()
    return lang if lang in ("en", "it") else "en"


def playbook(key: str) -> tuple[str, str]:
    """Return (title, body) for key in current language."""
    block = _PLAYBOOKS.get(key) or _PLAYBOOKS["overview"]
    entry = block.get(_lang()) or block["en"]
    return entry["title"], entry["body"]


def print_playbook(key: str) -> None:
    title, body = playbook(key)
    ui.console.print(
        Panel(body, title=title, border_style="bright_cyan", box=box.ROUNDED, padding=(1, 2))
    )


def print_brief(kind: str) -> None:
    """Short panel before an investigation wizard."""
    text = (_BRIEFS.get(kind) or {}).get(_lang()) or (_BRIEFS.get(kind) or {}).get("en")
    if not text:
        return
    ui.console.print(
        Panel(text, title=i18n.t("guide_brief_title"), border_style="cyan", box=box.ROUNDED, padding=(0, 1))
    )


def print_playbooks_index() -> None:
    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        title=f"[bold cyan]{i18n.t('guide_index_title')}[/bold cyan]",
        expand=True,
        padding=(0, 1),
    )
    table.add_column("#", style="bold cyan", justify="right", width=3)
    table.add_column(i18n.t("guide_col_topic"), style="bold white", min_width=16)
    table.add_column(i18n.t("guide_col_when"), style="white", ratio=1, overflow="fold")
    for i, key in enumerate(PLAYBOOK_ORDER, 1):
        title, _ = playbook(key)
        table.add_row(str(i), title, i18n.t(f"guide_when_{key}"))
    table.add_row("0", i18n.t("menu_back"), "")
    ui.console.print(table)


def show_guides_interactive() -> None:
    """Menu loop for research guides."""
    while True:
        ui.section(i18n.t("guide_menu_title"), i18n.t("guide_menu_sub"))
        print_playbooks_index()
        choice = ui.prompt_choice(
            i18n.t("choose_option"),
            choices=[str(i) for i in range(0, len(PLAYBOOK_ORDER) + 1)],
            default="1",
            guide_text=f"[0-{len(PLAYBOOK_ORDER)}]",
        )
        if choice == "0":
            return
        idx = int(choice) - 1
        if 0 <= idx < len(PLAYBOOK_ORDER):
            print_playbook(PLAYBOOK_ORDER[idx])
            ui.blank(1)
            if not ui.prompt_yes_no(i18n.t("guide_another"), default=True):
                return
