#!/usr/bin/env python3
"""Generate PunkGram modules explainer video (IT) → docs/video/punkgram-moduli.mp4"""

from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FRAMES = ROOT / "frames"
OUT = ROOT / "punkgram-moduli.mp4"

W, H = 1920, 1080
BG = (8, 12, 22)
CYAN = (0, 210, 230)
MAGENTA = (220, 80, 200)
WHITE = (235, 240, 245)
DIM = (140, 155, 175)
GREEN = (80, 210, 140)
ACCENT = (40, 55, 85)

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# (duration_sec, title, subtitle, bullets)
SLIDES: list[tuple[float, str, str, list[str]]] = [
    (
        5.0,
        "PunkGram",
        "HackerPunk Telegram OSINT Toolkit  ·  v0.3.0-test",
        [
            "Video esplicativo di tutti i moduli",
            "Avvio:  python punkgram.py",
            "Menu interattivo + comandi CLI diretti",
            "Lab OSINT autorizzato — HackerPunk Lab",
        ],
    ),
    (
        6.0,
        "Struttura del menu",
        "4 categorie operative",
        [
            "1 · LOOKUP & CONTENUTI  — target già noto",
            "2 · INTEL AVANZATA  — member list nascosta / broadcast",
            "3 · DISCOVERY & TRACKING  — caccia e fingerprint",
            "4 · SISTEMA  — sessione, config, lingua, exit",
        ],
    ),
    (
        7.0,
        "1  PROFILE",
        "LOOKUP — scheda completa dell'entità",
        [
            "Cosa fa: costruisce la card di user, bot, canale o gruppo",
            "Output: ID Telegram, @username, bio, foto, iscritti, flag verified/scam",
            "Quando: primo passo su qualsiasi target",
            "CLI:  python punkgram.py profile -t @username",
        ],
    ),
    (
        7.0,
        "2  MEMBERS",
        "LOOKUP — chi è dentro la chat",
        [
            "Cosa fa: elenca owner, admin e membri con ruoli e flag bot",
            "Limite: solo megagroup con lista visibile",
            "Broadcast chiusi: scrape saltato → usa PEOPLE-HUNT (6)",
            "CLI:  python punkgram.py members -t @gruppo --max-members 50",
        ],
    ),
    (
        7.0,
        "3  MESSAGES",
        "LOOKUP — post recenti",
        [
            "Cosa fa: scarica gli ultimi messaggi da canale/gruppo",
            "Filtri: keyword e date opzionali",
            "Mostra: views, forward, presenza media, anteprima testo",
            "CLI:  python punkgram.py messages -t @canale --limit 20",
        ],
    ),
    (
        7.0,
        "4  MEDIA",
        "LOOKUP — file e metadati",
        [
            "Cosa fa: scarica foto, video e documenti dai post",
            "Tenta EXIF/GPS (spesso rimossi da Telegram)",
            "Salva in: output/media/",
            "CLI:  python punkgram.py media -t @canale --limit 5",
        ],
    ),
    (
        8.0,
        "5  CHANNEL-INTEL",
        "INTEL — mappa dei pivot",
        [
            "Usalo quando: Members torna vuoto (broadcast/ristretti)",
            "Estrae: about, gruppo discussion collegato, bot e URL nei post",
            "Più: firme dei post e dialog correlati già in sessione",
            "CLI:  python punkgram.py channel-intel -t 'https://t.me/+INVITE'",
        ],
    ),
    (
        8.0,
        "6  PEOPLE-HUNT",
        "INTEL — persone senza member list",
        [
            "Usalo quando: canali tipo NoName (lista membri nascosta)",
            "API: invite peek, admin/bot, alphabet search, contacts.Search",
            "Più: @mention nei post e GetParticipant",
            "CLI:  python punkgram.py people-hunt -t 'https://t.me/+INVITE' --join-invite",
        ],
    ),
    (
        8.0,
        "7  CYBERCRIME",
        "DISCOVERY — caccia canali threat",
        [
            "Cosa fa: cerca canali/gruppi con pack di keyword curati",
            "Pack: ransomware, stealer, carding, DDoS, leak, hacktivism…",
            "Opzione: salva subito i fingerprint per TRACK",
            "CLI:  python punkgram.py cybercrime --pack hacktivism --save",
        ],
    ),
    (
        8.0,
        "8  TRACK",
        "DISCOVERY — fingerprint stile TGStat",
        [
            "Cosa fa: firma duratura (ID, titolo, hash about/contenuti, storico @)",
            "Usalo quando: canale rinominato o @username rimosso",
            "Azioni: add · list · resolve",
            "CLI:  python punkgram.py track add -t @canale",
            "CLI:  python punkgram.py track resolve -i CHANNEL_ID",
        ],
    ),
    (
        6.0,
        "9  TEST",
        "SISTEMA — controllo sessione",
        [
            "Connette Telethon e mostra l'account loggato",
            "Usalo dopo CONFIG o se i moduli falliscono per errori di sessione",
            "Menu: [9]  oppure  test_connection.py",
        ],
    ),
    (
        5.0,
        "10  CREDITS",
        "SISTEMA — info PunkGram",
        [
            "Autore: @hackerpunk2019 — PhD Curzi Fernando L.",
            "Lab: HackerPunk Lab",
            "Versione, note sul naming e crediti",
        ],
    ),
    (
        7.0,
        "11  CONFIG",
        "SISTEMA — wizard credenziali",
        [
            "Setup interattivo senza editare a mano il .env",
            "Campi: API_ID, API_HASH, PHONE, SESSION_NAME, LANGUAGE",
            "Credenziali da: my.telegram.org",
            "CLI:  python punkgram.py config",
        ],
    ),
    (
        5.0,
        "12  LANGUAGE",
        "SISTEMA — EN ↔ IT",
        [
            "Cambia lingua di menu e prompt",
            "La scelta resta salvata nel .env (LANGUAGE=en|it)",
            "Menu: [12]",
        ],
    ),
    (
        5.0,
        "0  EXIT",
        "SISTEMA — uscita pulita",
        [
            "Chiude PunkGram e rilascia il lock di sessione",
            "Evita conflitti sqlite «database is locked»",
        ],
    ),
    (
        9.0,
        "Flussi tipici",
        "Consigli operativi",
        [
            "Target noto → 1 Profile → 3 Messages → 4 Media",
            "Membri nascosti → 5 Channel-Intel → 6 People-Hunt → 8 Track",
            "Caccia canali → 7 Cybercrime (pack) → 8 Track add/resolve",
            "Virgolette sui titoli con spazi:  'NoName057(16)'",
            "Formati target: @user | t.me/name | t.me/+INVITE | 'titolo'",
        ],
    ),
    (
        5.0,
        "Fine",
        "PunkGram — HackerPunk Lab",
        [
            "Repo: github.com/hackerpunk2019/punkgram",
            "Avvio:  python punkgram.py",
            "Solo OSINT autorizzato / lab",
        ],
    ),
]


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [text]


def draw_slide(title: str, subtitle: str, bullets: list[str]) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # top accent bar
    d.rectangle([0, 0, W, 8], fill=CYAN)
    d.rectangle([0, H - 8, W, H], fill=MAGENTA)

    # left rail
    d.rectangle([0, 0, 14, H], fill=ACCENT)

    f_title = font(FONT_BOLD, 72)
    f_sub = font(FONT_REG, 34)
    f_body = font(FONT_REG, 36)
    f_brand = font(FONT_BOLD, 22)

    d.text((80, 48), "PUNKGRAM", fill=CYAN, font=f_brand)
    d.text((280, 52), "Telegram OSINT Toolkit", fill=DIM, font=font(FONT_REG, 22))

    y = 140
    for line in wrap(d, title, f_title, W - 160):
        d.text((80, y), line, fill=WHITE, font=f_title)
        y += 84

    y += 10
    d.text((80, y), subtitle, fill=MAGENTA, font=f_sub)
    y += 70
    d.line([(80, y), (W - 80, y)], fill=ACCENT, width=2)
    y += 40

    for b in bullets:
        # bullet marker
        d.ellipse([88, y + 12, 108, y + 32], fill=GREEN)
        for line in wrap(d, b, f_body, W - 220):
            d.text((130, y), line, fill=WHITE, font=f_body)
            y += 52
        y += 18

    d.text((80, H - 70), "HackerPunk Lab  ·  Authorized OSINT only", fill=DIM, font=font(FONT_REG, 24))
    return img


def main() -> None:
    FRAMES.mkdir(parents=True, exist_ok=True)
    for old in FRAMES.glob("*.png"):
        old.unlink()

    concat_lines: list[str] = []
    for i, (dur, title, subtitle, bullets) in enumerate(SLIDES, start=1):
        path = FRAMES / f"slide_{i:02d}.png"
        draw_slide(title, subtitle, bullets).save(path, "PNG")
        concat_lines.append(f"file '{path}'")
        concat_lines.append(f"duration {dur}")

    # last frame must be listed again for concat demuxer
    last = FRAMES / f"slide_{len(SLIDES):02d}.png"
    concat_lines.append(f"file '{last}'")

    list_path = FRAMES / "concat.txt"
    list_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_path),
        "-vf", "fps=30,format=yuv420p",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(OUT),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"OK → {OUT}  ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
