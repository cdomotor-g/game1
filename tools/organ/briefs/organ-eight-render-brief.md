# Brief: render eight more organ pieces (21 Dec 2026)

In the game1 repo: render eight more organ pieces. One job, one session. Push to main. Do NOT add any piece to data/music.json: the user listens first.

Reuse anything already in C:\Users\camer\game1-organ (earlier notes and renders); librosa needs `pip install msvc-runtime` if used.

## The eight (user picked all, 21 Dec 2026)
Each is a Mutopia Project note file marked Public Domain on its piece page. Check that word again on each page; if it now says anything else (e.g. CC BY-SA), skip that piece and say so.

| # | Piece | Mutopia id | Mood | Shown in game as |
|---|---|---|---|---|
| 1 | Bach, Passacaglia and Fugue in C minor, BWV 582 | 741 | majestic | as titled |
| 2 | Bach, Fantasia and Fugue in G minor, BWV 542 | 984 | majestic | as titled |
| 3 | Buxtehude, Toccata, BuxWV 155 | 2075 | majestic, short | as titled |
| 4 | Muffat, Toccata prima | 303 | bright, short | as titled |
| 5 | Bach, Trio Sonata V in C, BWV 529 | 703 | duet | as titled |
| 6 | Bach, Trio Sonata IV in E minor, BWV 528 | 780 | duet, gentler | as titled |
| 7 | Bach, chorale prelude BWV 622 | 1000 | quiet | "Chorale prelude BWV 622" (number only) |
| 8 | Bach, chorale prelude BWV 654 | 753 | quiet | "Chorale prelude BWV 654" (number only) |

Piece pages: https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=<id>. Take the .mid it offers; keep downloads outside the repo (e.g. C:\Users\camer\game1-organ\notes\).

## How (exactly as the Toccata: docs/world/music/organ/README.md, tools/organ/README.md)
1. `python tools/organ/render.py NOTES.mid docs/world/music/organ/<slug>-ours.ogg` (default --rt60 4.5). Check by ear and printout that manuals and pedal land on the right tracks; if pedal and manuals share a track, split by pitch or channel and say how.
2. Write <slug>-notes.json beside it, every note in the recording's own seconds, same shape as toccata-fugue-d-minor-notes.json.
3. Duets (5, 6): mark each note's organ: right-hand line great (west), left hand and pedal transept (south). Others: all great for now. If the format lacks a field, add organ: "great" | "transept" and note it in the organ README.
4. One preview per piece, 25-30 s from its most telling stretch: docs/world/music/organ/previews/preview-<slug>.ogg.
5. Sizes like the Toccata's (Ogg, ~96-128 kbps). Report each file's length and size.
6. Update docs/world/music/organ/README.md (row per file, licence CC0 1.0, notes source = Mutopia page) and tools/organ/SOURCES.md (these eight are our own renders because no real recording is free everywhere; Soler's two-organ concertos left out because their only note files are CC BY-SA).

## Finish
- git pull --rebase origin main, then push to main (no PR); commit message ends with the usual co-author line.
- Report: commit id; per piece its length, size and anything that sounded wrong; anything skipped and why; the preview file paths.
