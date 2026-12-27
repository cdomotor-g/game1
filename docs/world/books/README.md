# Books you can read in the game

The library's picture books (`data/library.json`, `docs/js/library.js`; P-123, proposed; live in every new 3D game with the castle).

- `cyclops/01.webp` to `16.webp`: the pages of *Nobody: The Cave of the Cyclops*, drawn in ink with a faint colour on old
  parchment, **without their words** (880 x 1420). The words are data, set over the page by the reader, so they stay sharp,
  can be corrected, and can be read aloud by a screen reader.
- `cyclops/ink/01.webp` to `16.webp`: the same drawings and their faint colour with no paper under them, twice the size, for printing.
- `cyclops/print/`: the story on paper, for anybody to print: an A5 booklet to fold (4 sheets of A4, both sides) and big pages (one to a
  sheet), each on white or on the old parchment. `python3 tools/build-printbook.py` makes them from the data and `ink/`, words as real text;
  run it after any word or picture of a book changes (`tools/check-library.mjs` says when one is out of date).
- `fonts/`: Fondamento (Brian J. Bonislawsky, Astigmatic) for the hand, and Uncial Antiqua (same maker) for the red capitals. Both are
  under the SIL Open Font License 1.1 (`fonts/OFL.txt`).

`docs/world/book.html` opens a book on its own, with no game round it.
