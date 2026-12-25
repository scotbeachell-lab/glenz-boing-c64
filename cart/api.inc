; Shared by the core and all parts
CORE    = $0800         ; +0 cold start, +3 end of a part's raster chain
MUSIC   = $1000         ; +0 init, +3 play        ($1000-$27ff reserved)
PART    = $2800         ; +0 init, +3 frame, +6 exit, +9 time to show x 64 frames, 0 = forever
; Zero page: parts $02-$7f, core $e0-$ef, music $f8-$ff
; Also taken: $0700-$07ff load buffer, $fffa-$ffff vectors
level   = $e0           ; fade level for parts: 0 = full ... 5 = black
