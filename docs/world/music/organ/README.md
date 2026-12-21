# The cathedral organ's music (not wired into the game)

| File | What | Licence |
| --- | --- | --- |
| `toccata-fugue-d-minor-ours.ogg` | Toccata and Fugue in D minor (BWV 565), played by `tools/organ/render.py` from the Mutopia note file through our own organ synthesiser and a made 4.5 s stone room | CC0 1.0 (the recording and the synthesiser are ours; the notes are Public Domain) |
| `toccata-fugue-d-minor-notes.json` | every note of it, in the recording's own seconds | CC0 1.0 (from Public Domain notes) |
| `preview-1-toccata-opening.ogg`, `preview-2-fugue.ogg`, `preview-3-ending.ogg` | 25 to 30 second cuts of the recording | CC0 1.0 |

Notes source: Mutopia Project piece 1780, `ToccataFugue.mid` (Public Domain), https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1780

Why our own recording and not a real one: see `tools/organ/SOURCES.md`. It is not listed in `data/music.json` and nothing plays it yet.

## Eight more pieces (21 Dec 2026)

All played by `tools/organ/render.py` from a Mutopia note file (Public Domain on its piece page, checked 21 Dec 2026) through our own organ synthesiser and the same made 4.5 s stone room. Recording, note list and preview are CC0 1.0 (the notes they come from are Public Domain). None is in `data/music.json`; nothing plays them yet. The brief is `tools/organ/briefs/organ-eight-render-brief.md`.

| Recording | Note list | Preview | Piece | Notes source (Mutopia page) |
| --- | --- | --- | --- | --- |
| `passacaglia-fugue-c-minor-ours.ogg` | `passacaglia-fugue-c-minor-notes.json` | `previews/preview-passacaglia-fugue-c-minor.ogg` | Passacaglia and Fugue in C minor (BWV 582) | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=741 |
| `fantasia-fugue-g-minor-ours.ogg` | `fantasia-fugue-g-minor-notes.json` | `previews/preview-fantasia-fugue-g-minor.ogg` | Fantasia and Fugue in G minor (BWV 542) | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=984 |
| `buxtehude-toccata-ours.ogg` | `buxtehude-toccata-notes.json` | `previews/preview-buxtehude-toccata.ogg` | Buxtehude, Toccata (BuxWV 155) | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2075 |
| `muffat-toccata-prima-ours.ogg` | `muffat-toccata-prima-notes.json` | `previews/preview-muffat-toccata-prima.ogg` | Muffat, Toccata prima | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=303 |
| `trio-sonata-5-c-ours.ogg` | `trio-sonata-5-c-notes.json` | `previews/preview-trio-sonata-5-c.ogg` | Trio Sonata V in C (BWV 529), three movements, duet | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=703 |
| `trio-sonata-4-e-minor-ours.ogg` | `trio-sonata-4-e-minor-notes.json` | `previews/preview-trio-sonata-4-e-minor.ogg` | Trio Sonata IV in E minor (BWV 528), three movements, duet | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=780 |
| `chorale-prelude-bwv622-ours.ogg` | `chorale-prelude-bwv622-notes.json` | `previews/preview-chorale-prelude-bwv622.ogg` | Chorale prelude BWV 622 | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1000 |
| `chorale-prelude-bwv654-ours.ogg` | `chorale-prelude-bwv654-notes.json` | `previews/preview-chorale-prelude-bwv654.ogg` | Chorale prelude BWV 654 | https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=753 |

Note lists have a new field on every note, `organ`: `"great"` (west gallery) or `"transept"` (south transept). In the six solo pieces everything is `"great"`. In the two trio sonatas (duets) the right-hand line is `"great"` and the left hand and pedal are `"transept"`. `track` is 1 = right hand / upper manual, 2 = left hand / second manual, 3 = pedal. A note list with no `organ` field (the Toccata's) means all `"great"`. Pieces of several movements also carry `movements` (start and end second of each, with 3 s of silence between).
