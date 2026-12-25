# Glenz Boing (C64, PAL)

**The full seven-part demo is in [`cart/`](cart/):** an EasyFlash cartridge, [`cart/lunarjetman.crt`](cart/lunarjetman.crt).
Watch it on YouTube: [the whole demo](https://youtu.be/pmhn80Samck) or [the Short](https://youtube.com/shorts/jdr5yNKsbP4).
`video/` holds the scripts that captured it frame by frame from VICE.

[![C64 DEMO](video/thumbnail.png)](https://youtu.be/pmhn80Samck)

Below is the first version, a single file with the ball and the logo.

`boing-glenz.prg` - load and RUN on a PAL C64 or in VICE (`x64sc boing-glenz.prg`).

- **Glenz:** front and back facets of a 16x8 polygon sphere are drawn to two separate
  planes, which become the two bits of each multicolour pixel:
  `00` clear (black background shows through), `01` front, `10` back, `11` overlap.
  Rotation is precalculated (16 frames, `gen.py`), not computed on the C64.
- **Ball:** 16 multicolour sprites, moved and rotated every frame (50 Hz).
- **Shadow:** 16 more sprites, coloured black so they are invisible on the black background.
  Keep them enabled: the row change timing relies on 8 sprites per row.
- **Row changes:** all 8 pointers switch at once by changing `$d018`. When that falls on
  a badline the write must hit one exact cycle, hence the tuned delays in `boing.asm`.
- **Logo:** after 8 bounces the ball fades out and a LUNARJETMAN tech-tech fades in, then back again.
  Each of its 48 raster lines gets its own offset (0-39 pixels, two added sines): `$d018` picks one
  of 5 charsets holding the logo shifted by whole characters, `$d016` does the fine scroll.
  The logo is drawn by `logo()` in `gen.py`. `SHOW` and `FADE` in `boing.asm` set the timing.
- **Music:** Toccata in D minor (J. S. Bach, BWV 565), C64 version by Dwayne Bakewell (Morbid), 2000, from the
  High Voltage SID Collection (`music.sid`). The arrangement remains its author's copyright.
  Written for the 6581 SID chip: `x64sc -sidenginemodel 256 boing-glenz.prg`.
- NTSC machines have a different line length and are not supported.

Build: `./build.sh` (python3 with numpy and pillow, acme, optionally exomizer).
Colours are in the fade tables (`ballf`, `logo1`...) in `boing.asm`; speed and height are in `gen.py` / `XMIN`, `XMAX`.
