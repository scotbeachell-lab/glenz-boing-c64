# Lunarjetman demo, EasyFlash cartridge (C64, PAL)

    x64sc -sidenginemodel 256 -cartcrt lunarjetman.crt

- `core.asm`: resident code at `$0800`. Plays the music, fades and sequences the parts, and loads
  them from the cartridge with the music running.
- `ball.asm`: part 1, the glenz ball (see `../README.md`), shown once.
- `logo.asm`: part 2, a tech-tech that slides through the open side borders, for 10 seconds.
- `grid.asm`: part 3, a small ball in a room of bending grids, and stays. `grid/sim.py` simulates the
  ball and the membranes for a seamless 6.4 second loop. `pack.py` turns the changes between frames into
  6502 code that runs straight from the cartridge at 50 frames per second (about 0.5 MB).
- `pack.py`: assembles everything, makes the `.crt` and a `build/<part>.prg` for testing one part.

**Adding a part:** write `name.asm` with the entry points described in `core.asm`, and add it with
its data files to `PARTS` in `pack.py`. Set the time to show the part before it (`GSHOW` in `grid.asm`,
0 = forever). `$0700-$27ff` and `$ff00-$ffff` belong to the core and the music; `pack.py` checks this.

**Logo:** `logo/draw.py` draws the artwork in full colour, and the charset mode of
[c64gfxconvert](https://github.com/rogeralsing/c64gfxconvert) reduces it to four C64 colours. To redo it, run
`logo/serve.py <checkout> result.json`, open the page it names, then `logo/import.py result.json 0 logo/logo.png`.
