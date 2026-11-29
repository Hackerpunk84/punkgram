"""Credits: @hackerpunk — PhD Curzi Fernando L."""
import asyncio
import os
from datetime import datetime

import piexif
from PIL import Image
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from telethon import TelegramClient
from telethon.errors import FloodWaitError

console = Console()


def _dms_to_decimal(dms_tuple, ref: str) -> float | None:
    """Convert DMS GPS tuple to decimal degrees."""
    try:
        d = dms_tuple[0][0] / dms_tuple[0][1]
        m = dms_tuple[1][0] / dms_tuple[1][1]
        s = dms_tuple[2][0] / dms_tuple[2][1]
        decimal = d + (m / 60.0) + (s / 3600.0)
        return -round(decimal, 7) if ref in ("S", "W") else round(decimal, 7)
    except (ZeroDivisionError, IndexError, TypeError):
        return None


def extract_exif(image_path: str) -> dict:
    """Extract EXIF metadata from a JPEG. Returns GPS coords if present."""
    result = {"exif": "No EXIF data found", "dimensions": None, "gps": None, "maps_url": None}

    try:
        img = Image.open(image_path)
        result["dimensions"] = img.size
        img.close()
    except Exception:
        result["error"] = "Could not open image"
        return result

    try:
        exif_data = piexif.load(image_path)
    except Exception:
        return result

    if not exif_data or not any(exif_data.get(k) for k in ("0th", "Exif", "GPS")):
        return result

    summary = {}
    zeroth = exif_data.get("0th") or {}
    exif_ifd = exif_data.get("Exif") or {}
    gps_ifd = exif_data.get("GPS") or {}

    make = zeroth.get(piexif.ImageIFD.Make)
    model = zeroth.get(piexif.ImageIFD.Model)
    dt = zeroth.get(piexif.ImageIFD.DateTime) or exif_ifd.get(piexif.ExifIFD.DateTimeOriginal)
    if make:
        summary["make"] = make.decode(errors="ignore") if isinstance(make, bytes) else str(make)
    if model:
        summary["model"] = model.decode(errors="ignore") if isinstance(model, bytes) else str(model)
    if dt:
        summary["datetime"] = dt.decode(errors="ignore") if isinstance(dt, bytes) else str(dt)

    if gps_ifd:
        lat = gps_ifd.get(piexif.GPSIFD.GPSLatitude)
        lat_ref = gps_ifd.get(piexif.GPSIFD.GPSLatitudeRef, b"N")
        lon = gps_ifd.get(piexif.GPSIFD.GPSLongitude)
        lon_ref = gps_ifd.get(piexif.GPSIFD.GPSLongitudeRef, b"E")
        lat_ref_s = lat_ref.decode() if isinstance(lat_ref, bytes) else str(lat_ref)
        lon_ref_s = lon_ref.decode() if isinstance(lon_ref, bytes) else str(lon_ref)
        if lat and lon:
            lat_d = _dms_to_decimal(lat, lat_ref_s)
            lon_d = _dms_to_decimal(lon, lon_ref_s)
            if lat_d is not None and lon_d is not None:
                result["gps"] = {"lat": lat_d, "lon": lon_d}
                result["maps_url"] = f"https://maps.google.com/?q={lat_d},{lon_d}"
                summary["gps"] = result["gps"]
                summary["maps_url"] = result["maps_url"]

    result["exif"] = summary or "EXIF present (no parsed fields)"
    return result


async def download_media_from_messages(
    client: TelegramClient,
    messages: list[dict],
    entity,
    output_dir: str = "output/media",
    analyze_exif: bool = True,
) -> list[dict]:
    """Download media attachments from scraped messages and optionally parse EXIF/GPS."""
    os.makedirs(output_dir, exist_ok=True)
    results: list[dict] = []

    for item in messages:
        raw = item.get("_raw_msg")
        if raw is None:
            # reload by id if raw missing
            mid = item.get("message_id")
            if mid is None:
                continue
            try:
                raw = await client.get_messages(entity, ids=mid)
            except Exception:
                continue

        if not raw or not raw.media:
            continue

        try:
            path = await client.download_media(raw, file=output_dir)
        except FloodWaitError as e:
            console.print(f"[yellow] Rate limited. Waiting {e.seconds}s...[/yellow]")
            await asyncio.sleep(e.seconds)
            path = await client.download_media(raw, file=output_dir)
        except Exception as e:
            console.print(f"[red] Download failed msg {item.get('message_id')}: {e}[/red]")
            continue

        if not path:
            continue

        entry = {
            "message_id": item.get("message_id"),
            "date": item.get("date"),
            "path": path,
            "scraped_at": datetime.utcnow().isoformat() + "Z",
        }

        lower = str(path).lower()
        if analyze_exif and lower.endswith((".jpg", ".jpeg", ".tif", ".tiff", ".webp")):
            entry["exif_analysis"] = extract_exif(path)
            gps = (entry["exif_analysis"] or {}).get("maps_url")
            if gps:
                console.print(f"[cyan] GPS found in {path}: {gps}[/cyan]")

        results.append(entry)
        console.print(f"[green] Saved media → {path}[/green]")
        await asyncio.sleep(0.15)

    console.print(f"[green] Media download complete: {len(results)} files[/green]")
    return results


def display_media(target: str, results: list[dict], preview: int = 30):
    """Show a Rich report for downloaded media / EXIF analysis."""
    if not results:
        console.print("[yellow] Nessun media da mostrare.[/yellow]")
        return

    with_gps = sum(
        1
        for r in results
        if (r.get("exif_analysis") or {}).get("gps")
        or (r.get("exif_analysis") or {}).get("maps_url")
    )
    with_exif = sum(
        1
        for r in results
        if isinstance((r.get("exif_analysis") or {}).get("exif"), dict)
    )

    console.print(
        Panel(
            f"[bold cyan]Media Report: {target}[/bold cyan]\n"
            f"Files: [bold]{len(results)}[/bold]  ·  "
            f"EXIF parsed: {with_exif}  ·  "
            f"GPS: {with_gps}",
            border_style="blue",
        )
    )

    table = Table(
        title=f" Media (showing {min(preview, len(results))} of {len(results)})",
        box=box.ROUNDED,
        show_lines=False,
    )
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Msg ID", style="cyan", width=8)
    table.add_column("Date", style="dim", width=20)
    table.add_column("Path", style="green")
    table.add_column("EXIF / GPS", style="white")

    for i, r in enumerate(results[:preview], 1):
        exif = r.get("exif_analysis") or {}
        detail = "-"
        if exif.get("maps_url"):
            detail = f"GPS {exif['maps_url']}"
        elif isinstance(exif.get("exif"), dict):
            make = exif["exif"].get("make") or ""
            model = exif["exif"].get("model") or ""
            detail = (f"{make} {model}").strip() or "EXIF ok"
        elif exif.get("exif"):
            detail = str(exif.get("exif"))[:40]
        elif exif.get("error"):
            detail = exif["error"]

        table.add_row(
            str(i),
            str(r.get("message_id", "")),
            str(r.get("date") or "-")[:19],
            str(r.get("path") or "-"),
            detail,
        )

    console.print(table)
    if len(results) > preview:
        console.print(
            f"[dim]… altri {len(results) - preview} file non mostrati "
            f"(aumenta --preview o salva JSON per la lista completa).[/dim]"
        )
