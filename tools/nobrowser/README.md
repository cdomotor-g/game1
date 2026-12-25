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

It needs a display: run everything under `xvfb-run -a` (without it the page gets no WebGL and draws nothing).

```bash
xvfb-run -a node tools/nobrowser/hero-proof.cjs corin-vale /tmp/corin    # a hero, 18 pictures, about a minute
```

`hero-proof.cjs` starts a game as that hero and photographs the figure standing, close up, by day, dusk and night,
beside a plain worker and ranger, jogging home and walking. It fails when the hero never wears their model, stands
the wrong height for their people, has their staff off the hand, or the page throws. **Look at every picture.**

For another subject, `require('./page.cjs')` and use `World.current`: `you {x,z,yaw,pitch,lift}` is the eye, `camera`,
`scene`, `sky('day'|'dusk'|'night')`, `skipDice()`. Call `pump(frames, ms)` to let the page run and `png(file)` to keep a frame.
