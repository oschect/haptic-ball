# haptic-plush case

Case for the USB-only milled board (`hardware/pcb-usb`, rev U1). Two printed parts:

- `ors_enclosure_stl/haptic-plush-case-base.stl`: holds the board on rails under its edges. USB-C opening on the left end, a notch for the FSR lead on the right end.
- `ors_enclosure_stl/haptic-plush-case-lid.stl`: snaps on, clamps the board down with two ribs along its long edges, and holds the coin motor in a ring on its inner face.

Outside size, closed: about 61 × 35 × 18 mm.

The source is `haptic-plush-case.scad`. Change the parameters at the top and re-export:

```bash
openscad -D 'part="base"' -o ors_enclosure_stl/haptic-plush-case-base.stl haptic-plush-case.scad
openscad -D 'part="lid"' -o ors_enclosure_stl/haptic-plush-case-lid.stl haptic-plush-case.scad
```

## Before printing

- **Motor size.** The ring is sized for a 12 mm coin motor (`motor_d = 12`). If yours is 10 mm, set `motor_d = 10` and re-export.
- **XIAO height.** The case assumes the XIAO sits on a standard 2.5 mm header spacer, so its USB-C centre is 6.7 mm above the bottom of the board. Check this on your assembled board. If it differs by more than about 1 mm, change `usb_z`.
- **Plug room.** There are 9 mm past the JST bodies for the mated plugs and wire bends (`plug_room`). Check with your real plugs.

## Print settings

PLA or PETG, 0.4 mm nozzle, 0.2 mm layers, 3 walls, 15 to 20 % infill, no supports. The STLs are already oriented: base open side up, lid inner face up.

## Assembly

1. Trim the XIAO and JST pins under the board to about 1.5 mm. The floor sits 3.5 mm below the board, and D1 already hangs 2.6 mm.
2. Peel the backing off the coin motor and stick it in the lid's ring, lead pointing out through the gap toward the JST end. A drop of hot glue keeps it from working loose.
3. Stick the XIAO's Wi-Fi antenna flat on the inside of a long wall, away from the motor, and plug it in.
4. Drop the board into the base, USB-C end first against the opening.
5. Plug the motor into J2. Plug the FSR into J3 and lay its lead in the notch on the right end.
6. Press the lid on until both sides click. Open it with a coin in the slot on the front edge.

If the board rattles when the motor runs, add a dab of hot glue between a board corner and a rail.
