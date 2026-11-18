// Compact PCB Enclosure Bottom Tray for JLINK-V9-UART-V3.5
// Revised from full STEP assembly + images: low standoffs, protective rim,
// sealed bottom with blind pilot holes, and component-aligned cable openings.
// Units: mm

/* [Board] */
board_w = 40.0;      // PCB width
board_l = 57.5;      // PCB length
board_r = 3.0;       // PCB corner radius
board_t = 1.586;     // PCB thickness from full STEP
pcb_hole_d = 2.0;    // PCB mounting hole diameter

/* [Enclosure] */
wall = 2.0;          // Keep 2.0 mm side wall thickness
clearance = 0.1;     // Tight PCB-to-inner-wall clearance on each side
floor_t = 2.5;       // Floor thickness
boss_h = 5.0;        // PCB underside height above enclosure bottom
rim_h = 8.5;         // Match tallest terminal: wall_h = 15.086 mm
boss_od = 5.0;       // Standoff outer diameter
boss_id = 1.6;       // M2 self-tapping pilot hole
boss_bottom_t = 1.2; // Solid sealed material below each blind pilot hole

/* [USB-C Cutout] */
// Full STEP: centered at X=0; at the inner front wall the connector body
// occupies Z=1.676..4.837 above PCB underside, clearing the raised lower lip.
usb_w = 10.0;        // Close-fitting USB-C opening width
usb_h = 3.3;         // Starts above PCB top; no exposed board-edge strip
usb_x = 0.0;         // USB-C opening X offset, 0 = center
usb_above_pcb = 1.70;// Center gives opening bottom 0.05 mm above PCB top

/* [Rear Cable Access] */
// Separate open-top cable notches with a sealed lower board-edge lip.
// No upper crossbar; side gaps and the center separator stay filled.
term_slot_w = 15.2;  // 14.71 mm terminal body + about 0.25 mm clearance/side
term_slot_x = -10.72;
header_slot_w = 20.8;// 20.23 mm header body + about 0.28 mm clearance/side
header_slot_x = 8.42;

/* [Preview] */
show_pcb = false;    // true = show a simple PCB fit reference; not for STL export

/* [Hidden] */
$fn = 64;

// Derived dimensions
outer_w = board_w + 2*(wall + clearance);       // 44.2
outer_l = board_l + 2*(wall + clearance);       // 61.7
outer_r = board_r + wall + clearance;
inner_w = board_w + 2*clearance;
inner_l = board_l + 2*clearance;
inner_r = board_r + clearance;
pcb_bottom_z = boss_h;
pcb_top_z = pcb_bottom_z + board_t;
wall_h = pcb_top_z + rim_h;                     // 12.586
usb_z = pcb_top_z + usb_above_pcb;
rear_cut_bottom_z = pcb_top_z + 0.05;           // Solid lip seals the exposed PCB edge
rear_cut_top_z = wall_h + 1.0;                  // Open above the rim: no top crossbar
rear_cut_h = rear_cut_top_z - rear_cut_bottom_z;

// Mounting hole positions from STEP, with the board centered at origin.
// Source coordinates: (±17, -3) and (±17, -35); board center Y = -28.71.
holes = [
    [-17,  25.71],
    [ 17,  25.71],
    [-17,  -6.29],
    [ 17,  -6.29]
];

module rounded_rect(w, l, r) {
    offset(r = r)
    offset(delta = -r)
    square([w, l], center = true);
}

module rear_cable_slot(width, x_offset) {
    translate([
        x_offset,
        -outer_l/2 + wall/2,
        rear_cut_bottom_z + rear_cut_h/2
    ])
        cube([width, wall + 2, rear_cut_h], center = true);
}

module tray() {
    difference() {
        union() {
            // Outer shell: compact floor and continuous protective side walls.
            difference() {
                linear_extrude(height = wall_h, convexity = 10)
                    rounded_rect(outer_w, outer_l, outer_r);

                translate([0, 0, floor_t])
                linear_extrude(height = wall_h - floor_t + 0.01, convexity = 10)
                    rounded_rect(inner_w, inner_l, inner_r);
            }

            // Standoffs are measured from the enclosure bottom, not from floor top.
            for (p = holes)
                translate([p[0], p[1], 0])
                    cylinder(h = boss_h, d = boss_od);
        }

        // Blind M2 self-tapping pilot holes: open only at the standoff tops.
        // The bottom remains sealed with boss_bottom_t of solid material.
        for (p = holes)
            translate([p[0], p[1], boss_bottom_t])
                cylinder(h = boss_h - boss_bottom_t + 0.2, d = boss_id);

        // Front USB-C cutout, positioned directly from the PCB top.
        // Retains a solid bridge above the connector opening.
        translate([usb_x, outer_l/2 - wall/2, usb_z])
            cube([usb_w, wall + 2, usb_h], center = true);

        // Independent open-top rear cable notches with sealed lower board-edge lips.
        // Side gaps and the center separator remain solid; no upper crossbar.
        rear_cable_slot(term_slot_w, term_slot_x);
        rear_cable_slot(header_slot_w, header_slot_x);
    }
}

module pcb_fit_reference() {
    color("RoyalBlue", 0.75)
    translate([0, 0, pcb_bottom_z])
    difference() {
        linear_extrude(height = board_t)
            rounded_rect(board_w, board_l, board_r);
        for (p = holes)
            translate([p[0], p[1], -0.1])
                cylinder(h = board_t + 0.2, d = pcb_hole_d);
    }
}

assert(boss_h > floor_t, "Standoffs must rise above the floor.");
assert(boss_bottom_t > 0 && boss_bottom_t < boss_h,
       "Blind pilot holes must leave a sealed solid bottom.");
assert(rim_h >= 2.5, "Keep at least 2.5 mm of rim above the PCB for protection.");
assert(usb_z + usb_h/2 < wall_h, "USB cutout must retain a top bridge.");
assert(rear_cut_h >= 3.0, "Rear cable slot must retain useful wiring clearance.");

tray();
if (show_pcb)
    pcb_fit_reference();
