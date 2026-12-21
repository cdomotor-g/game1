# The organ's music: what is out there (21 Dec 2026)

Checked and tried on 21 Dec 2026 (see *What was checked* at the end). Nothing here is wired into the game. `data/music.json` takes a recording only if
the *recording* is public domain (Public Domain Mark or CC0), not just the tune.

"Fantasia in C minor" is taken to mean **BWV 537** (Fantasia and Fugue in C minor), the
best-known one. BWV 562 and the harpsichord BWV 906 share the name.

## Recordings

| Piece | Recording | Where | Licence as given | Size | Fits the rule? |
| --- | --- | --- | --- | --- | --- |
| BWV 565 | Albert Schweitzer, 1951, Gunsbach (Columbia ML 5040) | archive.org `BachOrganMusicVol.Iv` | Public Domain Mark (uploader) | ogg 5.0 MB, 10:28 | In Australia and the EU by age; **not** in the US. Mono, worn. |
| BWV 565 | Jeanne Demessieux, 1953, Victoria Hall Geneva (Decca LW 5095) | archive.org `01-jeanne-demessieux-bach-fantasia-fugue-bwv-537` (track 02) | none given | FLAC, 8:28 | Probably public domain by age outside the US; not marked. (Its "BWV 537" track is really BWV 542.) |
| BWV 565 | Helmut Walcha | IMSLP | "Public Domain, Non-PD US" | 9:29 | Same as Schweitzer. |
| BWV 565 | Unknown player, 2009 upload | archive.org `ToccataAndFugueInDMinor` | "publicdomain" | ogg 6.4 MB, 8:42 | Doubtful: looks like a CD copy. Reject. |
| BWV 565 | Karl Richter (Decca 1970) | archive.org `bach-toccata-and-fugue-in-d-minor` | marked PDM | | **Wrongly marked. Reject.** |
| BWV 565 | Dorothy Young Riess; James Kibbie | various | CC BY / CC BY-NC-ND | | No: not PDM or CC0. |
| BWV 537 | Evgeniy E. Moshkin, organ | IMSLP `PMLP111703-bwv537.mp3` | "Public Domain" | | **Best lead**: modern and marked public domain. File page needs checking in a browser. |
| BWV 537 | Helmut Walcha, 1963 (Archiv) | IMSLP | "Public Domain, Non-PD US" | | Outside the US only. |
| BWV 537 | Marie-Claire Alain; Rob Peters | IMSLP | Non-PD; CC BY-NC-SA | | No. |

## Note files

| Piece | File | Licence |
| --- | --- | --- |
| BWV 565 | Mutopia Project piece 1780, `ToccataFugue.mid` (with LilyPond source) | Public domain |
| BWV 537 | None found under a free licence | Typeset one from a public-domain score, or take the notes off the public-domain recording with a note-finding tool. |

## Fallback

Play the public-domain note file through a free pipe-organ synthesiser and record that: the
result is ours (CC0), lines up perfectly, but sounds less like a real cathedral.

## What was checked (21 Dec 2026)

**BWV 565, the real line-up test.** Recording: Schweitzer 1951, archive.org `BachOrganMusicVol.Iv`, `01_ToccataAndFugueInDMinor.ogg`
(4,998,330 bytes, 10:28; the item's licence is Public Domain Mark 1.0, set by the uploader). Notes: Mutopia piece 1780
`ToccataFugue.mid` (30,267 bytes, Public Domain, 3,651 notes, 9:38 at the file's tempo). `align.py` took 65 s. The note file runs
578 s and the recording 628 s (Schweitzer is about 8% slower overall). Coarse and fine passes agreed to a median 45 ms and a
90th percentile of 133 ms. There is no right answer for a real recording, so two checks of our own: the pitch colour the
recording has at each long note's own pitch, against the same notes shifted in time, is 2.48 times chance when lined up and 1.4
to 1.9 times chance shifted by 0.4 s or more (so the match is real), and the peak sits within about 0.1 s of the aligned time
(so it is good to a tenth of a second, no better is proven). The click file (`--check`) has to be heard by a person.
**Not proven to the 80 ms the pipes need.** Schweitzer's recording is mono, worn and reverberant, and its attacks are soft.

**BWV 537 lead (Moshkin, IMSLP `PMLP111703-bwv537.mp3`).** IMSLP's work page lists it as: performer Evgeniy E. Moshkin, organ;
publisher information "Evgeniy E. Moshkin, 2021"; uploader Nunkomm, 14 Jul 2021; copyright **"Public Domain"**; complete
performance. That is IMSLP's own word set by an uploader. It is not a Public Domain Mark or a CC0 dedication with a licence
link, which is what `data/music.json` asks for. The file itself could not be fetched: imslp.org puts a human check in front of
every file page and download from a script. No note file for BWV 537 exists under a free licence yet. So: **not usable until a
person fetches the file in a browser and either gets Moshkin's CC0 or PDM statement or accepts "Public Domain" from IMSLP.**

## What was made (music plan: real recording only where free everywhere, otherwise our own)

BWV 565's only real recording that is public domain by its own marking (Schweitzer) is public domain in Australia and the EU by age
but **not in the United States**, so it is not free everywhere and is not in the repository. Instead:

* `tools/organ/render.py` plays the Mutopia notes through our own organ synthesiser (nothing sampled) with a made stone room
  (4.5 s echo) and writes the recording. The synthesiser and the recording are ours: **CC0 1.0**, notes Public Domain (Mutopia).
* `docs/world/music/organ/toccata-fugue-d-minor-ours.ogg` (575.7 s, 8.8 MB Vorbis, 32 kHz stereo), the note list that goes with it
  `toccata-fugue-d-minor-notes.json` (in that recording's own seconds: it lines up exactly because it is rendered from them),
  and three previews, `preview-1-toccata-opening.ogg` (25 s), `preview-2-fugue.ogg` (25 s), `preview-3-ending.ogg` (30 s).
* No BWV 537 recording is made: there is no free note file for it, so there is nothing to render from.

## Eight more pieces (21 Dec 2026)

Made the same way as BWV 565: **our own renders**, because no real recording of any of them is free everywhere. Note files are Mutopia
Project, each piece page says "Copyright: Public Domain" (re-checked 21 Dec 2026); recordings, note lists and previews are CC0 1.0.

| Piece | Mutopia | Files used | Recording |
| --- | --- | --- | --- |
| Bach, Passacaglia and Fugue in C minor, BWV 582 | 741 | `bwv582.mid` | 741.6 s, 12.2 MB |
| Bach, Fantasia and Fugue in G minor, BWV 542 | 984 | `bwv542.mid` (fantasia) then `bwv542-a4-1.mid` (fugue), from the zip | 676.5 s, 10.6 MB |
| Buxtehude, Toccata BuxWV 155 | 2075 | `BuxWv155.mid` | 489.7 s, 7.2 MB |
| Muffat, Toccata prima | 303 | `GMT1.mid` | 187.7 s, 2.7 MB |
| Bach, Trio Sonata V in C, BWV 529 | 703 | `bwv529.mid`, `bwv529-a4-1.mid`, `bwv529-a4-2.mid` (movements 1 to 3), from the zip | 942.8 s, 15.2 MB |
| Bach, Trio Sonata IV in E minor, BWV 528 | 780 | `SonataIV.mid`, `SonataIV-1.mid`, `SonataIV-2.mid` (movements 1 to 3), from the zip | 581.4 s, 9.2 MB |
| Bach, chorale prelude BWV 622 | 1000 | `OMenschMut.mid` | 291.7 s, 4.1 MB |
| Bach, chorale prelude BWV 654 | 753 | `bwv654.mid` | 418.3 s, 5.8 MB |

Where a piece has several movements the page offers them as separate MIDI files in a zip; `render.py` joins them with 3 s of silence.
The big Bach files (582, 542's fugue, 654) carry extra copies of the lines an octave or two up or down (organ couplers written into the
MIDI); those copies were dropped so the notes are the written ones. Left out: Soler's two-organ concertos, because their only note
files are CC BY-SA.
