# PunkGram — Video demo

Registrazione **live** del toolkit su Telegram (non slide statiche).

## Target demo

`@Team1914_official` → gruppo pubblico `Team1914_official_Chat`

## Anteprima

![Demo PunkGram @Team1914_official](video/punkgram-team1914.gif)

## File

| File | Descrizione |
|------|-------------|
| [`video/punkgram-team1914.mp4`](video/punkgram-team1914.mp4) | Video MP4 (~64 s) |
| [`video/punkgram-team1914.gif`](video/punkgram-team1914.gif) | Anteprima animata (GitHub) |
| [`video/punkgram-team1914.cast`](video/punkgram-team1914.cast) | Asciinema cast (riproducibile) |
| [`video/demo_team1914.sh`](video/demo_team1914.sh) | Script per ri-registrare la demo |

### Riproduzione locale

```bash
xdg-open docs/video/punkgram-team1914.mp4

# oppure asciinema
asciinema play docs/video/punkgram-team1914.cast
```

### HTML embed (docs / sito)

```html
<video controls width="100%" poster="">
  <source src="video/punkgram-team1914.mp4" type="video/mp4">
  <a href="video/punkgram-team1914.mp4">Scarica il video demo</a>
</video>
```

## Moduli mostrati (in ordine)

1. **PROFILE** — scheda entità (ID, titolo, username, partecipanti)
2. **MEMBERS** — sample owner/admin/membri
3. **MESSAGES** — ultimi post
4. **MEDIA** — download file
5. **CHANNEL-INTEL** — pivot / linked / firme
6. **TRACK** — fingerprint + list vault

Avvio equivalente:

```bash
python punkgram.py profile       -t '@Team1914_official' --no-save
python punkgram.py members       -t '@Team1914_official' --max-members 15 --no-intel --no-save
python punkgram.py messages      -t '@Team1914_official' --limit 8 --no-save
python punkgram.py media         -t '@Team1914_official' --limit 2 --no-save
python punkgram.py channel-intel -t '@Team1914_official' --limit 30 --no-save
python punkgram.py track add     -t '@Team1914_official' -L demo --save
python punkgram.py track list
```

Vedi anche la [guida d’uso](USAGE.md).
