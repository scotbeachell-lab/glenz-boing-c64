# Lunarjetman demo, EasyFlash cartridge (C64, PAL)

    x64sc -sidenginemodel 256 -cartcrt lunarjetman.crt

- `core.asm`: resident code at `$0800`. Plays the music, fades and sequences the parts, and loads
  them from the cartridge with the music running.
- `ball.asm`: part 1, the glenz ball (see `../README.md`), shown once.
- `logo.asm`: part 2, a tech-tech that swings through the open side borders, and stays.
- `pack.py`: assembles everything, makes the `.crt` and a `build/<part>.prg` for testing one part.

**Adding a part:** write `name.asm` with the entry points described in `core.asm`, and add it with
its data files to `PARTS` in `pack.py`. Set the time to show the part before it (`LSHOW` for the logo,
0 = forever). `$0700-$27ff` and `$ff00-$ffff` belong to the core and the music; `pack.py` checks this.

**Logo:** `logo/draw.py` draws the artwork in full colour, and the charset mode of
[c64gfxconvert](https://github.com/rogeralsing/c64gfxconvert) reduces it to four C64 colours. To redo it, run
`logo/serve.py <checkout> result.json`, open the page it names, then `logo/import.py result.json 0 logo/logo.png`.
