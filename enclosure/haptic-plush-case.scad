// haptic-plush case for the USB-only milled board (hardware/pcb-usb, rev U1).
// Rounded box in two parts: a base that holds the board on edge rails, and a
// snap-on lid that clamps the board down and carries the coin motor.
//
// Export one part at a time:
//   openscad -D 'part="base"' -o base.stl haptic-plush-case.scad
//   openscad -D 'part="lid"'  -o lid.stl  haptic-plush-case.scad
//
// Coordinates follow the board: x along the 45 mm side with the XIAO's USB-C
// end at x = 0, y = -(KiCad y), so the board spans y -30..0, z = 0 at the
// board's bottom (copper) face. Print for FDM, PLA or PETG, 0.4 mm nozzle,
// 0.2 mm layers, no supports: base open side up, lid inner face up.

part = "both";            // "base", "lid", "both" (print layout) or "assembly"
board_stl = "";           // assembly only: KiCad STL export of the board

// ---- things to measure and change ----
motor_d = 12;             // coin motor diameter. Measure yours (10 or 12 mm).
motor_t = 3.4;            // coin motor thickness
plug_room = 9;            // space past the JST bodies for the mated plugs and wire bends
snap = 0.3;               // how far the lid's snap ridges reach into the wall. 0.4 if the lid is loose, 0.2 if it won't close.

// ---- board and parts (from the KiCad files) ----
board = [45, 30];
board_t = 1.6;
usb_face_x = -1.53;       // XIAO USB-C face, past the board's left edge
jst_front_x = 45.8;       // JST body front, past the board's right edge
xiao_y = -14.66;          // XIAO centre line, also the USB-C centre
usb_z = 6.7;              // USB-C centre: board top + 2.5 header spacer + 1.0 XIAO PCB + 1.6
j3_y = -23;               // FSR connector centre

// ---- case ----
wall = 2.0;
floor_t = 1.6;
lid_t = 2.0;
r = 2;                    // outer edge rounding
fit = 0.3;                // board-to-wall clearance
under = 3.5;              // floor to board bottom: SMD parts hang 2.6 mm, trimmed header pins
above = 9.5;              // board top to lid: XIAO with USB-C reaches about 8.3 mm

in_x0 = usb_face_x - fit;
in_x1 = jst_front_x + plug_room;
in_y0 = -board[1] - fit;
in_y1 = fit;
in_z0 = -under;
in_z1 = board_t + above;   // lid's inner face

lip_h = 2.0; lip_w = 1.2; lip_gap = 0.15;
usb_w = 13; usb_h = 8.5;    // opening for the USB-C plug's overmould
fsr_w = 3.6; fsr_z = 3.0;   // wire notch for the FSR lead

$fn = 48;

module rounded_box(p0, p1, rr) {
  hull() for (x = [p0.x + rr, p1.x - rr], y = [p0.y + rr, p1.y - rr], z = [p0.z + rr, p1.z - rr])
    translate([x, y, z]) sphere(rr);
}

module outer() {
  rounded_box([in_x0 - wall, in_y0 - wall, in_z0 - floor_t],
              [in_x1 + wall, in_y1 + wall, in_z1 + lid_t], r);
}

module cavity() {
  translate([in_x0, in_y0, in_z0]) cube([in_x1 - in_x0, in_y1 - in_y0, in_z1 - in_z0 + 10]);
}

// two short horizontal ridges per long side, at mid lip height. off = where the
// ridge centre sits relative to the wall's inner face (positive = into the cavity)
module snap_ridges(rad, off, len = 16) {
  for (side = [[in_y0, 1], [in_y1, -1]], x = [(in_x0 + in_x1) / 2 - 14, (in_x0 + in_x1) / 2 + 14])
    translate([x, side[0] + side[1] * off, in_z1 - lip_h / 2]) rotate([0, 90, 0]) cylinder(r = rad, h = len, center = true, $fn = 24);
}

module base() {
  difference() {
    union() {
      intersection() {
        difference() { outer(); cavity(); }
        translate([-100, -100, -100]) cube([200, 200, 100 + in_z1]);
      }
      // rails under the board edges; the copper keeps 1.5 mm from the edge, the rails 1 mm
      for (y = [in_y0, -1.0]) translate([0, y, in_z0]) cube([board[0], 1.0 + fit, under]);
      translate([in_x0, in_y0, in_z0]) cube([1.0 - in_x0, in_y1 - in_y0, under]);
      translate([board[0] - 1.0, in_y0, in_z0]) cube([1.0, in_y1 - in_y0, under]);
    }
    // USB-C opening, open to the top so the lid closes it
    translate([in_x0 - wall - 1, xiao_y, usb_z - usb_h / 2])
      hull() {
        for (dy = [-usb_w / 2 + 2, usb_w / 2 - 2]) translate([0, dy, 2]) rotate([0, 90, 0]) cylinder(r = 2, h = wall + 2);
        translate([0, -usb_w / 2, 4]) cube([wall + 2, usb_w, 20]);
      }
    // FSR lead notch in the right wall
    translate([in_x1 - 1, j3_y - fsr_w / 2, fsr_z]) cube([wall + 2, fsr_w, 20]);
    // grooves for the lid's snap ridges
    snap_ridges(snap + 0.25, 0);
    // pry slot on the front wall
    translate([(in_x0 + in_x1) / 2 - 4, in_y0 - wall - 1, in_z1 - 0.8]) cube([8, wall + 1.5, 2]);
  }
}

module lid() {
  difference() {
    union() {
      intersection() { outer(); translate([-100, -100, in_z1]) cube([200, 200, 100]); }
      // lip that fits inside the walls
      difference() {
        translate([in_x0 + lip_gap, in_y0 + lip_gap, in_z1 - lip_h])
          cube([in_x1 - in_x0 - 2 * lip_gap, in_y1 - in_y0 - 2 * lip_gap, lip_h]);
        translate([in_x0 + lip_gap + lip_w, in_y0 + lip_gap + lip_w, in_z1 - lip_h - 1])
          cube([in_x1 - in_x0 - 2 * (lip_gap + lip_w), in_y1 - in_y0 - 2 * (lip_gap + lip_w), lip_h + 2]);
      }
      // snap ridges on the lip
      intersection() {
        snap_ridges(lip_gap + snap, lip_gap);
        translate([in_x0, in_y0 - 1, in_z1 - lip_h]) cube([in_x1 - in_x0, in_y1 - in_y0 + 2, lip_h]);
      }
      // ribs that press the board onto the rails, along both long edges (clear of the XIAO and JSTs)
      for (y = [-board[1], -1.0]) translate([1, y, board_t]) cube([board[0] - 2, 1.0, in_z1 - board_t]);
      // coin motor pocket: glue the motor in, lead toward J2
      translate([29, -15, in_z1 - 2]) difference() {
        cylinder(d = motor_d + 0.4 + 2.4, h = 2);
        translate([0, 0, -1]) cylinder(d = motor_d + 0.4, h = 4);
        translate([0, -1.5, -1]) cube([motor_d, 3, 4]);
      }
    }
    // clear the lip where the USB-C plug and FSR lead pass
    translate([in_x0 - 1, xiao_y - usb_w / 2, in_z1 - lip_h - 1]) cube([lip_w + 2, usb_w, lip_h + 1]);
    translate([in_x1 - lip_w - 1, j3_y - fsr_w / 2, in_z1 - lip_h - 1]) cube([lip_w + 2, fsr_w, lip_h + 1]);
  }
}

// stand-ins for the parts KiCad has no model for, used only by the fit check
module xiao_block() {
  translate([usb_face_x + 0.6, xiao_y - 8.9, board_t]) cube([20.95 - usb_face_x - 0.6, 17.8, 3.5]);   // headers + PCB
  translate([usb_face_x, xiao_y - 4.5, board_t + 3.5]) cube([7.5, 9.0, 3.2]);                          // USB-C
  translate([1, xiao_y - 8.4, board_t + 3.5]) cube([19, 16.8, 2.0]);                                   // parts on the XIAO
}
module plug_blocks() {
  for (y = [-7, -23]) translate([jst_front_x - 2, y - 3, board_t]) cube([7.5, 6, 4.8]);
}

if (part == "base") base();
else if (part == "lid") translate([0, 0, in_z1 + lid_t]) rotate([180, 0, 0]) lid();
else if (part == "both") {
  base();
  // the flipped lid spans y -(in_y1 + wall) .. -(in_y0 - wall); move it clear of the base with an 8 mm gap
  translate([0, 2 * (in_y1 + wall) + 8, in_z1 + lid_t]) rotate([180, 0, 0]) lid();
} else if (part == "assembly") {
  color("white", 0.5) base();
  color("lightblue", 0.5) lid();
  if (board_stl != "") color("green") import(board_stl);
  color("darkgreen") xiao_block();
  color("orange") plug_blocks();
}
