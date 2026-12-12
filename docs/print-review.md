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
| camera_rail | 8950 | not scanned (2711 edges: gear/texture, check by eye) | 0 | 2 |
| camera_carriage | 950 | 29, 513, 70 at (6, -13, 11) | 0 | 5, 1575, 14.0 |
| camera_column | 3090 | 55, 1112, 103 at (14, -10, 17) | 0 | 2, 956, 9.2 |
| head_block | 1490 | 58, 884, 52 at (-19, -20, 52) | 0 | 3, 235, 9.5 |
| arca_jaw | 814 | 6, 100, 27 at (0, -1, 13) | 0 | 3, 180, 9.9 |
| arca_plate_test | 1341 | 0, 0 | 0 | 0 |
| knob_m4 | 375 | 1, 23, 23 at (-4, -0, 6) | 0 | 0 |

- **camera_carriage** (print frame, mm): sharp 70 at (6, -13, 11); 70 at (-8, -13, 11); 62 at (-16, -15, 7); 60 at (14, -13, 7); 24 at (11, -1, 15); 24 at (-13, -1, 15); 24 at (-1, -14, 15); 24 at (-1, 11, 15). roofs 964 mm2 span 14.0 at z 11.0; 302 mm2 span 9.2 at z 7.0; 298 mm2 span 9.2 at z 7.0; 6 mm2 span 1.1 at z 26.8; 6 mm2 span 1.1 at z 26.8.
- **camera_column** (print frame, mm): sharp 103 at (14, -10, 17); 103 at (14, -10, 7); 103 at (14, -5, 22); 103 at (14, -5, 2); 103 at (14, 5, 22); 103 at (14, 5, 2); 103 at (14, 10, 7); 103 at (14, 10, 17). roofs 944 mm2 span 9.2 at z 21.6; 13 mm2 span 4.0 at z 6.0.
- **head_block** (print frame, mm): sharp 52 at (-19, -20, 52); 40 at (12, 33, 20); 40 at (-12, 33, 20); 40 at (12, 9, 20); 40 at (-12, 9, 20); 40 at (-15, 11, 20); 40 at (-21, 7, 20); 40 at (19, 7, 20). roofs 211 mm2 span 9.5 at z 3.5; 15 mm2 span 1.5 at z 50.4; 10 mm2 span 1.5 at z 22.4.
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
| cradle_spine | 4803 | 73, 1791, 306 at (0, 4, 3) | 0 | 3, 2389, 9.6 |
| cradle_jaw | 506 | 19, 337, 42 at (-18, 1, 6) | 0 | 4, 166, 3.5 |
| cradle_jaw_spring | 1003 | 30, 367, 30 at (32, -5, 6) | 0 | 5, 182, 5.5 |
| pol_clip | 142 | 18, 270, 59 at (-7, -5, 2) | 0 | 2, 40, 4.0 |
| pol_ring | 444 | 10, 182, 82 at (-0, 13, 2) | 0 | 0 |
| pol_retainer | 317 | 1, 71, 71 at (0, -11, 1) | 0 | 0 |
| cradle_jaw_cased | 544 | 17, 356, 48 at (-18, 1, 3) | 0 | 4, 175, 3.5 |
| cradle_jaw_spring_cased | 1041 | 27, 374, 35 at (32, -5, 3) | 0 | 6, 239, 5.5 |
| pol_clip_cased | 342 | 19, 339, 59 at (-31, -8, 5) | 0 | 2, 40, 4.0 |
| cradle_jaw_uni | 909 | 19, 278, 36 at (-14, -9, 17) | 0 | 4, 130, 3.5 |
| cradle_jaw_spring_uni | 1407 | 28, 301, 24 at (24, -1, 20) | 0 | 6, 216, 5.5 |

- **cradle_spine** (print frame, mm): sharp 306 at (0, 4, 3); 306 at (0, -4, 3); 306 at (0, 4, 7); 306 at (0, -4, 7); 40 at (66, 0, 20); 40 at (94, 0, 20); 29 at (80, 19, 14); 29 at (80, -19, 14). roofs 2331 mm2 span 9.6 at z 6.6; 29 mm2 span 1.0 at z 14.0; 29 mm2 span 1.0 at z 14.0.
- **cradle_jaw** (print frame, mm): sharp 42 at (-18, 1, 6); 42 at (-18, 1, 16); 41 at (-17, 1, 15); 41 at (-17, 1, 7); 20 at (-7, -21, 9); 20 at (-7, -21, 13); 17 at (-10, -14, 9); 17 at (-13, -11, 9). roofs 63 mm2 span 1.5 at z 15.8; 51 mm2 span 2.5 at z 8.8; 41 mm2 span 3.5 at z 8.8; 11 mm2 span 1.5 at z 13.4.
- **cradle_jaw_spring** (print frame, mm): sharp 30 at (32, -5, 6); 30 at (32, -5, 16); 26 at (31, -7, 7); 26 at (31, -7, 15); 22 at (21, -21, 11); 22 at (-6, -21, 11); 20 at (31, -20, 10); 20 at (27, -11, 10). roofs 80 mm2 span 5.5 at z 15.8; 33 mm2 span 3.5 at z 8.8; 33 mm2 span 2.5 at z 8.8; 25 mm2 span 2.5 at z 8.8; 11 mm2 span 1.5 at z 13.4.
- **pol_clip** (print frame, mm): sharp 59 at (-7, -5, 2); 35 at (-15, -5, 10); 30 at (10, 7, 16); 30 at (12, 5, 15); 25 at (12, -1, 18); 14 at (15, -5, 16); 12 at (13, -5, 22); 10 at (6, -2, 3). roofs 35 mm2 span 4.0 at z 30.1; 4 mm2 span 2.5 at z 15.0.
- **pol_ring** (print frame, mm): sharp 82 at (-0, 13, 2); 70 at (-0, 11, 1); 4 at (0, 12, 0); 4 at (-0, 12, 0); 4 at (-0, -12, 0); 4 at (0, -12, 0); 3 at (-12, 0, 0); 3 at (-12, -0, 0).
- **pol_retainer** (print frame, mm): sharp 71 at (0, -11, 1).
- **cradle_jaw_cased** (print frame, mm): sharp 48 at (-18, 1, 3); 48 at (-18, 1, 19); 47 at (-17, 1, 18); 47 at (-17, 1, 4); 21 at (-10, -17, 11); 21 at (-13, -14, 11); 20 at (-7, -24, 9); 20 at (-17, -23, 10). roofs 72 mm2 span 1.5 at z 19.1; 51 mm2 span 2.5 at z 8.8; 41 mm2 span 3.5 at z 8.8; 11 mm2 span 1.5 at z 13.4.
- **cradle_jaw_spring_cased** (print frame, mm): sharp 35 at (32, -5, 3); 35 at (32, -5, 19); 31 at (31, -7, 4); 31 at (31, -7, 18); 22 at (21, -24, 11); 22 at (-6, -24, 11); 20 at (31, -23, 10); 20 at (27, -14, 10). roofs 90 mm2 span 5.5 at z 19.1; 46 mm2 span 3.1 at z 20.0; 33 mm2 span 3.5 at z 8.8; 33 mm2 span 2.5 at z 8.8; 25 mm2 span 2.5 at z 8.8; 11 mm2 span 1.5 at z 13.4.
- **pol_clip_cased** (print frame, mm): sharp 59 at (-31, -8, 5); 35 at (-12, -8, 13); 35 at (-39, -8, 13); 34 at (38, 10, 17); 33 at (39, 9, 17); 30 at (33, -8, 19); 30 at (38, -6, 19); 30 at (39, -5, 19). roofs 35 mm2 span 4.0 at z 33.2; 4 mm2 span 1.8 at z 18.1.
- **cradle_jaw_uni** (print frame, mm): sharp 36 at (-14, -9, 17); 36 at (-14, -10, 16); 20 at (-3, -29, 9); 20 at (-4, -29, 13); 19 at (-7, -22, 10); 19 at (-14, -28, 10); 19 at (-10, -19, 10); 15 at (16, -29, 9). roofs 51 mm2 span 2.5 at z 8.8; 41 mm2 span 3.5 at z 8.8; 27 mm2 span 1.5 at z 17.3; 11 mm2 span 1.5 at z 13.4.
- **cradle_jaw_spring_uni** (print frame, mm): sharp 24 at (24, -1, 20); 22 at (17, -29, 11); 22 at (-10, -29, 11); 20 at (27, -28, 10); 20 at (23, -19, 10); 20 at (20, -22, 10); 15 at (28, -20, 17); 13 at (-17, -29, 9). roofs 82 mm2 span 5.5 at z 17.3; 33 mm2 span 3.5 at z 8.8; 33 mm2 span 2.5 at z 8.8; 32 mm2 span 1.3 at z 20.0; 25 mm2 span 2.5 at z 8.8; 11 mm2 span 1.5 at z 13.4.

## electronics

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| ebox_tray | 12851 | 64, 1726, 100 at (0, -48, 3) | 0 | 6, 175, 5.0 |
| ebox_lid | 10722 | 21, 986, 99 at (0, 49, 2) | 0 | 5, 72, 23.4 |

- **ebox_tray** (print frame, mm): sharp 100 at (0, -48, 3); 100 at (0, 48, 2); 100 at (0, 50, 4); 81 at (54, 0, 2); 81 at (-57, 0, 2); 81 at (-58, 0, 3); 81 at (57, 0, 3); 81 at (-58, 0, 3). roofs 49 mm2 span 5.0 at z 1.6; 49 mm2 span 5.0 at z 1.6; 33 mm2 span 1.8 at z 25.5; 15 mm2 span 2.4 at z 23.7; 15 mm2 span 0.6 at z 28.0; 14 mm2 span 2.4 at z 28.6.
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
| light_post | 835 | 48, 432, 91 at (24, -2, 17) | 0 | 2, 420, 7.2 |
| light_plate | 1472 | 43, 231, 17 at (7, 0, 5) | 0 | 0 |
| polariser_sleeve | 1427 | 12, 360, 80 at (0, 33, 2) | 0 | 4, 30, 3.1 |
| polariser_bezel | 1501 | 10, 128, 37 at (-0, 32, 0) | 0 | 1, 47, 3.8 |

- **light_foot** (print frame, mm): sharp 141 at (-22, 0, 6); 125 at (-20, 0, 7); 69 at (-11, 0, 35); 64 at (-10, 0, 3); 5 at (15, 1, 30); 5 at (15, -1, 30); 5 at (13, -2, 27); 5 at (13, 2, 27). roofs 7 mm2 span 1.3 at z 30.2.
- **light_post** (print frame, mm): sharp 91 at (24, -2, 17); 91 at (24, 2, 17); 29 at (-25, 0, 4); 16 at (-36, 0, 10); 10 at (-25, 0, 14); 9 at (-40, 8, 5); 9 at (-40, -8, 5); 6 at (-36, 8, 7). roofs 391 mm2 span 4.3 at z 16.9; 29 mm2 span 7.2 at z 3.4.
- **light_plate** (print frame, mm): sharp 17 at (7, 0, 5); 17 at (8, 0, 7); 14 at (18, 0, 5); 14 at (16, 0, 6); 8 at (12, 1, 25); 7 at (16, 10, 5); 7 at (16, -10, 5); 5 at (15, 9, 10).
- **polariser_sleeve** (print frame, mm): sharp 80 at (0, 33, 2); 80 at (0, -33, 2); 66 at (40, 0, 2); 66 at (-40, 0, 2); 10 at (-38, -30, 2); 10 at (-38, 33, 2); 10 at (38, -30, 2); 10 at (38, 33, 2). roofs 8 mm2 span 3.1 at z 2.0; 8 mm2 span 3.1 at z 2.0; 8 mm2 span 3.1 at z 2.0; 8 mm2 span 3.1 at z 2.0.
- **polariser_bezel** (print frame, mm): sharp 37 at (-0, 32, 0); 37 at (-0, 33, 0); 9 at (-38, -30, 2); 9 at (-38, 33, 2); 9 at (38, -30, 2); 9 at (38, 33, 2); 4 at (20, 31, 0); 4 at (-20, 31, 0). roofs 47 mm2 span 3.8 at z 0.4.

## pitch

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| cradle_arm_r | 5644 | 65, 1073, 81 at (-0, -80, 6) | 0 | 5, 124, 5.7 |
| cradle_arm_l | 5644 | 65, 1069, 81 at (0, -80, 6) | 0 | 5, 124, 5.7 |
| upright_drive | 19423 | 75, 1798, 188 at (-52, -0, 15) | 0 | 5, 138, 22.2 |
| upright_idle | 15676 | 68, 1241, 74 at (-70, 11, 15) | 0 | 7, 164, 22.2 |
| pl_sun | 144 | 4, 48, 19 at (2, -2, 10) | 0 | 0 |
| pl_planet | 310 | not scanned (1807 edges: gear/texture, check by eye) | 0 | 0 |
| pl_carrier | 1857 | 24, 344, 31 at (-4, 16, 7) | 0 | 0 |
| pl_carrier_cap | 1677 | 0, 0 | 0 | 0 |
| pl_ring_a | 1877 | not scanned (2616 edges: gear/texture, check by eye) | 0 | 1 |
| pl_ring_b | 4283 | not scanned (2650 edges: gear/texture, check by eye) | 0 | 4 |
| hall_home_pitch | 255 | 20, 145, 12 at (-1, -2, 6) | 0 | 2, 23, 1.1 |

- **cradle_arm_r** (print frame, mm): sharp 81 at (-0, -80, 6); 81 at (-0, -52, 6); 81 at (-0, -77, 3); 81 at (-0, -55, 3); 36 at (46, -28, 18); 36 at (26, -48, 18); 30 at (40, -80, 21); 30 at (-41, -80, 21). roofs 44 mm2 span 5.7 at z 21.8; 44 mm2 span 5.7 at z 21.8; 18 mm2 span 2.8 at z 22.5; 9 mm2 span 1.3 at z 45.2; 9 mm2 span 1.3 at z 15.2.
- **cradle_arm_l** (print frame, mm): sharp 81 at (0, -80, 6); 81 at (0, -52, 6); 81 at (0, -77, 3); 81 at (0, -55, 3); 36 at (-26, -48, 18); 36 at (-46, -28, 18); 30 at (-40, -80, 21); 30 at (41, -80, 21). roofs 44 mm2 span 5.7 at z 21.7; 44 mm2 span 5.7 at z 21.7; 18 mm2 span 2.8 at z 22.5; 9 mm2 span 1.3 at z 45.2; 9 mm2 span 1.3 at z 15.2.
- **upright_drive** (print frame, mm): sharp 188 at (-52, -0, 15); 74 at (64, 9, 15); 74 at (64, -9, 15); 70 at (-71, -0, 8); 70 at (-71, -0, 7); 69 at (75, 5, 19); 69 at (75, -5, 19); 58 at (76, 29, 15). roofs 105 mm2 span 22.2 at z 7.0; 8 mm2 span 1.5 at z 30.8; 8 mm2 span 1.5 at z 47.8; 8 mm2 span 1.5 at z 30.8; 8 mm2 span 1.5 at z 47.8.
- **upright_idle** (print frame, mm): sharp 74 at (-70, 11, 15); 74 at (-70, 21, 15); 70 at (70, 16, 8); 70 at (70, 16, 7); 54 at (-80, 35, 15); 54 at (-80, 41, 15); 54 at (-80, -9, 15); 54 at (-80, -3, 15). roofs 105 mm2 span 22.2 at z 7.0; 13 mm2 span 4.0 at z 6.0; 13 mm2 span 4.0 at z 6.0; 8 mm2 span 1.5 at z 30.8; 8 mm2 span 1.5 at z 47.8; 8 mm2 span 1.5 at z 30.8.
- **pl_sun** (print frame, mm): sharp 19 at (2, -2, 10); 19 at (2, 2, 10); 4 at (4, -0, 16); 4 at (4, 0, 16).
- **pl_carrier** (print frame, mm): sharp 31 at (-4, 16, 7); 31 at (24, -0, 7); 31 at (-4, -16, 7); 28 at (-5, 16, 8); 28 at (23, -0, 8); 28 at (-5, -16, 8); 22 at (-6, 16, 9); 22 at (22, -0, 9).
- **hall_home_pitch** (print frame, mm): sharp 12 at (-1, -2, 6); 12 at (4, -2, 6); 12 at (-1, 1, 6); 12 at (4, 1, 6); 10 at (0, -11, 10); 10 at (0, -12, 10); 10 at (0, 11, 10); 10 at (0, 12, 10). roofs 12 mm2 span 1.1 at z 9.8; 12 mm2 span 1.1 at z 9.8.

## polariser

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| pol_arm_post_uni | 1449 | 7, 94, 24 at (0, 32, 4) | 0 | 2, 45, 6.0 |
| pol_arm_bar_uni | 502 | 6, 104, 46 at (20, 6, 2) | 0 | 1, 118, 7.4 |

- **pol_arm_post_uni** (print frame, mm): sharp 24 at (0, 32, 4); 22 at (0, 33, 5); 17 at (0, 39, 7); 11 at (6, 43, 4); 11 at (-6, 43, 4); 4 at (8, 37, 7); 4 at (-8, 37, 7). roofs 22 mm2 span 6.0 at z 4.0; 22 mm2 span 6.0 at z 4.0.
- **pol_arm_bar_uni** (print frame, mm): sharp 46 at (20, 6, 2); 44 at (19, 12, 2); 4 at (-6, 4, 2); 4 at (-9, 1, 2); 4 at (-23, 15, 2); 4 at (-29, 15, 2). roofs 118 mm2 span 7.4 at z 2.4.

## turntable

| Part | Bed contact mm2 | Sharp inside edges (count, total mm, longest) | Flat-topped horizontal holes | Overhang/bridge faces (count, mm2, widest span) |
|---|---|---|---|---|
| yaw_housing | 4994 | 26, 612, 75 at (-12, -30, 4) | 0 | 9, 211, 2.7 |
| yaw_pinion | 357 | not scanned (1646 edges: gear/texture, check by eye) | 0 | 0 |
| platter_hub_gear | 4627 | not scanned (5586 edges: gear/texture, check by eye) | 0 | 10 |
| socket_boss | 2014 | 29, 373, 110 at (-18, -0, 7) | 0 | 7, 671, 24.3 |
| platter_disc | 11245 | not scanned (6926 edges: gear/texture, check by eye) | 0 | 0 |
| platter_inlay | 3089 | not scanned (6312 edges: gear/texture, check by eye) | 0 | 0 |
| platter_disc_250 | 37450 | not scanned (27474 edges: gear/texture, check by eye) | 0 | 0 |
| platter_inlay_250 | 10574 | not scanned (26858 edges: gear/texture, check by eye) | 0 | 0 |
| yaw_mesh_jig | 787 | 0, 0 | 0 | 0 |
| holder_hex_key | 445 | 34, 310, 72 at (-13, -0, 9) | 0 | 4, 49, 5.5 |
| yaw_switch_mount | 549 | 28, 246, 21 at (1, 5, 10) | 0 | 6, 147, 7.5 |

- **yaw_housing** (print frame, mm): sharp 75 at (-12, -30, 4); 46 at (26, -20, 33); 46 at (26, -20, 11); 46 at (-26, -20, 33); 46 at (-26, -20, 11); 38 at (-24, -35, 28); 38 at (-24, -5, 28); 38 at (24, -35, 16). roofs 74 mm2 span 1.6 at z 11.0; 73 mm2 span 1.6 at z 11.0; 12 mm2 span 2.7 at z 1.8; 10 mm2 span 1.1 at z 23.8; 10 mm2 span 1.1 at z 23.8; 10 mm2 span 1.1 at z 23.8.
- **socket_boss** (print frame, mm): sharp 110 at (-18, -0, 7); 76 at (-12, -0, 9); 20 at (-26, 7, 3); 20 at (18, 12, 3); 20 at (-3, -24, 3); 8 at (-14, -4, 7); 8 at (4, 14, 7); 8 at (10, -10, 7). roofs 464 mm2 span 24.3 at z 9.0; 45 mm2 span 11.7 at z 7.2; 45 mm2 span 8.8 at z 7.1; 45 mm2 span 6.2 at z 7.1; 24 mm2 span 6.5 at z 3.2; 24 mm2 span 6.5 at z 3.2.
- **holder_hex_key** (print frame, mm): sharp 72 at (-13, -0, 9); 63 at (-11, -0, 10); 14 at (0, 2, 26); 14 at (0, -3, 26); 14 at (-3, 2, 26); 14 at (-4, -0, 26); 14 at (-3, -3, 26); 6 at (2, -0, 22). roofs 14 mm2 span 2.7 at z 2.0; 14 mm2 span 5.5 at z 2.0; 14 mm2 span 4.9 at z 2.0; 8 mm2 span 1.3 at z 29.2.
- **yaw_switch_mount** (print frame, mm): sharp 21 at (1, 5, 10); 21 at (8, 5, 10); 17 at (3, -7, 4); 14 at (-5, -0, 4); 12 at (-9, -3, 1); 12 at (12, 7, 1); 12 at (-14, -5, 1); 12 at (12, 7, 4). roofs 51 mm2 span 7.5 at z 4.0; 34 mm2 span 7.5 at z 4.0; 23 mm2 span 6.0 at z 4.0; 22 mm2 span 4.3 at z 5.0; 8 mm2 span 1.3 at z 28.0; 8 mm2 span 1.3 at z 28.0.

