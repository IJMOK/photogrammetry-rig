# Print + strength review

Made by `python tools/cad.py review [module]` from the STEP files (print orientation, bed = z 0). See cad/scripts/check_print.py for what each column means.

## base_clips

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| cable_clip | 395 | 3, 36, 18 at (10, -0, 2) | 0 | 0 |

- **cable_clip** (print frame, mm): sharp 18 at (10, -0, 2); 9 at (-12, 4, 2); 9 at (-12, -4, 3).

## camera

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| camera_rail | 8935 | not scanned (2735 edges: gear/texture, check by eye) | 0 | 2 |
| camera_carriage | 950 | 29, 513, 70 at (6, -13, 11) | 0 | 5, 1575, 14.0 |
| camera_column | 3090 | 43, 726, 103 at (14, -10, 22) | 0 | 2, 1982, 19.2 |
| head_block | 235 | 60, 916, 52 at (-19, -20, 52) | 0 | 4, 1223, 19.5 |
| arca_jaw | 814 | 6, 100, 27 at (0, -1, 13) | 0 | 3, 180, 9.9 |
| arca_plate_test | 1341 | 0, 0 | 0 | 0 |
| knob_m4 | 375 | 1, 23, 23 at (-4, -0, 6) | 0 | 0 |

- **camera_carriage** (print frame, mm): sharp 70 at (6, -13, 11); 70 at (-8, -13, 11); 62 at (-16, -15, 7); 60 at (14, -13, 7); 24 at (11, -1, 15); 24 at (-13, -1, 15); 24 at (-1, -14, 15); 24 at (-1, 11, 15). roofs 964 mm2 span 14.0 at z 11.0; 302 mm2 span 9.2 at z 7.0; 298 mm2 span 9.2 at z 7.0; 6 mm2 span 1.1 at z 26.8; 6 mm2 span 1.1 at z 26.8.
- **camera_column** (print frame, mm): sharp 103 at (14, -10, 22); 103 at (14, 10, 22); 103 at (14, -10, 2); 103 at (14, 10, 2); 19 at (-38, -10, 12); 19 at (65, -10, 12); 19 at (65, 10, 12); 19 at (-38, 10, 12). roofs 1970 mm2 span 19.2 at z 21.6; 13 mm2 span 4.0 at z 6.0.
- **head_block** (print frame, mm): sharp 52 at (-19, -20, 52); 40 at (12, 9, 20); 40 at (-12, 9, 20); 40 at (12, 33, 20); 40 at (-12, 33, 20); 39 at (-15, 11, 20); 39 at (-18, 8, 20); 39 at (-21, 7, 20). roofs 987 mm2 span 19.5 at z 1.0; 211 mm2 span 9.5 at z 3.5; 15 mm2 span 1.5 at z 50.4; 10 mm2 span 1.5 at z 22.4.
- **arca_jaw** (print frame, mm): sharp 27 at (0, -1, 13); 27 at (0, 1, 13); 13 at (3, 5, 6); 13 at (3, -5, 6); 10 at (10, 0, 7); 10 at (-3, 0, 7). roofs 100 mm2 span 9.9 at z 6.5; 41 mm2 span 1.5 at z 12.9; 39 mm2 span 4.0 at z 6.5.
- **knob_m4** (print frame, mm): sharp 23 at (-4, -0, 6).

## coupon

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| coupon_plate | 12048 | not scanned (2772 edges: gear/texture, check by eye) | 0 | 3 |
| coupon_gear15 | 346 | not scanned (1503 edges: gear/texture, check by eye) | 0 | 0 |
| coupon_gear20 | 650 | not scanned (2003 edges: gear/texture, check by eye) | 0 | 0 |
| coupon_bay_plug | 763 | 16, 129, 75 at (-12, -0, 5) | 0 | 3, 41, 5.5 |
| coupon_bay_test | 5687 | 78, 935, 110 at (-18, 0, 1) | 0 | 9, 153, 5.6 |

- **coupon_bay_plug** (print frame, mm): sharp 75 at (-12, -0, 5); 5 at (-5, 11, 9); 5 at (-5, 11, 12); 5 at (-6, -10, 9); 5 at (-6, -10, 12); 3 at (12, -2, 9); 3 at (12, -2, 12); 3 at (-9, 11, 10). roofs 14 mm2 span 2.7 at z 9.0; 14 mm2 span 4.9 at z 9.0; 14 mm2 span 5.5 at z 9.0.
- **coupon_bay_test** (print frame, mm): sharp 110 at (-18, 0, 1); 110 at (22, 0, 1); 110 at (60, 0, 1); 76 at (-12, 0, 2); 76 at (27, 0, 2); 76 at (66, 0, 2); 8 at (-14, 4, 3); 8 at (82, -14, 3). roofs 17 mm2 span 5.4 at z 6.8; 17 mm2 span 5.6 at z 6.8; 17 mm2 span 3.0 at z 6.8; 17 mm2 span 5.6 at z 6.8; 17 mm2 span 5.4 at z 6.8; 17 mm2 span 3.0 at z 6.8.

## cradle

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| cradle_spine | 4562 | 15, 1401, 288 at (0, -4, 3) | 0 | 3, 2723, 9.6 |
| cradle_jaw | 9 **LOW** | 15, 213, 43 at (-2, -5, 3) | 1 (d4.5) | 4, 662, 22.0 |
| cradle_jaw_spring | 313 | 39, 282, 28 at (22, -6, 6) | 1 (d4.5) | 6, 525, 8.5 |
| pol_clip | 61 **LOW** | 11, 119, 27 at (-11, 7, 15) | 1 (d26.3) | 1, 5, 2.3 |
| pol_ring | 422 | 10, 182, 82 at (-0, 13, 2) | 0 | 0 |
| pol_retainer | 317 | 1, 71, 71 at (0, -10, 1) | 0 | 0 |
| cradle_jaw_cased | 14 **LOW** | 15, 239, 49 at (-2, -8, 3) | 1 (d4.5) | 4, 1022, 22.0 |
| cradle_jaw_spring_cased | 314 | 39, 310, 33 at (22, -6, 3) | 1 (d4.5) | 6, 586, 8.5 |
| pol_clip_cased | 275 | 7, 178, 28 at (-39, -6, 14) | 2 (d30.0, d26.3) | 1, 4, 1.8 |
| cradle_jaw_uni | 25 **LOW** | 20, 284, 38 at (-2, -6, 8) | 3 (d4.5, d4.0, d4.0) | 4, 611, 17.0 |
| cradle_jaw_spring_uni | 316 | 41, 288, 17 at (16, -11, 11) | 1 (d4.5) | 8, 698, 8.5 |

- **cradle_spine** (print frame, mm): sharp 288 at (0, -4, 3); 288 at (0, -4, 7); 288 at (0, 4, 7); 288 at (0, 4, 3); 38 at (86, 0, 20); 38 at (57, 0, 20); 29 at (72, 11, 14); 29 at (72, -11, 14). roofs 2202 mm2 span 9.6 at z 6.6; 261 mm2 span 9.0 at z 14.0; 261 mm2 span 9.0 at z 14.0.
- **cradle_jaw** (print frame, mm): sharp 43 at (-2, -5, 3); 43 at (-2, 5, 3); 20 at (21, -2, 13); 20 at (21, 2, 13); 15 at (21, -2, 32); 15 at (21, 2, 32); 14 at (20, 0, 3); 14 at (14, 0, 7). holes d4.5 at (19, -0, 24). roofs 478 mm2 span 22.0 at z 3.3; 87 mm2 span 2.0 at z 0.8; 87 mm2 span 2.0 at z 0.3; 10 mm2 span 2.5 at z 3.3.
- **cradle_jaw_spring** (print frame, mm): sharp 28 at (22, -6, 6); 28 at (22, -6, 16); 14 at (22, -20, 11); 14 at (18, -14, 11); 10 at (17, -21, 13); 10 at (17, -21, 9); 9 at (-10, -21, 13); 9 at (-10, -21, 9). holes d4.5 at (-16, -19, 11). roofs 276 mm2 span 7.0 at z 4.2; 173 mm2 span 8.5 at z 15.8; 25 mm2 span 2.5 at z 8.8; 23 mm2 span 3.5 at z 8.8; 23 mm2 span 2.5 at z 8.8; 5 mm2 span 1.5 at z 4.2.
- **pol_clip** (print frame, mm): sharp 27 at (-11, 7, 15); 24 at (-9, -5, 4); 24 at (-9, -5, 26); 7 at (-2, -5, 0); 7 at (-2, -5, 30); 7 at (-11, -3, 4); 6 at (-11, -3, 25); 5 at (-12, -2, 21). holes d26.3 at (2, -7, 15). roofs 5 mm2 span 2.3 at z 14.0.
- **pol_ring** (print frame, mm): sharp 82 at (-0, 13, 2); 70 at (-0, 11, 1); 4 at (0, 12, 0); 4 at (-0, 12, 0); 4 at (-0, -12, 0); 4 at (0, -12, 0); 3 at (-12, 0, 0); 3 at (-12, -0, 0).
- **pol_retainer** (print frame, mm): sharp 71 at (0, -10, 1).
- **cradle_jaw_cased** (print frame, mm): sharp 49 at (-2, -8, 3); 49 at (-2, 8, 3); 20 at (24, -2, 13); 20 at (24, 2, 13); 20 at (23, 0, 3); 20 at (17, -0, 7); 15 at (24, -2, 32); 15 at (24, 2, 32). holes d4.5 at (22, 0, 24). roofs 814 mm2 span 22.0 at z 3.3; 99 mm2 span 2.0 at z 0.8; 99 mm2 span 2.0 at z 0.3; 10 mm2 span 2.5 at z 3.3.
- **cradle_jaw_spring_cased** (print frame, mm): sharp 33 at (22, -6, 3); 33 at (22, -6, 19); 20 at (22, -23, 11); 20 at (18, -17, 11); 10 at (17, -24, 9); 9 at (-10, -24, 13); 9 at (-10, -24, 9); 9 at (18, -24, 13). holes d4.5 at (-16, -22, 11). roofs 318 mm2 span 7.0 at z 0.9; 192 mm2 span 8.5 at z 19.1; 25 mm2 span 2.5 at z 8.8; 23 mm2 span 3.5 at z 8.8; 23 mm2 span 2.5 at z 8.8; 5 mm2 span 1.5 at z 0.9.
- **pol_clip_cased** (print frame, mm): sharp 28 at (-39, -6, 14); 28 at (-33, -8, 14); 28 at (-39, 10, 15); 24 at (15, -8, 26); 24 at (15, -8, 4); 24 at (15, -8, 4); 24 at (15, -8, 26). holes d30.0 at (26, -8, 15); d26.3 at (26, -10, 15). roofs 4 mm2 span 1.8 at z 14.0.
- **cradle_jaw_uni** (print frame, mm): sharp 38 at (-2, -6, 8); 34 at (1, 3, 8); 34 at (1, 5, 8); 20 at (19, -2, 18); 20 at (19, 2, 18); 17 at (11, 0, 12); 15 at (19, -2, 37); 15 at (19, 2, 37). holes d4.5 at (16, -0, 29); d4.0 at (15, -8, 20); d4.0 at (15, -8, 38). roofs 368 mm2 span 17.0 at z 8.3; 156 mm2 span 9.0 at z 8.3; 76 mm2 span 2.0 at z 5.8; 10 mm2 span 2.5 at z 8.3.
- **cradle_jaw_spring_uni** (print frame, mm): sharp 17 at (16, -11, 11); 14 at (20, -17, 12); 14 at (20, -10, 6); 14 at (20, -10, 4); 14 at (20, -10, 17); 10 at (15, -19, 13); 10 at (15, -19, 9); 9 at (-13, -19, 13). holes d4.5 at (-18, -16, 11). roofs 252 mm2 span 8.0 at z 3.0; 200 mm2 span 8.5 at z 17.3; 124 mm2 span 4.0 at z 2.7; 38 mm2 span 5.0 at z 7.0; 25 mm2 span 2.5 at z 8.8; 23 mm2 span 3.5 at z 8.8.

## electronics

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| ebox_tray | 13025 | 61, 1788, 100 at (0, -45, 2) | 0 | 4, 77, 2.4 |
| ebox_lid | 10722 | 21, 986, 99 at (0, 49, 2) | 0 | 5, 72, 23.4 |

- **ebox_tray** (print frame, mm): sharp 100 at (0, -45, 2); 100 at (0, 48, 2); 100 at (0, -48, 3); 100 at (0, 50, 4); 100 at (0, -48, 4); 100 at (0, -50, 6); 81 at (54, 0, 2); 81 at (57, 0, 3). roofs 33 mm2 span 1.8 at z 25.5; 15 mm2 span 2.4 at z 23.7; 15 mm2 span 0.6 at z 28.0; 14 mm2 span 2.4 at z 28.6.
- **ebox_lid** (print frame, mm): sharp 99 at (0, 49, 2); 99 at (0, -49, 2); 99 at (0, -47, 2); 80 at (-59, 0, 2); 80 at (-57, 0, 2); 80 at (59, 0, 2); 80 at (57, 0, 2); 74 at (2, 17, 2). roofs 35 mm2 span 23.4 at z 0.5; 11 mm2 span 4.5 at z 0.4; 10 mm2 span 3.8 at z 0.4; 9 mm2 span 3.6 at z 0.4; 7 mm2 span 3.7 at z 0.4.

## holders

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| holder_cup | 445 | 50, 626, 72 at (-8, 0, 9) | 0 | 3, 41, 5.5 |
| holder_collet_3 | 445 | 18, 184, 69 at (-12, -0, 9) | 0 | 3, 41, 5.5 |
| holder_collet_5 | 445 | 18, 190, 69 at (-12, -0, 9) | 0 | 3, 41, 5.5 |
| holder_collet_8 | 445 | 18, 199, 69 at (-12, -0, 9) | 0 | 3, 41, 5.5 |
| collet_collar | 248 | 9, 37, 8 at (6, -7, 4) | 0 | 3, 20, 2.2 |
| holder_clamp | 445 | 42, 529, 72 at (-11, 0, 9) | 0 | 9, 87, 5.5 |
| centring_gauge | 445 | 48, 535, 75 at (-11, 1, 9) | 0 | 3, 41, 6.0 |
| level_plug | 445 | 167, 2039, 60 at (0, -15, 32) | 0 | 15, 1229, 8.4 |

- **holder_cup** (print frame, mm): sharp 72 at (-8, 0, 9); 57 at (-5, 0, 17); 57 at (-5, 0, 11); 13 at (11, -17, 34); 13 at (11, 17, 34); 13 at (20, 7, 34); 13 at (-13, 7, 34); 13 at (-3, -17, 34). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **holder_collet_3** (print frame, mm): sharp 69 at (-12, -0, 9); 50 at (-9, -0, 12); 10 at (-3, -0, 7); 5 at (-8, 10, 5); 5 at (-8, 10, 2); 5 at (-7, -11, 5); 5 at (-7, -11, 2); 3 at (11, 1, 5). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **holder_collet_5** (print frame, mm): sharp 69 at (-12, -0, 9); 50 at (-9, -0, 12); 17 at (-4, -0, 7); 5 at (-8, 10, 5); 5 at (-8, 10, 2); 5 at (-7, -11, 5); 5 at (-7, -11, 2); 3 at (11, 1, 5). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **holder_collet_8** (print frame, mm): sharp 69 at (-12, -0, 9); 50 at (-9, -0, 12); 26 at (-5, -0, 7); 5 at (-8, 10, 5); 5 at (-8, 10, 2); 5 at (-7, -11, 5); 5 at (-7, -11, 2); 3 at (11, 1, 5). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0.
- **collet_collar** (print frame, mm): sharp 8 at (6, -7, 4); 5 at (9, -5, 6); 5 at (10, -5, 6); 3 at (11, 4, 2); 3 at (11, 4, 7); 3 at (8, 4, 7); 3 at (8, 4, 2); 3 at (6, 4, 4). roofs 7 mm2 span 2.2 at z 6.1; 7 mm2 span 2.2 at z 6.1; 5 mm2 span 1.1 at z 6.3.
- **holder_clamp** (print frame, mm): sharp 72 at (-11, 0, 9); 63 at (-10, 0, 17); 63 at (-10, 0, 10); 12 at (-1, 0, 58); 12 at (-8, 0, 31); 12 at (-1, 0, 57); 12 at (-13, 0, 27); 12 at (-3, 0, 27). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0; 8 mm2 span 0.7 at z 58.0; 8 mm2 span 0.7 at z 58.0; 8 mm2 span 0.6 at z 56.0.
- **centring_gauge** (print frame, mm): sharp 75 at (-11, 1, 9); 63 at (-9, 1, 70); 60 at (-9, 1, 72); 31 at (-4, 1, 64); 31 at (-4, 1, 18); 12 at (-5, 7, 70); 12 at (7, 7, 70); 12 at (-5, -5, 70). roofs 14 mm2 span 6.0 at z 2.0; 14 mm2 span 3.5 at z 2.0; 14 mm2 span 4.1 at z 2.0.
- **level_plug** (print frame, mm): sharp 60 at (0, -15, 32); 60 at (0, 15, 32); 60 at (0, 15, 32); 60 at (0, -15, 32); 60 at (0, -12, 35); 60 at (0, 8, 35); 30 at (30, 0, 32); 30 at (-30, 0, 32). roofs 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0; 105 mm2 span 8.4 at z 32.0.

## jigs

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| flip_dowel | 18 **LOW** | 0, 0 | 0 | 0 |

## lights

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| light_foot | 3879 | 8, 420, 141 at (-22, 0, 6) | 0 | 1, 7, 1.3 |
| light_post | 835 | 48, 392, 71 at (24, -2, 17) | 0 | 2, 334, 7.2 |
| light_plate | 1472 | 43, 231, 17 at (7, 0, 5) | 0 | 0 |
| polariser_sleeve | 1427 | 12, 360, 80 at (0, 33, 2) | 0 | 4, 30, 3.1 |
| polariser_bezel | 1481 | 4, 38, 9 at (-38, -30, 2) | 0 | 0 |

- **light_foot** (print frame, mm): sharp 141 at (-22, 0, 6); 125 at (-20, 0, 7); 69 at (-11, 0, 35); 64 at (-10, 0, 3); 5 at (15, 1, 30); 5 at (15, -1, 30); 5 at (13, -2, 27); 5 at (13, 2, 27). roofs 7 mm2 span 1.3 at z 30.2.
- **light_post** (print frame, mm): sharp 71 at (24, -2, 17); 71 at (24, 2, 17); 29 at (-15, 0, 4); 16 at (-26, 0, 10); 10 at (-15, 0, 14); 9 at (-30, 8, 5); 9 at (-30, -8, 5); 6 at (-26, 8, 7). roofs 305 mm2 span 4.3 at z 16.9; 29 mm2 span 7.2 at z 3.4.
- **light_plate** (print frame, mm): sharp 17 at (7, 0, 5); 17 at (8, 0, 7); 14 at (18, 0, 5); 14 at (16, 0, 6); 8 at (12, 1, 25); 7 at (16, 10, 5); 7 at (16, -10, 5); 5 at (15, 9, 10).
- **polariser_sleeve** (print frame, mm): sharp 80 at (0, 33, 2); 80 at (0, -33, 2); 66 at (40, 0, 2); 66 at (-40, 0, 2); 10 at (-38, -30, 2); 10 at (-38, 33, 2); 10 at (38, -30, 2); 10 at (38, 33, 2). roofs 8 mm2 span 3.1 at z 2.0; 8 mm2 span 3.1 at z 2.0; 8 mm2 span 3.1 at z 2.0; 8 mm2 span 3.1 at z 2.0.
- **polariser_bezel** (print frame, mm): sharp 9 at (-38, -30, 2); 9 at (-38, 33, 2); 9 at (38, -30, 2); 9 at (38, 33, 2).

## pitch

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| cradle_arm_r | 5644 | 65, 1073, 81 at (-0, -81, 6) | 0 | 5, 124, 5.7 |
| cradle_arm_l | 5644 | 65, 1069, 81 at (42, -80, 6) | 0 | 5, 124, 5.7 |
| upright_drive | 336 | 30, 950, 82 at (-60, -5, 40) | 4 (d4.5, d4.5, d4.5, d4.5) | 9, 17288, 89.5 |
| upright_idle | 605 | 32, 964, 82 at (57, 11, 40) | 4 (d4.5, d4.5, d4.5, d4.5) | 5, 13996, 122.1 |
| pl_sun | 144 | 8, 59, 14 at (2, -2, 7) | 3 (d3.4, d3.4, d3.4) | 0 |
| pl_planet | 337 | not scanned (1803 edges: gear/texture, check by eye) | 0 | 0 |
| pl_carrier | 72 **LOW** | 22, 308, 44 at (7, -0, 1) | 0 | 1, 1849, 50.5 |
| pl_carrier_cap | 1677 | 0, 0 | 0 | 0 |
| pl_ring_a | 2577 | not scanned (2611 edges: gear/texture, check by eye) | 0 | 0 |
| pl_ring_b | 4312 | not scanned (2629 edges: gear/texture, check by eye) | 0 | 1 |
| hall_home_pitch | 255 | 16, 114, 14 at (-1, -2, 7) | 2 (d3.4, d3.4) | 0 |

- **cradle_arm_r** (print frame, mm): sharp 81 at (-0, -81, 6); 81 at (-0, -53, 6); 81 at (-0, -78, 3); 81 at (-0, -56, 3); 36 at (46, -29, 18); 36 at (26, -49, 18); 30 at (40, -81, 21); 30 at (-41, -81, 21). roofs 44 mm2 span 5.7 at z 21.8; 44 mm2 span 5.7 at z 21.8; 18 mm2 span 2.8 at z 22.5; 9 mm2 span 1.3 at z 45.2; 9 mm2 span 1.3 at z 15.2.
- **cradle_arm_l** (print frame, mm): sharp 81 at (42, -80, 6); 81 at (42, -52, 6); 81 at (42, -77, 3); 81 at (42, -55, 3); 36 at (16, -48, 18); 36 at (-4, -28, 18); 30 at (2, -80, 21); 30 at (83, -80, 21). roofs 44 mm2 span 5.7 at z 21.8; 44 mm2 span 5.7 at z 21.8; 18 mm2 span 2.8 at z 22.5; 9 mm2 span 1.3 at z 45.2; 9 mm2 span 1.3 at z 15.2.
- **upright_drive** (print frame, mm): sharp 82 at (-60, -5, 40); 82 at (-60, 5, 40); 70 at (59, -0, 47); 70 at (59, -0, 49); 62 at (-70, -25, 40); 62 at (-70, -19, 40); 62 at (-70, 19, 40); 62 at (-70, 25, 40). holes d4.5 at (-107, -35, 28); d4.5 at (-107, -35, 10); d4.5 at (-107, 35, 28); d4.5 at (-107, 35, 10). roofs 15357 mm2 span 89.5 at z 40.0; 903 mm2 span 10.0 at z 2.0; 436 mm2 span 6.0 at z 2.1; 436 mm2 span 6.0 at z 2.1; 105 mm2 span 22.2 at z 47.0; 13 mm2 span 4.0 at z 46.0.
- **upright_idle** (print frame, mm): sharp 82 at (57, 11, 40); 82 at (57, 21, 40); 70 at (-62, 16, 47); 70 at (-62, 16, 49); 62 at (67, -9, 40); 62 at (67, 41, 40); 62 at (67, -3, 40); 62 at (67, 35, 40). holes d4.5 at (103, -19, 28); d4.5 at (103, -19, 10); d4.5 at (103, 51, 28); d4.5 at (103, 51, 10). roofs 12115 mm2 span 122.1 at z 40.0; 903 mm2 span 10.0 at z 2.0; 436 mm2 span 6.0 at z 2.1; 436 mm2 span 6.0 at z 2.1; 105 mm2 span 22.2 at z 47.0.
- **pl_sun** (print frame, mm): sharp 14 at (2, -2, 7); 14 at (2, 2, 7); 7 at (4, 3, 15); 7 at (4, -3, 15); 6 at (4, 0, 12); 4 at (2, 2, 17); 4 at (2, -2, 17); 3 at (6, 0, 12). holes d3.4 at (3, 0, 14); d3.4 at (6, 0, 14); d3.4 at (6, 0, 14).
- **pl_carrier** (print frame, mm): sharp 44 at (7, -0, 1); 31 at (-4, 16, 8); 31 at (24, -0, 8); 31 at (-4, -16, 8); 22 at (-6, 16, 8); 22 at (22, -0, 8); 22 at (-6, -16, 8); 8 at (-8, 16, 11). roofs 1849 mm2 span 50.5 at z 1.0.
- **hall_home_pitch** (print frame, mm): sharp 14 at (-1, -2, 7); 14 at (4, -2, 7); 14 at (-1, 1, 7); 14 at (4, 1, 7); 9 at (5, 0, 14); 9 at (-1, 0, 14); 6 at (2, 5, 14); 6 at (2, -4, 14). holes d3.4 at (0, -11, 10); d3.4 at (0, 11, 10).

## polariser

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| pol_arm_post_uni | 324 | 2, 47, 24 at (-33, -0, 12) | 6 (d3.6, d3.6, d3.6, d3.6, d3.4, d3.4) | 2, 536, 4.0 |
| pol_arm_bar_uni | 495 | 6, 104, 46 at (20, 6, 2) | 0 | 1, 118, 7.4 |

- **pol_arm_post_uni** (print frame, mm): sharp 24 at (-33, -0, 12); 24 at (-38, -0, 12). holes d3.6 at (40, -2, 19); d3.6 at (-27, -2, 19); d3.6 at (40, -2, 5); d3.6 at (-27, -2, 5); d3.4 at (-43, 2, 21); d3.4 at (-43, 2, 3). roofs 268 mm2 span 4.0 at z 20.8; 268 mm2 span 4.0 at z 6.8.
- **pol_arm_bar_uni** (print frame, mm): sharp 46 at (20, 6, 2); 44 at (19, 12, 2); 4 at (-18, 14, 2); 4 at (-23, 15, 2); 4 at (-9, 4, 2); 4 at (-29, 15, 2). roofs 118 mm2 span 7.4 at z 2.4.

## turntable

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| yaw_housing | 4994 | 26, 612, 75 at (-12, -30, 4) | 0 | 9, 211, 2.7 |
| yaw_pinion | 357 | not scanned (1646 edges: gear/texture, check by eye) | 0 | 0 |
| platter_hub_gear | 4627 | not scanned (5586 edges: gear/texture, check by eye) | 0 | 10 |
| socket_boss | 2014 | 29, 373, 110 at (-18, -0, 7) | 0 | 7, 671, 24.3 |
| platter_disc | 11246 | not scanned (6334 edges: gear/texture, check by eye) | 0 | 0 |
| platter_inlay | 3062 | not scanned (6312 edges: gear/texture, check by eye) | 0 | 0 |
| platter_disc_250 | 37522 | not scanned (26866 edges: gear/texture, check by eye) | 0 | 0 |
| platter_inlay_250 | 10574 | not scanned (26858 edges: gear/texture, check by eye) | 0 | 0 |
| yaw_mesh_jig | 787 | 0, 0 | 0 | 0 |
| holder_hex_key | 445 | 34, 310, 72 at (-13, -0, 9) | 0 | 4, 49, 5.5 |
| yaw_switch_mount | 549 | 28, 246, 21 at (1, 5, 10) | 0 | 6, 147, 7.5 |

- **yaw_housing** (print frame, mm): sharp 75 at (-12, -30, 4); 46 at (26, -20, 33); 46 at (26, -20, 11); 46 at (-26, -20, 33); 46 at (-26, -20, 11); 38 at (-24, -35, 28); 38 at (-24, -5, 28); 38 at (24, -35, 16). roofs 74 mm2 span 1.6 at z 11.0; 73 mm2 span 1.6 at z 11.0; 12 mm2 span 2.7 at z 1.8; 10 mm2 span 1.1 at z 23.8; 10 mm2 span 1.1 at z 23.8; 10 mm2 span 1.1 at z 23.8.
- **socket_boss** (print frame, mm): sharp 110 at (-18, -0, 7); 76 at (-12, -0, 9); 20 at (-26, 7, 3); 20 at (18, 12, 3); 20 at (-3, -24, 3); 8 at (-14, -4, 7); 8 at (4, 14, 7); 8 at (10, -10, 7). roofs 464 mm2 span 24.3 at z 9.0; 45 mm2 span 11.7 at z 7.2; 45 mm2 span 8.8 at z 7.1; 45 mm2 span 6.2 at z 7.1; 24 mm2 span 6.5 at z 3.2; 24 mm2 span 6.5 at z 3.2.
- **holder_hex_key** (print frame, mm): sharp 72 at (-13, -0, 9); 63 at (-11, -0, 10); 14 at (0, 2, 26); 14 at (0, -3, 26); 14 at (-3, 2, 26); 14 at (-4, -0, 26); 14 at (-3, -3, 26); 6 at (2, -0, 22). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0; 8 mm2 span 1.3 at z 29.2.
- **yaw_switch_mount** (print frame, mm): sharp 21 at (1, 5, 10); 21 at (8, 5, 10); 17 at (3, -7, 4); 14 at (-5, -0, 4); 12 at (-9, -3, 1); 12 at (12, 7, 1); 12 at (-14, -5, 1); 12 at (12, 7, 4). roofs 51 mm2 span 7.5 at z 4.0; 34 mm2 span 7.5 at z 4.0; 23 mm2 span 6.0 at z 4.0; 22 mm2 span 4.3 at z 5.0; 8 mm2 span 1.3 at z 28.0; 8 mm2 span 1.3 at z 28.0.

