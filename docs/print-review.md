# Print + strength review

Made by `python tools/cad.py review [module]` from the STEP files (print orientation, bed = z 0). See cad/scripts/check_print.py for what each column means.

## camera

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| camera_rail | not scanned (2735 edges: gear/texture, check by eye) | 0 | 2 |
| camera_carriage | 31, 477, 65 at (-15, 0, 7) | 2 (d3.4, d3.4) | 1, 2118, 37.8 |
| camera_column | 45, 733, 103 at (14, -10, 22) | 0 | 2, 1982, 19.2 |
| head_block | 63, 501, 39 at (12, 6, 20) | 2 (d4.5, d4.5) | 4, 264, 7.5 |
| arca_clamp | 47, 388, 50 at (-19, 0, 7) | 3 (d4.5, d4.5, d4.5) | 3, 2557, 50.0 |
| arca_jaw | 4, 40, 11 at (4, 5, 6) | 1 (d4.5) | 1, 100, 9.9 |
| arca_plate_test | 0, 0 | 0 | 1, 1341, 37.2 |
| knob_m4 | 1, 23, 23 at (-4, -0, 6) | 0 | 1, 375, 25.1 |

- **camera_carriage** (print frame, mm): sharp 65 at (-15, 0, 7); 60 at (15, 0, 7); 24 at (0, -0, 15); 24 at (0, 24, 15); 24 at (12, 12, 15); 24 at (-12, 12, 15); 24 at (17, 12, 15); 24 at (0, -5, 15). holes d3.4 at (15, 12, 25); d3.4 at (-15, 12, 25). roofs 2118 mm2 span 37.8 at z 7.2.
- **camera_column** (print frame, mm): sharp 103 at (14, -10, 22); 103 at (14, 10, 22); 103 at (14, -10, 2); 103 at (14, 10, 2); 19 at (-38, -10, 12); 19 at (65, -10, 12); 19 at (65, 10, 12); 19 at (-38, 10, 12). roofs 1970 mm2 span 19.2 at z 21.6; 13 mm2 span 4.0 at z 6.0.
- **head_block** (print frame, mm): sharp 39 at (12, 6, 20); 39 at (-12, 6, 20); 39 at (12, 30, 20); 39 at (-12, 30, 20); 28 at (-8, 3, 20); 28 at (-0, 3, 20); 14 at (0, 33, 27); 14 at (-7, 33, 20). holes d4.5 at (-0, 33, 20); d4.5 at (-4, -24, 20). roofs 144 mm2 span 7.5 at z 6.0; 91 mm2 span 7.0 at z 13.0; 14 mm2 span 3.4 at z 22.1; 14 mm2 span 3.4 at z 22.1.
- **arca_clamp** (print frame, mm): sharp 50 at (-19, 0, 7); 28 at (0, 0, 21); 26 at (8, 0, 21); 25 at (18, 5, 14); 25 at (18, -5, 14); 14 at (-6, 0, 13); 10 at (6, 0, 14); 8 at (6, 4, 11). holes d4.5 at (4, 0, 38); d4.5 at (6, 0, 10); d4.5 at (-2, 0, 10). roofs 2261 mm2 span 50.0 at z 6.5; 268 mm2 span 12.3 at z 14.5; 27 mm2 span 3.6 at z 14.8.
- **arca_jaw** (print frame, mm): sharp 11 at (4, 5, 6); 11 at (4, -5, 6); 10 at (-1, 0, 7); 8 at (10, 0, 7). holes d4.5 at (-0, -0, 10). roofs 100 mm2 span 9.9 at z 6.5.
- **arca_plate_test** (print frame, mm): roofs 1341 mm2 span 37.2 at z 1.4.
- **knob_m4** (print frame, mm): sharp 23 at (-4, -0, 6). roofs 375 mm2 span 25.1 at z 0.3.

## coupon

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| coupon_plate | not scanned (2697 edges: gear/texture, check by eye) | 0 | 3 |
| coupon_gear15 | not scanned (1503 edges: gear/texture, check by eye) | 0 | 0 |
| coupon_gear20 | not scanned (2003 edges: gear/texture, check by eye) | 0 | 0 |
| coupon_bay_plug | 16, 129, 75 at (-12, -0, 5) | 0 | 3, 41, 5.5 |
| coupon_bay_test | 78, 972, 110 at (-18, 0, 1) | 0 | 9, 235, 8.2 |

- **coupon_bay_plug** (print frame, mm): sharp 75 at (-12, -0, 5); 5 at (-5, 11, 9); 5 at (-5, 11, 12); 5 at (-6, -10, 9); 5 at (-6, -10, 12); 3 at (12, -2, 9); 3 at (12, -2, 12); 3 at (-9, 11, 10). roofs 14 mm2 span 2.7 at z 9.0; 14 mm2 span 4.9 at z 9.0; 14 mm2 span 5.5 at z 9.0.
- **coupon_bay_test** (print frame, mm): sharp 110 at (-18, 0, 1); 110 at (22, 0, 1); 110 at (60, 0, 1); 76 at (-12, 0, 2); 76 at (27, 0, 2); 76 at (66, 0, 2); 8 at (-14, 4, 3); 8 at (-14, 4, 7). roofs 26 mm2 span 5.9 at z 6.8; 26 mm2 span 8.2 at z 6.8; 26 mm2 span 4.3 at z 6.8; 26 mm2 span 8.2 at z 6.8; 26 mm2 span 5.9 at z 6.8; 26 mm2 span 4.3 at z 6.8.

## cradle

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| cradle_spine | 17, 1407, 290 at (0, -9, 16) | 1 (d6.6) | 4, 5965, 15.0 |
| cradle_jaw | 15, 213, 43 at (-2, -5, 3) | 1 (d4.5) | 4, 662, 22.0 |
| cradle_jaw_spring | 39, 282, 28 at (22, -6, 6) | 1 (d4.5) | 6, 525, 8.5 |
| pol_clip | 11, 119, 27 at (-11, 7, 16) | 1 (d26.3) | 2, 66, 14.5 |
| pol_ring | 14, 194, 82 at (0, -13, 4) | 0 | 2, 397, 31.8 |
| pol_retainer | 1, 71, 71 at (0, 11, 5) | 0 | 1, 263, 29.0 |
| cradle_jaw_cased | 15, 239, 49 at (-2, -8, 3) | 1 (d4.5) | 4, 1022, 22.0 |
| cradle_jaw_spring_cased | 39, 310, 33 at (22, -6, 3) | 1 (d4.5) | 6, 586, 8.5 |
| pol_clip_cased | 7, 178, 28 at (-39, -6, 16) | 2 (d30.0, d26.3) | 2, 279, 24.5 |
| cradle_jaw_uni | 20, 284, 38 at (-2, -6, 8) | 3 (d4.5, d4.0, d4.0) | 4, 611, 17.0 |
| cradle_jaw_spring_uni | 41, 288, 17 at (16, -11, 11) | 1 (d4.5) | 8, 698, 8.5 |

- **cradle_spine** (print frame, mm): sharp 290 at (0, -9, 16); 290 at (0, -9, 24); 288 at (0, -5, 16); 288 at (0, -5, 24); 38 at (57, 7, 19); 38 at (86, 7, 19); 27 at (72, 2, 9); 27 at (72, 2, 31). holes d6.6 at (72, 7, 20). roofs 4041 mm2 span 15.0 at z 9.0; 1043 mm2 span 4.6 at z 23.8; 868 mm2 span 3.0 at z 22.3; 13 mm2 span 1.0 at z 9.6.
- **cradle_jaw** (print frame, mm): sharp 43 at (-2, -5, 3); 43 at (-2, 5, 3); 20 at (21, -2, 13); 20 at (21, 2, 13); 15 at (21, -2, 32); 15 at (21, 2, 32); 14 at (20, 0, 3); 14 at (14, 0, 7). holes d4.5 at (19, -0, 24). roofs 478 mm2 span 22.0 at z 3.3; 87 mm2 span 2.0 at z 0.8; 87 mm2 span 2.0 at z 0.3; 10 mm2 span 2.5 at z 3.3.
- **cradle_jaw_spring** (print frame, mm): sharp 28 at (22, -6, 6); 28 at (22, -6, 16); 14 at (22, -20, 11); 14 at (18, -14, 11); 10 at (17, -21, 13); 10 at (17, -21, 9); 9 at (-10, -21, 13); 9 at (-10, -21, 9). holes d4.5 at (-16, -19, 11). roofs 276 mm2 span 7.0 at z 4.2; 173 mm2 span 8.5 at z 15.8; 25 mm2 span 2.5 at z 8.8; 23 mm2 span 3.5 at z 8.8; 23 mm2 span 2.5 at z 8.8; 5 mm2 span 1.5 at z 4.2.
- **pol_clip** (print frame, mm): sharp 27 at (-11, 7, 16); 24 at (-9, -5, 6); 24 at (-9, -5, 27); 7 at (-2, -5, 2); 7 at (-2, -5, 31); 7 at (-11, -3, 5); 6 at (-11, -3, 27); 5 at (-12, -2, 10). holes d26.3 at (2, -7, 16). roofs 61 mm2 span 14.5 at z 1.2; 5 mm2 span 2.3 at z 15.2.
- **pol_ring** (print frame, mm): sharp 82 at (0, -13, 4); 70 at (0, -11, 5); 4 at (-0, 12, 6); 4 at (0, 12, 6); 4 at (0, -12, 6); 4 at (-0, -12, 6); 3 at (-7, 11, 6); 3 at (-6, 11, 6). roofs 229 mm2 span 31.8 at z 4.2; 167 mm2 span 22.4 at z 5.0.
- **pol_retainer** (print frame, mm): sharp 71 at (0, 11, 5). roofs 263 mm2 span 29.0 at z 4.7.
- **cradle_jaw_cased** (print frame, mm): sharp 49 at (-2, -8, 3); 49 at (-2, 8, 3); 20 at (24, -2, 13); 20 at (24, 2, 13); 20 at (23, 0, 3); 20 at (17, -0, 7); 15 at (24, -2, 32); 15 at (24, 2, 32). holes d4.5 at (22, 0, 24). roofs 814 mm2 span 22.0 at z 3.3; 99 mm2 span 2.0 at z 0.8; 99 mm2 span 2.0 at z 0.3; 10 mm2 span 2.5 at z 3.3.
- **cradle_jaw_spring_cased** (print frame, mm): sharp 33 at (22, -6, 3); 33 at (22, -6, 19); 20 at (22, -23, 11); 20 at (18, -17, 11); 10 at (17, -24, 9); 9 at (-10, -24, 13); 9 at (-10, -24, 9); 9 at (18, -24, 13). holes d4.5 at (-16, -22, 11). roofs 318 mm2 span 7.0 at z 1.2; 192 mm2 span 8.5 at z 19.3; 25 mm2 span 2.5 at z 9.1; 23 mm2 span 3.5 at z 9.1; 23 mm2 span 2.5 at z 9.1; 5 mm2 span 1.5 at z 1.2.
- **pol_clip_cased** (print frame, mm): sharp 28 at (-39, -6, 16); 28 at (-33, -8, 16); 28 at (-39, 10, 16); 24 at (15, -8, 27); 24 at (15, -8, 6); 24 at (15, -8, 6); 24 at (15, -8, 27). holes d30.0 at (26, -8, 16); d26.3 at (26, -10, 16). roofs 275 mm2 span 24.5 at z 1.2; 4 mm2 span 1.8 at z 15.2.
- **cradle_jaw_uni** (print frame, mm): sharp 38 at (-2, -6, 8); 34 at (1, 3, 8); 34 at (1, 5, 8); 20 at (19, -2, 18); 20 at (19, 2, 18); 17 at (11, 0, 12); 15 at (19, -2, 37); 15 at (19, 2, 37). holes d4.5 at (16, -0, 29); d4.0 at (15, -8, 20); d4.0 at (15, -8, 38). roofs 368 mm2 span 17.0 at z 8.3; 156 mm2 span 9.0 at z 8.3; 76 mm2 span 2.0 at z 5.8; 10 mm2 span 2.5 at z 8.3.
- **cradle_jaw_spring_uni** (print frame, mm): sharp 17 at (16, -11, 11); 14 at (20, -17, 12); 14 at (20, -10, 6); 14 at (20, -10, 4); 14 at (20, -10, 17); 10 at (15, -19, 13); 10 at (15, -19, 9); 9 at (-13, -19, 13). holes d4.5 at (-18, -16, 11). roofs 252 mm2 span 8.0 at z 3.0; 200 mm2 span 8.5 at z 17.3; 124 mm2 span 4.0 at z 2.7; 38 mm2 span 5.0 at z 7.0; 25 mm2 span 2.5 at z 8.8; 23 mm2 span 3.5 at z 8.8.

## electronics

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| ebox_tray | 65, 1101, 100 at (0, 50, 2) | 0 | 4, 97, 2.4 |
| ebox_lid | 15, 799, 99 at (0, 49, 2) | 0 | 4, 37, 4.5 |

- **ebox_tray** (print frame, mm): sharp 100 at (0, 50, 2); 100 at (0, -50, 2); 81 at (59, 0, 2); 81 at (-59, 0, 2); 34 at (50, 50, 19); 34 at (-50, 50, 19); 34 at (59, -40, 19); 34 at (59, 40, 19). roofs 35 mm2 span 1.8 at z 25.5; 34 mm2 span 2.4 at z 21.6; 15 mm2 span 2.4 at z 23.7; 15 mm2 span 0.6 at z 28.0.
- **ebox_lid** (print frame, mm): sharp 99 at (0, 49, 2); 99 at (0, -49, 2); 99 at (0, -47, 2); 80 at (-59, 0, 2); 80 at (-57, 0, 2); 80 at (59, 0, 2); 80 at (57, 0, 2); 60 at (7, 23, 2). roofs 11 mm2 span 4.5 at z 0.4; 10 mm2 span 3.8 at z 0.4; 9 mm2 span 3.6 at z 0.4; 7 mm2 span 3.7 at z 0.4.

## holders

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| holder_cup | 41, 487, 57 at (-5, 0, 17) | 0 | 3, 41, 5.5 |
| holder_collet_3 | 25, 155, 50 at (-9, -0, 9) | 0 | 3, 41, 5.5 |
| holder_collet_5 | 25, 152, 50 at (-9, -0, 9) | 0 | 3, 41, 5.5 |
| holder_collet_8 | 17, 130, 50 at (-9, -0, 9) | 0 | 3, 41, 5.5 |
| collet_collar | 8, 32, 6 at (7, -6, 3) | 2 (d3.4, d3.4) | 2, 17, 2.5 |
| holder_clamp | 32, 303, 63 at (-10, -0, 9) | 0 | 7, 223, 7.0 |
| centring_gauge | 48, 535, 75 at (-11, 1, 9) | 0 | 3, 41, 6.0 |
| level_plug | 167, 2039, 60 at (0, -15, 32) | 0 | 15, 1229, 8.4 |

- **holder_cup** (print frame, mm): sharp 57 at (-5, 0, 17); 57 at (-5, 0, 9); 14 at (12, 7, 30); 14 at (11, 8, 30); 14 at (-3, 8, 30); 14 at (15, 1, 30); 14 at (15, -1, 30); 14 at (5, 11, 30). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **holder_collet_3** (print frame, mm): sharp 50 at (-9, -0, 9); 10 at (-3, -0, 7); 5 at (-8, 10, 5); 5 at (-8, 10, 2); 5 at (-7, -11, 5); 5 at (-7, -11, 2); 5 at (2, 2, 17); 5 at (2, -3, 17). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **holder_collet_5** (print frame, mm): sharp 50 at (-9, -0, 9); 17 at (-4, -0, 7); 5 at (-8, 10, 5); 5 at (-8, 10, 2); 5 at (-7, -11, 5); 5 at (-7, -11, 2); 4 at (3, 3, 17); 4 at (3, -3, 17). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **holder_collet_8** (print frame, mm): sharp 50 at (-9, -0, 9); 26 at (-5, -0, 7); 5 at (-8, 10, 5); 5 at (-8, 10, 2); 5 at (-7, -11, 5); 5 at (-7, -11, 2); 3 at (11, 1, 5); 3 at (11, 1, 2). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **collet_collar** (print frame, mm): sharp 6 at (7, -6, 3); 6 at (7, 6, 3); 3 at (10, 4, 6); 3 at (10, 4, 1); 3 at (13, 4, 6); 3 at (13, 4, 1); 3 at (8, 4, 4); 3 at (14, 4, 4). holes d3.4 at (11, -3, 4); d3.4 at (11, 2, 4). roofs 8 mm2 span 2.5 at z 4.7; 8 mm2 span 2.5 at z 4.7.
- **holder_clamp** (print frame, mm): sharp 63 at (-10, -0, 9); 12 at (7, -0, 22); 12 at (8, -0, 18); 12 at (1, -0, 45); 12 at (1, -0, 44); 12 at (6, -0, 13); 12 at (-6, -0, 13); 12 at (1, -0, 43). roofs 84 mm2 span 7.0 at z 18.5; 84 mm2 span 7.0 at z 18.5; 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0; 7 mm2 span 0.6 at z 45.3.
- **centring_gauge** (print frame, mm): sharp 75 at (-11, 1, 9); 63 at (-9, 1, 70); 60 at (-9, 1, 72); 31 at (-4, 1, 66); 31 at (-4, 1, 16); 12 at (-5, 7, 70); 12 at (7, 7, 70); 12 at (-5, -5, 70). roofs 14 mm2 span 6.0 at z 2.0; 14 mm2 span 3.5 at z 2.0; 14 mm2 span 4.1 at z 2.0.
- **level_plug** (print frame, mm): sharp 60 at (0, -15, 32); 60 at (0, 15, 32); 60 at (0, 15, 32); 60 at (0, -15, 32); 60 at (0, -12, 35); 60 at (0, 8, 35); 30 at (30, 0, 32); 30 at (-30, 0, 32). roofs 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0.

## jigs

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| flip_dowel | 0, 0 | 0 | 0 |

## lights

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| light_foot | 2, 158, 94 at (-15, 0, 6) | 1 (d4.0) | 0 |
| light_post | 35, 223, 48 at (-20, 0, 2) | 1 (d15.2) | 1, 854, 32.0 |
| light_plate | 34, 163, 17 at (0, 0, 5) | 1 (d4.5) | 0 |
| polariser_sleeve | 12, 360, 80 at (0, 33, 2) | 0 | 4, 30, 3.1 |
| polariser_bezel | 4, 38, 9 at (-38, 30, 2) | 0 | 1, 1680, 70.2 |

- **light_foot** (print frame, mm): sharp 94 at (-15, 0, 6); 64 at (-10, 0, 3). holes d4.0 at (12, 0, 16).
- **light_post** (print frame, mm): sharp 48 at (-20, 0, 2); 16 at (-31, 0, 10); 12 at (-31, 0, 2); 8 at (-35, -8, 6); 8 at (-35, 8, 6); 6 at (-28, -6, 2); 6 at (-28, 6, 2); 6 at (-31, -8, 7). holes d15.2 at (23, 0, 10). roofs 854 mm2 span 32.0 at z 2.0.
- **light_plate** (print frame, mm): sharp 17 at (0, 0, 5); 14 at (8, 0, 5); 5 at (7, -9, 10); 5 at (7, 9, 10); 5 at (7, -9, 5); 5 at (7, 9, 5); 4 at (0, -13, 33); 4 at (0, -13, 13). holes d4.5 at (4, 0, 23).
- **polariser_sleeve** (print frame, mm): sharp 80 at (0, 33, 2); 80 at (0, -33, 2); 66 at (40, 0, 2); 66 at (-40, 0, 2); 10 at (-38, -30, 2); 10 at (-38, 33, 2); 10 at (38, -30, 2); 10 at (38, 33, 2). roofs 8 mm2 span 3.1 at z 2.2; 8 mm2 span 3.1 at z 2.2; 8 mm2 span 3.1 at z 2.2; 8 mm2 span 3.1 at z 2.2.
- **polariser_bezel** (print frame, mm): sharp 9 at (-38, 30, 2); 9 at (-38, -33, 2); 9 at (38, 30, 2); 9 at (38, -33, 2). roofs 1680 mm2 span 70.2 at z 2.4.

## pitch

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| cradle_arm_r | 31, 621, 87 at (-0, -50, 3) | 3 (d4.0, d4.0, d8.3) | 2, 112, 6.5 |
| cradle_arm_l | 31, 621, 87 at (0, -50, 3) | 3 (d4.0, d4.0, d8.3) | 2, 112, 6.5 |
| upright_drive | 30, 950, 82 at (-60, -5, 40) | 4 (d4.5, d4.5, d4.5, d4.5) | 9, 17288, 89.5 |
| upright_idle | 32, 964, 82 at (57, 11, 40) | 4 (d4.5, d4.5, d4.5, d4.5) | 5, 13996, 122.1 |
| pl_sun | 8, 59, 14 at (2, -2, 7) | 3 (d3.4, d3.4, d3.4) | 0 |
| pl_planet | not scanned (1803 edges: gear/texture, check by eye) | 0 | 0 |
| pl_carrier | 22, 308, 44 at (7, -0, 1) | 0 | 1, 1849, 50.5 |
| pl_carrier_cap | 0, 0 | 0 | 0 |
| pl_ring_a | not scanned (2611 edges: gear/texture, check by eye) | 0 | 0 |
| pl_ring_b | not scanned (2629 edges: gear/texture, check by eye) | 0 | 1 |
| hall_home_pitch | 16, 114, 14 at (-1, -2, 7) | 2 (d3.4, d3.4) | 0 |

- **cradle_arm_r** (print frame, mm): sharp 87 at (-0, -50, 3); 87 at (-0, -78, 3); 35 at (46, -46, 18); 33 at (-44, -50, 20); 33 at (43, -50, 20); 33 at (43, -78, 20); 33 at (-44, -78, 20); 28 at (43, -64, 3). holes d4.0 at (-55, -60, 43); d4.0 at (-55, -60, 13); d8.3 at (56, 64, 18). roofs 56 mm2 span 6.5 at z 19.0; 56 mm2 span 6.5 at z 19.0.
- **cradle_arm_l** (print frame, mm): sharp 87 at (0, -50, 3); 87 at (0, -78, 3); 35 at (-46, -46, 18); 33 at (44, -50, 20); 33 at (-43, -50, 20); 33 at (-43, -78, 20); 33 at (44, -78, 20); 28 at (-43, -64, 3). holes d4.0 at (55, -60, 43); d4.0 at (55, -60, 13); d8.3 at (-56, 64, 18). roofs 56 mm2 span 6.5 at z 19.0; 56 mm2 span 6.5 at z 19.0.
- **upright_drive** (print frame, mm): sharp 82 at (-60, -5, 40); 82 at (-60, 5, 40); 70 at (59, -0, 47); 70 at (59, -0, 49); 62 at (-70, -25, 40); 62 at (-70, -19, 40); 62 at (-70, 19, 40); 62 at (-70, 25, 40). holes d4.5 at (-107, -35, 28); d4.5 at (-107, -35, 10); d4.5 at (-107, 35, 28); d4.5 at (-107, 35, 10). roofs 15357 mm2 span 89.5 at z 40.0; 903 mm2 span 10.0 at z 2.0; 436 mm2 span 6.0 at z 2.1; 436 mm2 span 6.0 at z 2.1; 105 mm2 span 22.2 at z 47.0; 13 mm2 span 4.0 at z 46.0.
- **upright_idle** (print frame, mm): sharp 82 at (57, 11, 40); 82 at (57, 21, 40); 70 at (-62, 16, 47); 70 at (-62, 16, 49); 62 at (67, -9, 40); 62 at (67, 41, 40); 62 at (67, -3, 40); 62 at (67, 35, 40). holes d4.5 at (103, -19, 28); d4.5 at (103, -19, 10); d4.5 at (103, 51, 28); d4.5 at (103, 51, 10). roofs 12115 mm2 span 122.1 at z 40.0; 903 mm2 span 10.0 at z 2.0; 436 mm2 span 6.0 at z 2.1; 436 mm2 span 6.0 at z 2.1; 105 mm2 span 22.2 at z 47.0.
- **pl_sun** (print frame, mm): sharp 14 at (2, -2, 7); 14 at (2, 2, 7); 7 at (4, 3, 15); 7 at (4, -3, 15); 6 at (4, 0, 12); 4 at (2, 2, 17); 4 at (2, -2, 17); 3 at (6, 0, 12). holes d3.4 at (3, 0, 14); d3.4 at (6, 0, 14); d3.4 at (6, 0, 14).
- **pl_carrier** (print frame, mm): sharp 44 at (7, -0, 1); 31 at (-4, 16, 8); 31 at (24, -0, 8); 31 at (-4, -16, 8); 22 at (-6, 16, 8); 22 at (22, -0, 8); 22 at (-6, -16, 8); 8 at (-8, 16, 11). roofs 1849 mm2 span 50.5 at z 1.0.
- **hall_home_pitch** (print frame, mm): sharp 14 at (-1, -2, 7); 14 at (4, -2, 7); 14 at (-1, 1, 7); 14 at (4, 1, 7); 9 at (5, 0, 14); 9 at (-1, 0, 14); 6 at (2, 5, 14); 6 at (2, -4, 14). holes d3.4 at (0, -11, 10); d3.4 at (0, 11, 10).

## polariser

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| pol_arm_post_uni | 2, 47, 24 at (-33, -0, 12) | 6 (d3.6, d3.6, d3.6, d3.6, d3.4, d3.4) | 2, 536, 4.0 |
| pol_arm_bar_uni | 6, 106, 46 at (20, -12, 3) | 0 | 1, 765, 36.8 |

- **pol_arm_post_uni** (print frame, mm): sharp 24 at (-33, -0, 12); 24 at (-38, -0, 12). holes d3.6 at (40, -2, 19); d3.6 at (-27, -2, 19); d3.6 at (40, -2, 5); d3.6 at (-27, -2, 5); d3.4 at (-43, 2, 21); d3.4 at (-43, 2, 3). roofs 268 mm2 span 4.0 at z 20.8; 268 mm2 span 4.0 at z 6.8.
- **pol_arm_bar_uni** (print frame, mm): sharp 46 at (20, -12, 3); 44 at (19, -6, 3); 4 at (-9, -4, 4); 4 at (-18, -14, 4); 4 at (-29, -15, 4); 4 at (-23, -15, 4). roofs 765 mm2 span 36.8 at z 1.8.

## turntable

| Part | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|
| yaw_housing | 16, 494, 92 at (26, 0, 4) | 6 (d3.4, d3.4, d3.4, d3.4, d3.4, d3.4) | 1, 12, 2.7 |
| yaw_pinion | not scanned (1535 edges: gear/texture, check by eye) | 2 | 0 |
| platter_hub_gear | not scanned (5536 edges: gear/texture, check by eye) | 0 | 13 |
| socket_boss | 30, 495, 110 at (-18, -0, 2) | 0 | 8, 2343, 59.0 |
| platter_disc | not scanned (6326 edges: gear/texture, check by eye) | 0 | 0 |
| platter_inlay | not scanned (6312 edges: gear/texture, check by eye) | 0 | 0 |
| platter_disc_250 | not scanned (26866 edges: gear/texture, check by eye) | 0 | 0 |
| platter_inlay_250 | not scanned (26858 edges: gear/texture, check by eye) | 0 | 0 |
| holder_hex_key | 30, 225, 63 at (-11, -0, 9) | 2 (d4.0, d3.4) | 3, 41, 5.5 |
| yaw_switch_mount | 13, 118, 17 at (-12, -2, 20) | 0 | 5, 791, 24.0 |

- **yaw_housing** (print frame, mm): sharp 92 at (26, 0, 4); 92 at (-26, 0, 4); 75 at (-12, -30, 4); 44 at (0, 50, 4); 44 at (0, -50, 4); 28 at (26, -35, 18); 28 at (26, -5, 18); 28 at (-26, -35, 26). holes d3.4 at (-24, -35, 22); d3.4 at (-24, -5, 22); d3.4 at (-28, 22, 8); d3.4 at (-28, 34, 8); d3.4 at (24, -35, 22); d3.4 at (24, -5, 22). roofs 12 mm2 span 2.7 at z 1.8.
- **socket_boss** (print frame, mm): sharp 110 at (-18, -0, 2); 110 at (-18, -0, 7); 76 at (-12, -0, 9); 20 at (-26, 7, 6); 20 at (18, 12, 6); 20 at (-3, -24, 6); 8 at (-14, -4, 7); 8 at (-14, -4, 4). roofs 1672 mm2 span 59.0 at z 2.5; 464 mm2 span 24.3 at z 9.0; 45 mm2 span 11.7 at z 7.2; 45 mm2 span 8.8 at z 7.1; 45 mm2 span 6.2 at z 7.1; 24 mm2 span 6.5 at z 5.7.
- **holder_hex_key** (print frame, mm): sharp 63 at (-11, -0, 9); 14 at (-3, 2, 26); 14 at (0, 2, 26); 14 at (-4, -0, 26); 14 at (-3, -3, 26); 14 at (0, -3, 26); 13 at (3, -0, 29); 6 at (2, -0, 22). holes d4.0 at (6, -0, 27); d3.4 at (2, -0, 27). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **yaw_switch_mount** (print frame, mm): sharp 17 at (-12, -2, 20); 13 at (6, 1, 20); 13 at (6, -11, 20); 12 at (-15, 5, 5); 12 at (-15, 2, 10); 12 at (-15, -7, 30); 8 at (-12, 3, 27); 7 at (-12, 7, 23). roofs 703 mm2 span 24.0 at z 19.5; 31 mm2 span 2.6 at z 7.4; 31 mm2 span 2.6 at z 27.5; 13 mm2 span 1.4 at z 6.8; 13 mm2 span 1.4 at z 26.9.

