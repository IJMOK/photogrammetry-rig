# Assembly

How the printed parts go together. Hardware per part is in
[`cad/parts.csv`](../cad/parts.csv), and the totals are in [bom.md](bom.md).
Print orientation and plates are in [print-guide.md](print-guide.md).

Heat-set inserts: push them in with the iron at about 220 °C, square to the
face, until they sit 0.2 mm below flush. Let them cool before loading them.

## 1. Turntable (yaw)

The housing's side bosses are plain M3 clearance holes now (9 Dec): the
inserts are in the cradle arms, and the screws go in from inside the housing.

Yaw home: the **hall** (A3144 in the deck, magnet in the gear) is the
chosen sensor (19 Dec 2026); the **microswitch** (KW11-3Z on
`yaw_switch_mount`, pressed by the gear's fin) stays as the alternative.
The gear has the magnet pocket and the fin either way. See
[5. Home sensors](#5-home-sensors) for polarity and wiring.

1. **Microswitch only:** fit 2 inserts in `yaw_switch_mount`'s wall plate.
   Hold the plate against the outside of the housing's −X wall and fix it
   with 2× M3×10 countersunk from inside; the heads sit flush. Do this
   **before the yaw motor goes in**: the motor covers the screw heads.
2. **Hall only:** bend the A3144's legs down 90°, close to the body. Lay it
   **face up** (branded face) in the deck pocket, legs down through the slot
   into the housing. Glue the magnet into the pocket under the hub gear
   (polarity: see section 5).
3. Press the two 608s into the hub gear from below until they stop on the lip,
   with a thin smear of retaining compound (e.g. Loctite 641) on the seats.
4. Fit 3 inserts in the hub flange.
5. **Motor first.** Fix the yaw motor under the deck with 4× M3×8 button head
   + M3 washer through the slots. Leave the screws **loose**. The pinion is not
   on yet.
6. **Set the mesh with the jig.** Put the M8×45 bolt through the deck (head up,
   nyloc underneath) **without washers**. Lay `yaw_mesh_jig` on the deck, its
   large hole over the bolt and its small hole over the motor shaft. This holds
   the motor exactly the gear centre distance from the axle. Tighten the 4
   motor screws, then remove the jig (and the bolt, if you need it out to add
   the washers).
7. Put 2× 1.6 mm M8 steel washers on the deck over the axle, then the hub on
   top, with the bolt head-up through the hub's bearings, the washers, the deck
   and a nyloc underneath. Tighten until the hub turns freely with no rock.
8. **Pinion.** Slide it onto the motor's D-shaft from above, with the M3 nut in
   the collar trap (nut **corners up**) and the M3×6 grub onto the flat. The
   pinion's bottom must sit level with the hub gear's bottom: lay one of the
   1.6 mm washers on the deck beside it as a feeler. Tighten the grub, then
   turn the platter by hand through a full turn: it should be smooth
   everywhere.
9. **Microswitch only:** M3 nuts into the two traps under the mount's
   platform. Lay the KW11-3Z on the platform, roller towards the axis, and
   fix it with 2× M3×16 down through the switch and the radial slots into the
   nuts. Slide it along the slots until the fin's lobe **just presses** the
   roller, then tighten. Turn the gear by hand through a full turn: it should
   click at the lobe and be clear everywhere else. Do this before the disc
   goes on: the disc covers the switch.
10. Disc: 3× M3×12 through `socket_boss` and the disc into the hub inserts.
11. Holder: insert + M3×10 thumbscrew; the hex key goes in and the screw
    holds it. Push the plug into the disc socket and twist about 45° until it
    clicks.

For yaw-only scans, the housing stands on the table on its own.

### Holders

The holders all have the same bayonet plug and twist into the disc's socket
about 45° until they click.

- `holder_clamp` is a **push-in** tweezer clamp, with no tabs. Push a card or
  leaf straight down between the two prong tips: the prongs spring open and
  grip it on their pads. Pull it out to release. Its grip band is 52.5-60.5 mm
  above the plug's bottom, so a card's centre lands near the pitch axis. It
  must be PETG: PLA would crack.
- `collet_collar` takes M3×16 + an M3 nut (teardrop hole, nut pocket vertex up)
  and fits all three collets.

## 2. Camera post

1. Screw the rail to the base board, or leave it loose for yaw-only.
2. Slide an M4 nut into the rail's T-channel from an end. Put the carriage on
   the rail, then M4×16 down through the carriage (head in a knob) into the
   nut.
3. Column: 2 inserts in its foot. Push it into the carriage boss and fix it
   with 2× M3×10.
4. Head block: M4 nut into the back pocket, M4×20 with a knob through it
   (height lock). Slide it onto the column.
5. Arca: the clamp body is built into `head_block` (there is no tilt joint).
   Drop an M4 nut into the clamp's slot from the top, then M4×40 with a knob
   through the jaw into it. Try the test plate.

Height for the full rig: the camera axis about 104 mm above the base board puts
the Pixel lens level with the object (`head_z`). For yaw-only, use about 76 mm.

## 3. Cradle and phone

Cradle v2 (8 Dec): the phone drops in from the top and a printed spring holds it.

1. Slide an M4 nut into each end of the spine's channel. Fit the fixed jaw
   (camera end, +X) and the spring jaw's anchor block (USB end), each with an
   M4×14 and a knob, loosely.
2. Set it once for the phone. Push the phone (back towards the object; the bare
   8a goes buttons edge UP, the cased 8a buttons edge down) into the fixed jaw,
   slide it until the main lens is level with the **lens mark** (the groove on
   both sides of the spine, over the dovetail) and tighten that knob. Slide the
   spring jaw's anchor in until the jaw touches the phone, then 2 mm more,
   so the zigzag closes a little. Tighten the anchor knob.
   *Spring preload (wave 3):* the jaw's spring is a printed zigzag of 10
   upright flexure strips. The design preload is 2 mm (about 4.5 N), and there
   is 5 mm of travel to the hard stop, where the slits close. So slide the
   anchor until the jaw just touches the phone, then 2 mm more (not much
   beyond that), and tighten. Drop-in then leaves 3 mm of spare travel.
3. Use: pull the thumb tab on the spring jaw outwards, drop the phone into
   both U-channels, and let go.
4. Landscape only: there is no portrait plate (it put the lens ~60 mm off the
   yaw axis). Turn the object on the holder instead.
5. Polariser: cut a 22 mm film disc and drop it into `pol_ring`'s seat. Push the
   ring into `pol_clip`'s housing from the object side, then press
   `pol_retainer` in from the phone side; its flange keeps the ring in. Hook the
   clip over the phone's top long edge and slide it along until the ring sits
   over the main lens. Turn the ring by its knurls to cross the polarisers.
6. Dovetail into the clamp, jaw tight.

### Any phone: universal jaws

`cradle_jaw_uni` + `cradle_jaw_spring_uni` fit phones 140-170 mm long, 64-80 wide and 7-12 thick
(case on or off) on the same spine, in place of the per-phone jaws. The phone's **back** rests on the
back lips (the same plane for every phone, so the rail scale stays right); a sprung front leaf presses
it there.

1. Fit them like the per-phone jaws (M4 + knob each, nuts in the channel).
2. Put the phone in **lens edge down** unless its lens is near the middle of the edge: the sleeve's
   lowest stop leaves the lens ~4 mm above the tilt axis for a lens near the top edge, and it can't go
   lower. Lens edge down, you raise the column instead (up to ~75 mm).
3. Slide the phone and both jaws until the main lens is over the lens mark, tighten the fixed jaw,
   then set the spring jaw's anchor about 2 mm past touching, as above.
4. Push the phone in from the top: the leaf's flared top guides it; it opens 7 → 12 mm.
5. Any USB-C cable goes through the tall slot in the spring jaw's end wall.
6. Measure the phone first (length, width, thickness, the main lens's distance from the top and side
   edges) and add a `cad/phones/<name>.json` if you want the CAD and `scan.py plan` to know it.

### Universal polariser arm

For any phone in the universal jaws (alternative to `pol_clip`, which only fits one phone).
Parts: `pol_arm_post_uni` + `pol_arm_bar_uni` (PETG black), the same `pol_ring` + `pol_retainer` + film disc, 4x M3x10, 2 M3 washers, 2 M3 nuts.

1. Heat-set the two M3 inserts in `cradle_jaw_uni`'s -Y face (already modelled).
2. Bolt the post's foot to them with 2x M3x10.
3. Drop the two M3 nuts into the groove on the bar's back (+Y) face. Lay the bar behind the post's upright (bar's back towards the phone).
   Push an M3x10 with a washer through each of the post's vertical slots and the bar's slot into the nuts. Leave them loose.
4. Film in the ring, ring into the bar's housing from the front, retainer in from behind (as with the clip).
5. Set: slide the bar until the ring is centred on the main lens (side to side), slide the pair up or down the post (height), tighten both bolts.
   The ring must clear the camera bar by 1 mm or more; turn the knurls to cross the polarisers.
Range: lens 8-35 mm from the phone's +X end, lens height 8-75 mm above the phone's lower edge. Film sits ~6.5 mm in front of a 3 mm camera bar,
so use **1.5× zoom or more** with the arm (at 1× the photo corners can darken); the clip is fine at 1×.

## 4. Pitch stage

Order matters: build the gearbox on the upright before the cradle goes in.

1. **Base board.** Rout it from 12 mm ply on the PrintNC: see
   [base-board.md](base-board.md). Each upright, the camera rail, both light
   feet and the electronics box drop into a 2 mm locating pocket, so they're
   square and in the right place with no measuring. Stand each part in its
   pocket, drill 3 mm pilots through its screw holes, then fit the wood
   screws (uprights 4×20, rail 3.5×16, light feet 4×14, box tabs 4×12 pan head).
   The cables lie in the channels in the **top** face, and printed
   `cable_clip`s screw over them: each clip's two feet sit flush in a pair of
   round seats beside the channel, held by 2× 3.5×12 countersunk wood screws
   (they stop short of the underside: never through). See
   [base-board.md](base-board.md).
2. **Uprights.** Press two 608s into each upright, one from each face; they
   stop on the middle lip. Put a 1.6 mm M8 steel washer between the inner
   races (it is the stop: each 608 then stands 0.1 mm proud). Retaining
   compound on the seats. Fit 4 inserts in the drive upright's outer face
   (ring half A's screws) and 2 in the idle upright's switch bracket.
   Fit 4 inserts in `pl_ring_a`'s split face (the face with the lip, at
   45° between its screw holes): ring half B screws into these.
   **Arms:** 2 inserts in each arm's root pad (the face that meets the
   housing). For the pitch hall, glue the magnet into the pocket in
   `cradle_arm_l`'s leg (the idle side; `_r` has the same pocket, unused),
   polarity tested first (section 5).
3. **Drive side.** The pivot bolt's head is captive in the carrier, and its
   nut is captive in the arm. So the arm is screwed onto the bolt while the
   carrier can still be held: before the planets, ring half B and the motor.
   0. **Planet pins.** Three 6×20 steel dowels (6×24 also fits), or three
      printed `pl_pin` stand-ins. Each pin is held at both ends: in the
      carrier's blind hole and through the cap. Clamp the carrier and cap
      together, lined up on the pins' positions, and run a 6.0 mm drill
      through the holes on a drill press so both are straight and in line.
      Press the pins into the carrier (a vice with soft jaws), square to the
      plate. Then **ream each planet's bore** by hand with a 6 mm drill bit:
      as printed they're a little tight on steel pins; reamed, the test gears
      (13 Dec) spun freely with no lash. Ream too if you use the printed `pl_pin`s
      (they print at about 6.0).
   1. Bolt: M8×35 head into the hex pocket in the carrier's centre, thread
      pointing inwards (towards the platter).
   2. Ring half A goes against the upright's outer face, with the carrier
      inside it and the bolt through the bearings. Fix it with 4× M3×20
      socket caps through the holes at 0/90/180/270° into the upright's
      inserts; the heads sit in shallow seats and stand 2.6 mm proud
      (ring half B has pockets for them). Don't overtighten: each screw has
      about 5.7 mm of thread in a 6 mm insert hole.
   3. Put a 1.6 mm M8 steel washer between the carrier and the bearing's
      inner race, and a drop of medium thread-locker on the bolt thread. Drop
      an M8 nut into the drive arm's hex pocket (from above, with the arm
      lying so the pocket faces up). Spin the arm onto the
      bolt from the inside while you hold the carrier by its two rim flats.
      Tighten it using the arm as a lever. The stack clamps solid: carrier,
      bearing inner races, arm. Its angle doesn't matter yet.
   4. Planets: the three 18T planets go on the pins. They should spin
      freely with very little rock (0.15 mm clearance). Run a 6 mm drill
      through by hand to clear the print seam if one is tight.
   5. Sun: push it onto the pitch motor's shaft, flat to the grub, about
      0.5 mm off the motor boss, and **tighten the M3×4 grub here on the
      bench** (there is no nut trap; the grub self-taps a pilot hole). Later,
      to reach it, turn the sun until the grub faces the 6 mm access hole in
      ring half B.
   6. Ring half B goes on from the outside, twisting as it meshes with the
      planets' herringbone teeth. Turn it a tooth at a time until it closes
      flat on half A.
   7. Carrier cap: press it onto the pin tips until it sits flush with them;
      a drop of CA on each pin tip if it is loose.
   8. Motor onto ring B: 4× M3×8. The sun slides in among the planets.
   9. Ring half B: pick the support out of its 4 motor-face counterbores,
      the motor boss recess and the 6 mm grub access hole (the 19 Dec plate
      is sliced with normal supports; ring half A has some in the 1.2 mm
      recess on its upright face, clear that before step 2). Poke through
      the 0.2 mm skin at the bottom of each counterbore (3 mm drill or a
      scriber), then 4×
      M3×20 socket caps from the counterbores into ring half A's inserts
      (heads 5 mm below the face, about 5 mm of thread).
4. **Idle side.** Drop an M8 nut into the idle arm's pocket from above (lay
   the arm so the pocket faces up). Sit an **M8×40** head in the
   `counterweight`'s hex pocket (no washer: the arm's small boss bears on the
   bearing's inner race). Push it from the outside through the idle upright's
   bearings, arm pointing **straight up** with the cradle level. Tighten it
   into the cradle arm while you hold the arm. The counterweight now turns
   with the cradle.
   **Weights:** an M8×80 through the counterweight's top hole, head on the
   upright side, carries a stack of M8×30×1.5 steel penny washers, held by a
   nyloc. About 40 washers (300 g) cut the worst holding torque from 0.78 to
   0.50 N·m (`python tools/cad.py balance`). Add or remove washers until the
   cradle, drivers off, drifts only slowly from +90°. Don't make it top-heavy:
   it should still hang level.
   **Tilt marks:** the idle upright's outer face has scribed ticks just under
   its top edge at −15, **0 (long)** and +15°. Read
   them against the counterweight arm's +Y (camera-side) edge. After homing,
   go to pitch 0 and check that edge sits on the long tick. If not, jog until
   it does and send `level` (serial) / `level_here` (web), which rewrites
   `pitch_home_deg` (no re-home needed).
5. **Join.** Stand the turntable between the two uprights (the uprights are
   still loose) and bolt each arm to the housing with 2× M3×14 from
   **inside** the housing, through the side bosses into the arm's inserts.
   Reach in from the open underside with a short hex key.
6. **Base.** With the cradle level, screw both uprights to the board
   (4 wood screws each). Check the cradle swings freely by hand from −45° to
   +90° before powering anything.
   **Pitch stop.** Stick a 2 mm self-adhesive rubber bumper (8–10 mm round)
   on the underside of `pitch_stop`. Screw the block to the idle upright's
   bracket, beyond the switch, with 2× M3×14 into the 2 inserts. The leg
   touches the rubber at 91.6°, just past the firmware's 91° cap. Even with
   the rubber squashed flat the block stops it at about 92.8°, before the
   KW11-3Z body (93.1°).
7. **Home (choose one).**
   - **Microswitch:** screw the KW11-3Z to the idle upright's bracket
     (2× M3×16 into the inserts), roller hanging down. Tilt the cradle to
     +90° (platter facing the camera). The idle arm's leg face should just
     press the roller. Bend the lever if it doesn't. Wire COM + NC to J4.
   - **Hall:** the A3144 goes **face down** (branded face) in
     `hall_home_pitch`'s shaft, on the 0.4 mm skin, legs bent 90° up out of
     the top; the solder joints sit in the pocket at the top. Screw the
     carrier to the bracket with 2× M3×16 into the inserts. At +90° its
     underside clears the leg face (and magnet) by about 1.5 mm.

### Cable routing (cable ties)

Use ties up to 4.8 mm wide (3.6 mm is ideal). Every tie point is a pair of
slots: the tie goes in one slot, round the cable, and out the other. Where a
tie's band crosses a face that something moves past, it sits in a shallow
groove, so it stays below that face.

- **Pitch motor (drive upright).** From the motor, take the cable down the
  upright's outer face along its **−Y edge** (the side away from the camera).
  There are tie points at 4 heights. At the foot, run it off the −Y end into
  the base channel.
- **Pitch home (idle upright).** Take the cable from the switch or hall down
  the idle upright's −Y edge. There are 5 tie points, the top one just above
  the axis. Then into the other base channel.
- **Yaw motor + yaw home (across the tilt axis).**
  1. Both cables leave the housing through the slot in its back wall.
  2. They run along the inside of `cradle_arm_l`'s C-channel, with 2 tie
     points through the web.
  3. They go through the 8 mm hole in the web near the leg, then up the leg's
     flat **+Y face** (camera side), with 2 tie points.
  4. They leave the leg about 28 mm below the pivot and loop up into the
     **open slot in the idle upright above the axis** (+Y side). The leg never
     sweeps that region at any pitch.
  5. Tie them in the slot, then run them across the outer face to the −Y
     edge and down with the pitch-home cable.
  6. Leave about **150 mm of cable** between the last leg tie and the
     upright slot. At +90° the cable wraps round under the pivot boss and
     needs about 140 mm. At −45° it needs only 66 mm, so the spare makes a
     loop on the camera side; keep it short of the platter. Jog the full
     −45…+90° range with the cables tied and watch that the loop doesn't
     snag or pull tight.
- **Base.** The cables lie in the top-face channels under the `cable_clip`s,
  then go into the box's side wall slot.

About 16 ties in all, including the 2 on the housing's yaw switch notch.

## 5. Home sensors

Both axes home on an **A3144 hall + 6×3 mm magnet** (decided 19 Dec 2026). The
KW11-3Z microswitch is still drawn as an alternative on either axis.

**Magnet polarity.** The A3144 switches on only when a **south** pole faces
its branded face (the bevelled one with the marking). Test before gluing:
power the sensor and hold the magnet over it, then flip the magnet and try
again. Either plug it into the board and watch `status` (`home_switch` for
pitch, `yaw_home_switch` for yaw, with the hall settings below), or on the
bench put 5 V on VCC, GND on GND and an LED + 1 kΩ from 5 V to OUT: the LED
lights on the south pole. (A meter alone reads nothing: OUT is open
collector.) Mark the face that works, then glue the magnet in that way up
with a drop of CA or epoxy, flush with the surface.

**Wiring.** A3144 pins, branded face towards you, legs down: VCC, GND, OUT.
That isn't the header order, so make up the lead rather than plugging
straight in:

| Axis | Header | Pins (left to right) | Hall | KW11-3Z |
|---|---|---|---|---|
| Pitch | J4 | GND, IO19, 5V | OUT → IO19, VCC → 5V, GND → GND | COM + NC to IO19 + GND, 5V unused |
| Yaw | J7 | GND, IO21, 5V | OUT → IO21, VCC → 5V, GND → GND | COM + NC to IO21 + GND, 5V unused |

**Firmware settings** (`set <name> <value>`, see [firmware.md](firmware.md)):

| Setting | Hall | KW11-3Z (NC) |
|---|---|---|
| `home_high_trig` (pitch) | 0 (default) | 1 |
| `yaw_home` | 1 (default) | 1 |
| `yaw_home_high` | 0 (default) | 1 |

Set `yaw_home` 0 if yaw has no home sensor fitted.

## 6. Lights

Screw the feet down at about ±45° on the camera side, about 220 mm from the
yaw axis (4× 4×14 wood screws each). Post into the foot, with the thumbscrew
locking height and pan. The post sits **+15 mm** above the bore floor at
nominal; the range is −15 to about +8 mm before the thumbscrew reaches the end
of the tube.
Plate onto the post's teeth: M4×25 + nut + knob. Light onto the plate:
1/4"-20 × 3/8" from below. Film frame over the front.

## Electronics box

The power panel is on the box's −Y wall (the side away from the camera), in a
bay in front of the board; the E-stop is in the lid over that bay.

1. **Board:** 4 inserts in the bosses, board copper side down, 4× M3×8.
   4 inserts in the corner posts for the lid. The two tabs take 4×12 pan head
   wood screws into the base board.
2. **Jack** (`12V`): from outside, flat on the thread at the top; nut inside.
   **Rocker** (`O/I`): snap it in from outside (the wall is thinned to 1.8 mm
   inside for its clips).
3. **12 V:** jack centre pin (+) → rocker → J1 +12V (top pin); jack sleeve →
   J1 GND. Run the pair along the bay and up the gap left of the board into
   J1's wire entries. Keep the 3 A blade fuse in the PSU lead.
4. **E-stop** (`STOP`): a 22 mm 2-pole button through the lid from the top
   (hole 22.5, with a small notch toward +Y to stop it turning), nut on the
   boss underneath. Wiring summary: pole 1 (NC) breaks the +12 V lead between
   the fuse and J1; pole 2 (NC) goes to J5 (IO18, GND) with a 2-pin Dupont
   lead, over the ESP32 under the lid. Pressed (or a broken wire) = stop. Full
   detail in [wiring.md](wiring.md).
5. Motor leads out through the left slot, USB on the right, sensor leads
   through the top-edge slot. Lid on with 4× M3×8.

## 7. First power-up

See [wiring.md](wiring.md) and [firmware.md](firmware.md). Check 12 V
polarity and the 5 V buck output before the ESP32 goes in. Then:
- jog yaw;
- home pitch with a hand near the switch (and yaw, if `yaw_home` is on);
- run the `quick` profile with the phone paired.
