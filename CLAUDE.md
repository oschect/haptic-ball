# CLAUDE.md: haptic-ball

Two Squishmallow plushies (3.5"), each with a XIAO ESP32-C3, an FSR 402 and an ERM vibration motor. Squeezing the marked spot on one buzzes the other over MQTT. Firmware is MicroPython. All hardware sits inside the plush behind a zipper, with a USB-C charge cable coming out.

Current phase: designing a custom PCB in KiCad to replace the breadboard rig, fabricated and assembled by JLCPCB.

## Working rules

- Never read, print or commit `creds.py` (gitignored, holds Wi-Fi details and the MQTT topic prefix).
- If something in this file looks wrong once you're in the details, say so instead of building around it. It has been wrong before.

## Firmware facts the board must respect

`hardware.py` is the shared pin map and driver module. The board must let it run unmodified.

| Function        | XIAO pin | GPIO | Notes                                     |
| --------------- | -------- | ---- | ----------------------------------------- |
| FSR divider     | A1 (D1)  | 3    | `FSR_PIN = 3`                           |
| Battery divider | A2 (D2)  | 4    | `BATT_PIN = 4`, `DIVIDER_RATIO = 2.0` |
| MOSFET gate     | D10      | 10   | `MOTOR_PIN = 10`, 20 kHz PWM            |

- Avoid strapping pins GPIO2, 8 and 9, ADC2 (GPIO5) and GPIO21 (UART TX) for anything new.
- ADC at 11 dB attenuation reads up to about 2.8 V and is accurate to about 2.5 V. Keep both analog nodes under 2.5 V in normal use.
- Squeeze thresholds from bench Test 1 with R_FSR = 10k: press 600 mV, release 300 mV, hard 2400 mV. Placeholders until retuned with the FSR inside the plush. They live in `hardware.py` (`PRESS_MV`, `RELEASE_MV`, `HARD_MV`, `strength()`), shared by `squeeze_buzz.py` and `plush.py`. Fill depth between cloth and FSR matters more than the resistor value.

XIAO header layout, top view, USB-C pointing left. Rows are 15.24 mm apart, 2.54 mm pitch:

```
top row:     5V   GND  3V3  D10  D9   D8   D7
bottom row:  D0   A1   A2   D3   D4   D5   D6
```

BAT+ and BAT- are pads on the XIAO's underside. Its charger (about 380 mA) holds BAT+ near 4.2 V whenever USB is plugged in, battery or not. 5V is unused.

## The PCB

Design doc with the reasoning, fab comparison and parts list: https://claude.ai/artifact/6FDntjRthM9cr6j7sSMzpA
Where the doc and this file disagree, this file wins (JP1 changed after the doc was written, see below).

### Netlist

Net names: `3V3`, `GND`, `BAT_RAW`, `BAT_SW`, `VBAT_SW` (motor rail), `MOTOR_N`, `MOTOR_PWM` (D10 to R3), `GATE` (R3 to Q1), `FSR_SIG`, `VBAT_SENSE`.

| Ref        | Part                                                                    | Connections                                                             |
| ---------- | ----------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| U1         | XIAO ESP32-C3 on header pins                                            | 3V3, GND, D10 to `MOTOR_PWM`, A1 to `FSR_SIG`, A2 to `VBAT_SENSE` |
| BAT holes  | 2 plated holes under the XIAO's BAT pads                                | BAT+ to `BAT_SW`, BAT- to `GND`                                     |
| J1         | Battery, JST-PH 2-pin right angle                                       | 1 `BAT_RAW` (+), 2 `GND`                                            |
| SW1        | Off-board power switch (SPST, 0.5 A or more), wired to two 2.54 mm pads | pad 1 (square) `BAT_RAW`, pad 2 `BAT_SW`                            |
| JP1        | 3-pad solder jumper, all open by default                                | pad A `3V3`, centre `VBAT_SW`, pad B `BAT_SW`                     |
| J2         | Motor, JST-PH 2-pin right angle                                         | 1 `VBAT_SW` (+), 2 `MOTOR_N`                                        |
| D1         | B5819W Schottky, SOD-123                                                | anode `MOTOR_N`, cathode `VBAT_SW`                                  |
| Q1         | AO3400A, SOT-23 (pin 1 G, 2 S, 3 D)                                     | G `GATE`, S `GND`, D `MOTOR_N`                                    |
| R3         | 100 Ω 0603                                                             | `MOTOR_PWM` to `GATE`                                               |
| R4         | 100k 0603                                                               | `GATE` to `GND`                                                     |
| J3         | FSR, JST-PH 2-pin right angle                                           | 1 `3V3`, 2 `FSR_SIG`                                                |
| R5         | 10k 0603 (R_FSR)                                                        | `FSR_SIG` to `GND`                                                  |
| C2         | 100 nF 0603, DNP                                                        | `FSR_SIG` to `GND` (only if noise Test 4 fails)                     |
| R1         | 220k 0603                                                               | `VBAT_SW` to `VBAT_SENSE`                                           |
| R2         | 220k 0603                                                               | `VBAT_SENSE` to `GND`                                               |
| C1         | 100 nF 0603                                                             | `VBAT_SENSE` to `GND`                                               |
| C3         | 100 µF bulk, 1210 ceramic footprint, bottom side, DNP                  | `VBAT_SW` to `GND` (only if reset Test 3 fails)                     |
| TP1 to TP5 | 1.5 mm test pads, bottom side                                           | `3V3`, `GND`, `VBAT_SW`, `GATE`, `FSR_SIG`                    |

No mounting holes (dropped Nov 2026): an M2 head needs about 2.5 mm to the edge and there was no room without growing the board. The capsule holds the board by its edges, so the enclosure design must include a slot or ledge for it. No motor-noise cap across J2 either: Oliver decided against it. If Test 4 shows brush noise, a 100 nF goes on the motor leads.

### JP1 and why it has three pads

JP1 picks where the motor rail gets its power. Bridge exactly one side:

- USB-only build: bridge 3V3 to centre. The motor runs from the XIAO's 3.3 V regulator. The charger's 4.2 V stays on `BAT_SW`, which goes nowhere.
- Battery build: bridge BAT to centre. The motor rail is the switched battery.

Never bridge both sides: that ties the charger and battery (up to 4.2 V) to the 3.3 V rail and can kill the ESP32-C3. The old 2-pad JP1 had this problem even with no battery fitted, because BAT+ sat on the motor rail. Silkscreen: `USB` and `BAT` under the side pads on the top, and "JP1: bridge ONE side" on the bottom, since the top beside JP1 has no room for it.

Battery polarity: no battery bought yet, so the board sets the convention (J1 pin 1 is +) and the battery has to match it. Hobby LiPos don't agree on which side of a JST-PH plug is red. Before first plug-in, check the red lead lines up with the + on the silkscreen. If it doesn't, pop the two crimps out of the housing and swap them. Reversed, the battery feeds straight into the XIAO's charger backwards.

Known tradeoff, ask before changing: SW1 sits between the battery and the XIAO's BAT pad, so the battery only charges when SW1 is on.

### Board and placement

2 layers, 1.6 mm FR-4, 1 oz copper, 36 × 24 mm, corners rounded about 1 mm. Coordinates below are in mm from the board's top-left corner, top view, x to the right, y down (set KiCad's grid origin there).

- U1 body x 0 to 21, y 3 to 21. Header pin centres at x = 2.9 + 2.54k (k = 0 to 6), top row y = 4.38, bottom row y = 19.62. USB-C overhangs the left edge by about 1.5 mm.
- BAT holes at (8.23, 16.45) for BAT- and (10.14, 16.45) for BAT+. Verified from Seeed's XIAO ESP32C3 v1.2 Eagle board file (pads are 2.03 × 1.02 mm, long side vertical, on the XIAO's underside). They are part of the U1 footprint (pads 22 and 21).
- Under U1, in the 2.5 mm gap left by the header spacer: R5 and C2 near A1, R1, R2 and C1 near A2, in the strip y 14 to 18.3 between the BAT holes and the bottom header row. The BAT holes split that strip, so the parts go either side of x 7.4 to 11. Only parts under 2 mm tall go here, and nothing under the BAT pads. KiCad can't check the height limit: U1's courtyard only covers the header rows and BAT holes.
  Rev A is placed and routed (Claude did it at Oliver's request, Nov 2026; DRC has only the expected JST silkscreen-at-edge warnings). Edit the board in KiCad from here on. Final positions:
- Right edge, cables exiting right, all rotated 90 with pad 1 below pad 2: J2 motor pads at x 29.75, y 5.4 (+) and 3.4. J1 battery y 13.0 (+) and 11.0 (GND). J3 FSR y 20.6 (3V3) and 18.6 (FSR_SIG). J1 and J3 swapped from the original plan so the FSR signal runs along the bottom edge, as far from the motor as the board allows.
- Motor driver, top right: Q1 (23.2, 3.2), D1 (26.6, 4.4) rotated 90 (cathode down), R3 (19.6, 1.6), R4 (20.4, 4.3) rotated 270 (partly under the XIAO edge, fine at 0.5 mm tall). Q1's source goes to two vias at (21.6, 5.45) and (22.9, 5.45).
- JP1 (24.0, 8.4): 3V3 left, VBAT_SW centre, BAT_SW right. Silkscreen `USB` and `BAT` under it.
- SW1 wire pads (26.0, 13.0) and (23.46, 13.0). The switch itself mounts in the capsule wall. Any 0.5 A or better SPST or SPDT works; this replaced the on-board SK12D07VG4 because it had no datasheet and didn't fit.
- Under U1: R1 (6.85, 11.4), C1 (4.6, 11.9), R2 (4.6, 13.65), R5 (3.4, 16.8), C2 (5.0, 16.8). VBAT_SENSE runs down x 6.85 to A2, left of the BAT- hole.
- Bottom side: C3 (25.6, 9.2), 1210, joined to a VBAT_SW via at (24.0, 9.6) by a short trace. TP1 3V3 (11.5, 8.4), TP3 VBAT_SW (19.0, 10.2), TP4 GATE (21.075, 2.25) and TP5 FSR_SIG (15.0, 21.6) sit on vias on their nets. TP2 GND (14.5, 13.5) has no via: it sits directly on the bottom GND pour. Board name, test pad labels, the USB marker and "JP1: bridge ONE side" are on the bottom silkscreen.
- 3V3 has two branches: 0.6 mm from the 3V3 pin to JP1 (carries motor current in the USB build), and a 0.3 mm feed around the left and bottom edges to J3 (FSR divider, under 1 mA).
- Reference designators are on the fab layer, not the silkscreen. Most parts sit under the XIAO and there was no room to label the rest cleanly.

If the real footprints don't fit these positions, show Oliver the conflict and options. Don't silently resize the board.

### Routing rules

- Bottom layer: one solid GND pour. Stitch top-side grounds to it with vias next to Q1's source. J1's GND pin is through-hole, so it joins the pour directly and needs no via.
- Motor loop: J2, D1 and Q1's drain within about 5 mm of each other. Q1's source goes straight down to the pour through two vias.
- Widths: 0.6 mm for `VBAT_SW`, `BAT_RAW`, `BAT_SW`, `MOTOR_N`, `GND` and `3V3` (3V3 feeds the motor in the USB-only build). These are the Power net class in the project file; KiCad names the nets with a leading `/`, so the patterns are `/VBAT_SW` and so on. 0.25 mm for signals. 0.2 mm clearance. Vias 0.3 mm drill on 0.6 mm pads. 0.5 mm copper to board edge.
- Keep `FSR_SIG` and `VBAT_SENSE` away from motor traces. Never run them alongside.
- Route by hand. Don't use the autorouter: the board is tiny and the motor loop needs deliberate placement.
- Silkscreen: + and - at J1 and J2. J3 has no ground pin (3V3 and FSR signal), so it gets + and S instead. Also a USB edge marker, JP1 labels as above, board name and revision (`haptic-plush rev A`). Text at least 1 mm tall, 0.15 mm line.

### JLCPCB specifics

- Every factory-placed part gets an `LCSC` field. Known numbers: Q1 C20917, D1 C8598, R3 C22775, R4 C25803, R5 C25804, C1 and C2 C14663. Look up R1/R2 (220k 0603) and pick JST-PH right-angle and slide switch parts that are in stock. Prefer Basic parts over Extended (no extra setup fee).
- Mark C2 and C3 DNP. Exclude U1, SW1, JP1, TPs and the BAT holes from the BOM and position files. J1 to J3 are factory-placed only if in stock, otherwise excluded and hand-soldered.
- Outputs go in `hardware/pcb/fab/`: Gerbers and drill zipped, BOM CSV (Comment, Designator, Footprint, LCSC Part #) and CPL CSV (Designator, Mid X, Mid Y, Layer, Rotation).
- SOT-23 and SOD-123 rotations often come out wrong in JLCPCB's preview. List Q1 and D1 as things for Oliver to check in the preview before paying.

### Milled one-layer variant (`hardware/pcb-1layer/`, rev M2)

A second board for quick turnaround on the campus Othermill v2 (Bantam Tools software 2.5). Same circuit and net names as rev A; rev A stays as the JLCPCB board.

Rev M1 (39 × 24 mm, 0.4 mm clearance, 0.5 mm copper to edge) was milled twice in Dec 2026. It is kept in `archive/` (not used by the project). What went wrong and what M2 changes because of it:

- The milling tore up copper near the board edge on both boards. The 3V3 rail ran 0.55 mm from the edge, leaving a 0.15 mm sliver between its groove and the outline cut, and it was destroyed. M2 keeps copper 1.5 mm from the edge and no trace runs along an edge.
- The 1/64" end mill (0.397 mm) fit every 0.40 mm gap, so the software never used the finer bit, and the gaps had no margin for wobble or burrs. M2 uses 0.6 mm clearance.
- Mill setup lessons: the tape goes in the material Z offset, not the thickness. The lab tape is about 1 mm thick, measured by Oliver (thick, likely foam, so it can compress and leave depth uneven; thin non-foam tape would cut more evenly). Trace depth 0.1 mm (0.2 mm tore the copper). Leave "Use Detail Tool Everywhere" off. Material probing doesn't work with the blank on tape (no electrical path to the bed), so enter thickness by hand. Holes and outline stopped just short of cutting through in places; next time add 0.1 mm to the thickness and take 0.1 mm off the Z offset. The mill streams G-code over USB, so the computer must stay awake (`caffeinate -di`) and connected for the whole job. The lab only has double-sided blanks, so peel the back copper off after milling and before testing or soldering: left on, it shorts every pin. Check the stock is FR-1, since FR-4 copper barely peels.
- Don't sand milled copper. Scrape burrs with a knife.

M2 setup (Dec 2026): board 45 × 30 mm (Oliver's limit), 1 mm corners. Rules 0.6 mm clearance, 0.6 mm signal, 1.0 mm Power class, 1.5 mm copper to edge, 0.7 mm minimum hole. XIAO BAT pads narrowed to 1.3 × 2.4 mm so their gap is 0.6 mm. Tracks were cleared and parts parked: the XIAO and the parts under it stay at the left edge (its USB-C must overhang the edge), everything right of the XIAO moved 3 mm right and the JSTs 6 mm so they stay at the right edge. Oliver places and routes. Remaining DRC at handover: six clearance clashes in the motor corner (R1, R3, C3, SW1, TP3) and 33 unrouted.

Carried over from M1:

- Copper on B.Cu only. KiCad boards need an even copper count, so F.Cu exists but `haptic-plush-1l.kicad_dru` forbids tracks and zones on it, forbids vias, and flags SMD pads left on top. Don't send the F.Cu Gerber to the mill.
- XIAO, JSTs, SW1 pads and JP1 go on the top side and are soldered from the bottom. All SMD parts go on the bottom. Holes are unplated, so every joint is on the bottom pad only.
- No ground pour. GND is a routed trace. Where nets must cross, use a 1206 0 Ω resistor or a wire link on top.
- Footprints are larger for hand soldering: 1206 hand-solder R and C (C3 1210), D1 SS14 in SMA (replaces B5819W, same job), Q1 SOT-23 hand-solder, 2 mm test pads. JP1 is a 1x03 2.54 mm header: a shunt can only bridge one side, which removes the "bridge both" risk. A wire link on the pads works too. Shunt on 3V3 and centre for the USB build.
- U1 uses `haptic_plush_1l:XIAO-ESP32-C3-DIP-BAT-1L`: oval 1.7 × 2.6 mm header pads, oval BAT pads, courtyard over the whole module. BAT pads: solder a short wire to each XIAO BAT pad, pass it through the hole and solder it underneath.
- SW1 uses `Connector_Wire:SolderWire-0.5sqmm_1x02_P4.6mm_D0.9mm_OD2.1mm` (Oliver's choice): its 2.5 mm pad gap lets one trace pass between the switch pads.
- Two separate grounds on the copper: the FSR divider uses pin 13, everything else uses BAT- (pad 22). The XIAO joins them inside the module. The footprint declares pads 13 and 22 as a jumper pad group so DRC knows.
- No LCSC fields: these parts are bought and soldered by hand. The symbol library is shared with rev A (`../pcb/lib`).
- Output for the mill: Gerbers (B.Cu, Edge.Cuts) and the drill file. Oliver mirrors them himself before import (`haptic-plush-MIRRORED-*`), so the files go in as a top layer.

### USB-only milled board (`hardware/pcb-usb/`, rev U1)

Made Dec 2026 at Oliver's request to simplify: a copy of M2 with no battery option. Placed and routed by Claude at his request. DRC 0 violations, 0 unconnected, 0 parity; ERC 0. Every net checked as one island from the exported Gerber, smallest gap 0.6 mm, no copper within 1.5 mm of the edge. M2 in `hardware/pcb-1layer/` is untouched.

- Removed J1, SW1, JP1, R1, R2, C1, TP3. The motor rail is 3V3: J2 +, D1 cathode and C3 sit on the 3V3 net. Six nets: 3V3, GND, MOTOR_N, MOTOR_PWM, GATE, FSR_SIG.
- `hardware.py` runs unmodified with `FIXED_SUPPLY_V = 3.3`. GPIO4 (A2) floats, so `battery_v()` reads noise.
- The XIAO footprint keeps its BAT pads (unconnected, no jumper group) because KiCad's parity check needs a pad for every symbol pin. They mill as two spare holes.
- One GND island from pin 13: up to a GND bus 3.6 mm in from the top edge (TP2, R4, Q1 source), and down into the pocket under the XIAO for R5, C2 and C3.
- 3V3 leaves pin 12 down into the pocket, runs right at y 112.4 (C3, D1 cathode), then down a spine at x 142 under the JST bodies to J2 + and J3 pin 1 (TP1 on the spine).
- D10 runs right at y 110.05 to R3. FSR_SIG goes from A1 down and along y 125.6 (TP5), then up to J3 pin 2, far from the motor.
- Motor corner: Q1 (130, 105), D1 (135.3, 107.5), R3 (123.5, 108.6), R4 (124.5, 105.5), TP4 (129, 108.3). Pocket: C3 (108.6, 113.47), R5 (105.44, 117.05), C2 (102.6, 117.06).
- Traces widened Dec 2026 after the milled copper peeled: every track is 1.2 to 2.0 mm, as wide as 0.6 mm clearance allows (widest that passed DRC, stepped down where it clashed). Narrowest gaps 0.6 mm at the J2 and J3 pads.
- Pads enlarged Dec 2026 after the header and JST rings tore off during milling (the up-cut bit lifts small rings, and the narrow sides were only 0.35 and 0.22 mm): XIAO header pads 1.9 × 3.2 mm (was 1.7 × 2.6, 1.9 is the most a 2.54 mm pitch allows with 0.6 mm gaps), JST pads 1.4 × 2.6 (was 1.2 × 1.75), in `lib/haptic_plush_1l.pretty/JST_PH_S2B-PH-K-1L`. The unused BAT pads shrank to 1.2 × 1.6 to make room. This footprint library is separate from M2's, so M2 is unchanged.
- Same rules and mill notes as M2. Outputs in `hardware/pcb-usb/fab/` (gitignored): B.Cu and Edge.Cuts Gerbers and the drill file, plus mirrored copies for Bantam (`haptic-plush-usb-MIRRORED-Top.gtl`, `-MIRRORED-Edge_Cuts.gm1`, `-MIRRORED.drl`), flipped left to right about x 122.5 so the outline stays put. Bantam reads the layer from the extension, so the copper has to be `.gtl`.

## Enclosure (`enclosure/`)

Rounded two-part box for the USB-only board (Dec 2026, Oliver's choices: FDM PLA/PETG, coin motor glued in a ring on the lid's inner face, rounded box). About 61 x 35 x 18 mm closed. Base holds the board on 1 mm rails under its edges (copper keeps 1.5 mm clear); lid ribs clamp the board's long edges, snap ridges hold the lid. USB-C opening lines up with the XIAO port, FSR lead leaves through a notch at J3. Fit was checked by intersecting the case with KiCad's STL export of the board plus blocks for the XIAO and mated plugs: only zero-volume contact at the rails. Unverified assumptions, all parameters in the .scad: motor diameter 12 mm, XIAO on a 2.5 mm header spacer (USB-C centre 6.7 mm above the board bottom), 9 mm for mated plugs. OpenSCAD is the Homebrew `openscad@snapshot` cask (the stable cask fails Gatekeeper) and must run outside the sandbox, which hides the CPU feature check Qt needs.

## Tooling

- KiCad 10 with `kicad-cli` on PATH (it lives in `/Applications/KiCad/KiCad.app/Contents/MacOS/`). Use it for ERC, DRC, netlist export, fab exports and renders (`kicad-cli pcb render`, `kicad-cli pcb export svg`) so Oliver can see the board without opening KiCad.
- No KiCad MCP server. We compared the options (Nov 2026): KiCad 10 has no schematic API, so every server edits `.kicad_sch` as text anyway, and mcp-server-kicad's own maintainer found plain file edits plus kicad-cli did better than the server. Placement and routing happen in the GUI, so live board editing adds nothing here.
- Edit `.kicad_sch` and `.kicad_pcb` directly, changing only the lines the edit needs. After every edit, prove it with kicad-cli: ERC for the schematic, `pcb drc --schematic-parity` for the board, and a netlist export when connections changed. Show Oliver the diff, since a small text change is easy for him to read and learn from.
- Zone fills: `kicad-cli pcb drc --refill-zones --save-board`, or press B in the PCB editor. No Python bindings needed.
- kicad-happy skills (github.com/aklofas/kicad-happy): `kicad`, `jlcpcb`, `lcsc`, `bom` and `datasheets` (shared code the others import) are copied into the repo's `.claude/skills/` (gitignored, not part of the repo) from a clone at `~/src/kicad-happy`. To update, `git pull` there and copy again. Not in `~/.claude/skills/`, since the app's skill sync manages that folder. `kicad` for design review and DFM, `jlcpcb` for fab rules and BOM/CPL format, `lcsc` for part search (no API key), `bom` for BOM files. Analysis only, it never edits the design. Run a review pass before calling the board done.
- XIAO symbol and footprint: Seeed's OPL KiCad library (https://github.com/Seeed-Studio/OPL_Kicad_Library). Copy just what's needed into `hardware/pcb/lib/` and point project-level library tables at it with `${KIPRJMOD}`, so the project opens on any machine. Check the footprint against the Seeed drawing (15.24 mm rows, 2.54 mm pitch) and map pins by name, not by number.

## Repo layout

```
hardware.py, squeeze_detect.py, squeeze_buzz.py, ...   firmware (MicroPython)
bench/                                                  bench test scripts
enclosure/                                              OpenSCAD case for the USB-only board, STLs in enclosure/ors_enclosure_stl/
hardware/pcb/                                           KiCad project
hardware/pcb/lib/                                       vendored symbols and footprints
hardware/pcb/fab/                                       generated outputs (gitignored)
hardware/pcb-1layer/                                    milled one-layer variant (rev M2, M1 in archive/)
hardware/pcb-usb/                                       milled USB-only board (rev U1)
```

PR #1 (`hardware.py`, `squeeze_buzz.py`, `WIRING.md` and the motor and battery bench scripts) merged into `main` and then into `pcb` (Dec 2026); `motor_test.py` and `battery_test.py` now live in `bench/`. Bench scripts run from the computer with `mpremote run bench/<file>`, and import `hardware` from the board, so `hardware.py` has to be copied there first.

## PCB workflow and checkpoints

1. Check tools (kicad-cli version on PATH, kicad-happy skills in `.claude/skills/`, Seeed library found or downloadable). Report anything missing and stop.
2. Schematic from the netlist above, with LCSC fields. Run ERC. Checkpoint: Oliver opens it in KiCad and reviews it with you.
3. Board setup: outline, design rules, net classes (power 0.6 mm, signal 0.25 mm), footprints pulled in from the schematic and roughly parked near their target spots. Checkpoint.
4. Oliver places and routes in the KiCad GUI. This is the part he's here to learn, and it's where automated tools are weakest. Your job: explain placement and routing ideas before he starts, then review his work from the files (kicad-happy review, DRC, renders) and tell him what to fix and why. Only place or route yourself if he asks.
5. Fab outputs, BOM and CPL check. Checkpoint: he uploads to JLCPCB and checks the placement preview. He places the order himself.
