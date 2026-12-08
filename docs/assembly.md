# Assembly

How the printed parts go together. Hardware per part is in
[`cad/parts.csv`](../cad/parts.csv), and the totals are in [bom.md](bom.md).
Print orientation and plates are in [print-guide.md](print-guide.md).

Heat-set inserts: push them in with the iron at about 220 °C, square to the
face, until they sit 0.2 mm below flush. Let them cool before loading them.

## 1. Turntable (yaw)

1. Fit 4 inserts in the housing's side bosses (two each side). They are for
   the cradle arms.
2. Press the two 608s into the hub gear from below until they stop on the lip.
3. Fit 3 inserts in the hub flange.
4. Fit the pinion to the yaw motor's D-shaft: M3 nut in the collar trap, M3×4
   grub onto the flat. Leave about 1 mm between the pinion and the motor face.
5. Fix the motor under the deck: 4× M3×10 through the slots, finger tight.
6. Put the M8×45 bolt head-up through the hub's bearings. Add a washer, then
   the deck and the axle boss, then a nyloc underneath. Tighten until the hub
   turns freely with no rock.
7. Slide the motor along its slots until the gears mesh with a hair of
   backlash. Tighten the 4 screws, then turn the platter by hand through a
   full turn: it should be smooth everywhere.
8. Disc: 3× M3×8 through the disc into the hub inserts.
9. Holder: insert + M3×10 thumbscrew; the hex key goes in and the screw
   holds it. Push the plug into the disc socket and twist about 45° until it
   clicks.

For yaw-only scans, the housing stands on the table on its own.

## 2. Camera post

1. Screw the rail to the base board, or leave it loose for yaw-only.
2. Slide an M4 nut into the rail's T-channel from an end. Put the carriage on
   the rail, then M4×16 down through the carriage (head in a knob) into the
   nut.
3. Column: 2 inserts in its foot. Push it into the carriage boss and fix it
   with 2× M3×10.
4. Head block: M4 nut into the back pocket, M4×20 with a knob through it
   (height lock). Slide it onto the column.
5. Tilt: M4 nut in the head block ear's outer pocket, M4×25 with a knob from
   the clamp side through both ears. The teeth lock every 15°. It tilts down
   only: the column blocks tilting up.
6. Arca: drop an M4 nut into the clamp's slot from the top, then M4×40 with a
   knob through the jaw into it. Try the test plate.

Height for the full rig: tilt axis about 104 mm above the base board puts
the Pixel lens level with the object (`head_z`). For yaw-only, use about 76 mm.

## 3. Cradle and phone

Cradle v2 (8 Dec): the phone drops in from the top and a printed spring holds it.

1. Slide an M4 nut into each end of the spine's channel. Fit the fixed jaw
   (camera end, +X) and the spring jaw's anchor block (USB end), each with an
   M4×16 and a knob, loosely.
2. Set it once for the phone. Push the phone (in its case, buttons edge down,
   back towards the object) into the fixed jaw and tighten that knob. Slide the
   spring jaw's anchor in until the jaw touches the phone, then about 3 mm more,
   so the zigzag closes a little. Tighten the anchor knob.
3. Use: pull the thumb tab on the spring jaw outwards, drop the phone into
   both U-channels, and let go.
4. Portrait: 2 inserts in the spine's +X end, then `cradle_portrait` on with
   2× M3×10. Clamp that plate instead and the cradle stands upright, with the
   phone standing in the fixed jaw.
5. Polariser: cut a 20 mm film disc and drop it into `pol_ring`'s seat. Push the
   ring into `pol_clip`'s housing from the object side, then press
   `pol_retainer` in from the phone side; its flange keeps the ring in. Hook the
   clip over the phone's top long edge and slide it along until the ring sits
   over the main lens. Turn the ring by its knurls to cross the polarisers.
6. Dovetail into the clamp, jaw tight.

## 4. Pitch stage

Order matters: build the gearbox on the upright before the cradle goes in.

1. **Base board.** Rout it from 12 mm ply on the PrintNC: see
   [base-board.md](base-board.md). Each upright, the camera rail, both light
   feet and the electronics box drop into a 2 mm locating pocket, so they're
   square and in the right place with no measuring. Stand each part in its
   pocket, drill 3 mm pilots through its screw holes, then fit the 4×20 wood
   screws. The cables run in the underside channels to the box.
2. **Uprights.** Press two 608s into each upright, one from each face; they
   stop on the middle lip. Fit 4 inserts in the drive upright's outer face
   (ring bolts) and 2 in the idle upright's switch bracket.
3. **Drive side.** The pivot bolt's head is captive in the carrier, and its
   nut is captive in the arm. So the arm is screwed onto the bolt while the
   carrier can still be held: before the planets, ring half B and the motor.
   1. Bolt: M8×35 head into the hex pocket among the carrier's pins, thread
      pointing inwards (towards the platter).
   2. Ring half A goes against the upright's outer face, with the carrier
      inside it and the bolt through the bearings. Two M3×40 hold it loosely
      for now.
   3. Drop an M8 nut into the drive arm's hex pocket. Spin the arm onto the
      bolt from the inside while you hold the carrier's pins with pliers.
      Tighten it using the arm as a lever. The stack clamps solid: carrier,
      bearing inner races, arm. Its angle doesn't matter yet.
   4. Planets: the three 18T planets go on the pins.
   5. Sun: M3 nut in its collar trap, M3×4 grub. Push it onto the pitch
      motor's shaft, flat to the grub, about 0.5 mm off the motor boss.
   6. Ring half B goes on from the outside, twisting as it meshes with the
      planets' herringbone teeth. Turn it a tooth at a time until it closes
      flat on half A.
   7. Carrier cap: on the pin tips, 3× M3×10 screwed straight into the pins.
   8. Motor onto ring B: 4× M3×8. The sun slides in among the planets.
      Tighten the grub through the gap between the cap and ring B.
   9. All 4× M3×40 through both ring halves into the upright inserts.
4. **Idle side.** Drop an M8 nut into the idle arm's pocket. Push an
   M8×35 + washer from the outside through the idle upright's bearings, and
   tighten it into the arm while you hold the arm.
5. **Join.** Stand the turntable between the two uprights (the uprights are
   still loose) and bolt each arm to the housing's side bosses with
   2× M3×12. The arms' root pads leave the screw heads reachable from
   outside.
6. **Base.** With the cradle level, screw both uprights to the board
   (4 wood screws each). Check the cradle swings freely by hand from −45° to
   +90° before powering anything.
7. **Home switch.** Screw the KW11-3Z to the idle upright's bracket (2× M3×16
   into the inserts), roller hanging down. Tilt the cradle to +90° (platter
   facing the camera). The arm's top edge should just press the roller.
   Bend the lever if it doesn't. Wire COM + NC to the board's HOME input.

## 5. Lights

Screw the feet down at about ±45° on the camera side, about 220 mm from the
yaw axis. Post into the foot, with the thumbscrew locking height and pan.
Plate onto the post's teeth: M4×25 + nut + knob. Light onto the plate:
1/4"-20 × 3/8" from below. Film frame over the front.

## 6. First power-up

See [wiring.md](wiring.md) and [firmware.md](firmware.md). Check 12 V
polarity and the 5 V buck output before the ESP32 goes in. Then:
- jog yaw;
- home pitch with a hand near the switch;
- run the `quick` profile with the phone paired.
