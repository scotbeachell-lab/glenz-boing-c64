# Lunarjetman demo, EasyFlash cartridge (C64, PAL)

    x64sc -sidenginemodel 256 +easyflashcrtwrite -cartcrt lunarjetman.crt

`+easyflashcrtwrite` stops VICE from saving over the `.crt` (it drops the name in the header) when it exits.

- `core.asm`: resident code at `$0800`. Plays the music, fades and sequences the parts, and loads
  them from the cartridge with the music running.
- `ball.asm`: part 1, the glenz ball (see `../README.md`), shown once.
- `logo.asm`: part 2, a tech-tech that slides through the open side borders, for 10 seconds.
- `grid.asm`: part 3, a small ball in a room of bending grids, until the scroller has passed. `grid/sim.py` simulates the
  ball and the membranes for a seamless 6.4 second loop. `pack.py` turns the changes between frames into
  6502 code that runs straight from the cartridge at 50 frames per second (about 0.5 MB).
  The blocks of the back wall are single character cells, and spell out `scroll.txt` in the letters of
  `font.py`. Edit the text and run `build.sh` to change it.
- `fli.asm`: part 4, a multicolour FLI picture of an elven valley, for 10 seconds. `fli/paint.py` paints
  `fli/valley.png` (own artwork), `fli/convert.py` turns it into FLI. The first 3 columns stay black, as in
  every FLI picture. It does not fade out, but cuts to part 5.
- `roto.asm`: part 5, a rotozoomer on the logo in four colour schemes, for 18 seconds. 40x50 chunky pixels in 16 colours at 50 frames
  per second, copied from the cartridge. `roto/render.py` calculates half a turn (224 frames, 14 banks);
  the other half is the same data backwards. Set `PICTURE` to `valley` there for the FLI picture instead.
- `trail.asm`: part 6, a ball racing over a coloured track, after the 1986 game Trailblazer, for 20 seconds. The C64
  recolours every raster line itself; only the sideways camera steps come from the cartridge. The track, the
  ball's run and the artwork are in `trail/design.py` (run it with a file name for a preview).
- `finale.asm`: part 7, greetings and credits over a 3D starfield, and stays. Edit `credits.txt` and run
  `build.sh` to change the text. `finale/build.py` makes the letters and the paths of the stars.
- `pack.py`: assembles everything, makes the `.crt` and a `build/<part>.prg` for testing one part.

**Music:** `TUNES` and `TUNE_OF` in `pack.py` say which part plays what. If the next part has another tune, the
core fades the current one out over 3 seconds, and starts the new one with that part. All parts
play Tribute to MON by Richard Rinn (Deek), 1991, from the High Voltage
SID Collection (`tunes/tribute_to_mon.sid`). It remains its author's
copyright. The Toccata from `../README.md` can be added back to `TUNES`.

**Adding a part:** write `name.asm` with the entry points described in `core.asm`, and add it with
its data files to `PARTS` and its tune to `TUNE_OF` in `pack.py`. Set the time to show the part before it (`ESHOW` in `finale.asm`,
0 = forever). `$0700-$27ff` and `$ff00-$ffff` belong to the core and the music; `pack.py` checks this.
60 of the 64 banks are in use. Parts and music are compressed (`lz.py`) and unpacked by the core while loading;
the streams of the grid room, rotozoomer and Trailblazer camera are not. Parts must leave `$80-$df` alone.

**Logo:** `logo/draw.py` draws the artwork in full colour, and the charset mode of
[c64gfxconvert](https://github.com/rogeralsing/c64gfxconvert) reduces it to four C64 colours. To redo it, run
`logo/serve.py <checkout> result.json`, open the page it names, then `logo/import.py result.json 0 logo/logo.png`.
