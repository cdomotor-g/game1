# Looking at the 3D game with no browser

`page.cjs` runs the game's own 3D page (`docs/world/index.html`, its scripts unchanged) in Node, with a software
WebGL behind it, so a cloud session with no Chromium can still photograph the game. Pictures come out exactly as the
game draws them: its lights, its scale, its animation code. It is not a browser: the page's flat panels (bar, sheets,
cards) are not laid out, nothing makes a sound, and it says nothing about speed or a phone.

**Set up once, outside the repository** (three packages; nothing here is in the build or CI):

```bash
mkdir -p ~/shot && cd ~/shot && npm init -y && npm install gl jsdom @napi-rs/canvas
ln -s ~/shot/node_modules <the folder above the repository>/node_modules
```

That `gl` is WebGL 1. Browsers use WebGL 2, so for anything that differs between them (the plants' two-number pictures) install
`gl@10.0.0-rc.3` in a folder of its own and put `GL2=<that folder>/node_modules/gl` in front of a proof.

It needs a display: run everything under `xvfb-run -a` (without it the page gets no WebGL and draws nothing).

```bash
xvfb-run -a node tools/nobrowser/hero-proof.cjs corin-vale /tmp/corin    # a hero, 20 pictures, about two minutes
xvfb-run -a node tools/nobrowser/forms-proof.cjs athena /tmp/forms    # a hero with two forms: the change by day and night, in another player's view, kept on reload, and off by default
xvfb-run -a node tools/nobrowser/ground-proof.cjs /tmp/ground [views]    # the ground in the same 21 places: rain, snow, dusk, night, a phone (Q=ground=old the painted one, TIME=1 what each costs)
xvfb-run -a node tools/nobrowser/sail-proof.cjs /tmp/queen carrion-queen easy hand home   # sail one of the five ships (gullwing only out of easy mode), in easy mode, by the page's keys, home (leave the words off for a game of your own, the crew, out; `tall` is a phone's shape)
xvfb-run -a node tools/nobrowser/berth-proof.cjs istanbul,naples all 6 /tmp/berths   # every ship at her berth beside a building site: it fails if anything meets her hull (up to 5 places a run; it takes memory)
xvfb-run -a node tools/nobrowser/botany-proof.cjs /tmp/plants [film]     # the plant cards (P-119): find, name, use and plant, through the page's own keys
```

`hero-proof.cjs` starts a game as that hero and photographs the figure standing, close up, by day, dusk and night,
beside a plain worker and ranger in all three lights, jogging home and walking. It fails when the hero never wears their
model, stands the wrong height for their people, has their staff off the hand, when a model file's paint is not read the
way a browser reads it, or the page throws. **Look at every picture.**

For another subject, `require('./page.cjs')` and use `World.current`: `you {x,z,yaw,pitch,lift}` is the eye, `camera`,
`scene`, `sky('day'|'dusk'|'night')`, `skipDice()`. Call `pump(frames, ms)` to let the page run and `png(file)` to keep a frame.

**Colours here are now a browser's.** Until 25 Dec 2026 they were not, for anything painted by a model file (people, animals,
sculpted buildings, vehicles): this WebGL cannot turn sRGB paint into light by itself, three.js does it only for a kind of
picture it knows, and it did not know this one. So all of them came out about twice too bright, pale and misted over, while
the ground and everything drawn in the page looked right. Corin was called washed out on the strength of it. `page.cjs` now
converts every picture. If something ever looks pale **here** but not in the Blender preview, suspect the camera first: put a
model that has been in the game for months beside it, and see whether that one is pale too.
