# The world's music

Thirteen recordings that the 3D world plays, picked by mood. Which tune belongs to
which mood, and when the game is in each mood, is `data/music.json`; the player is
`docs/js/music.js`. Hear every tune, with its credit, on the sound board
(`docs/world/sounds.html`).

**Every recording here is in the public domain**, as a recording and not just as a
piece of music. They are Musopen's 2012 recordings, which Musopen paid for and gave
to the public domain; the copy they are taken from is on the Internet Archive with a
Public Domain Mark: <https://archive.org/details/musopen-dvd-in-lossless-flac-format>.
Nobody has to be credited and nothing has to be paid, and each one is credited anyway,
in `music.json` and on the sound board.

Each file was converted from the archive's FLAC to Opus at 48 kbit/s in WebM (about
2 MB a tune, 30 MB in all), with the file's own tags removed. Nothing else was done to
the sound: the page brings every tune to one loudness from the `lufs` figure measured
for it with ffmpeg's `ebur128`.

| File | Piece | Composer |
| --- | --- | --- |
| grieg-morning | Morning Mood (Peer Gynt Suite No. 1) | Edvard Grieg |
| grieg-aase | The Death of Åse | Edvard Grieg |
| grieg-anitra | Anitra's Dance | Edvard Grieg |
| grieg-mountain-king | In the Hall of the Mountain King | Edvard Grieg |
| bach-goldberg-aria | Goldberg Variations: Aria | Johann Sebastian Bach |
| bach-goldberg-13 | Goldberg Variations: Variation 13 | Johann Sebastian Bach |
| mendelssohn-italian-1 | Symphony No. 4 "Italian", I | Felix Mendelssohn |
| mendelssohn-italian-2 | Symphony No. 4 "Italian", II | Felix Mendelssohn |
| mendelssohn-italian-4 | Symphony No. 4 "Italian", IV (Saltarello) | Felix Mendelssohn |
| brahms-2-3 | Symphony No. 2, III | Johannes Brahms |
| mozart-40-1 | Symphony No. 40 in G minor, I | Wolfgang Amadeus Mozart |
| borodin-steppes | In the Steppes of Central Asia | Alexander Borodin |
| mendelssohn-hebrides | The Hebrides (Fingal's Cave) | Felix Mendelssohn |

To add a tune: it must carry a Public Domain Mark or CC0 for the recording itself.
Put the file here as `<id>.webm`, give it an entry in `music.json tracks` (source link,
licence, length, measured `lufs`) and name it in a mood. `node tools/validate-data.mjs`
fails a file here that `music.json` does not account for, and `node tools/check-music.mjs`
checks the rest.
