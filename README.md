# Glenz Boing (C64, PAL)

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
- **Music:** Tubular Bells (Mike Oldfield), C64 version by Øyvind Vevang (Eloquence), 1995, from the
  High Voltage SID Collection (`tubular_bells.sid`). Both remain their owners' copyright.
- NTSC machines have a different line length and are not supported.

Build: `./build.sh` (python3 with numpy and pillow, acme, optionally exomizer).
Colours are set at the top of `boing.asm`; speed and height are in `gen.py` / `XMIN`, `XMAX`.
