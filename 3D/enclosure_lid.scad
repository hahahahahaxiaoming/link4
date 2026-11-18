// 2 mm insert cover for the raised bottom tray.
// The cover fits inside the tray with 0.05 mm clearance per side.
// Six PCB supports plus local supports around the operating openings carry the cover.

/* [Insert fit] */
board_w = 40.0;
board_l = 57.5;
board_r = 3.0;
tray_clearance = 0.10;
fit_clearance = 0.05;       // Per-side gap to the tray's inner wall
pcb_top_z = 6.586;
tallest_seat_z = 15.086;    // Same overall height as the tallest terminal
lid_t = 2.0;
lid_top_z = tallest_seat_z;
lid_bottom_z = lid_top_z - lid_t;

outer_w = board_w + 2*tray_clearance - 2*fit_clearance;  // 40.10
outer_l = board_l + 2*tray_clearance - 2*fit_clearance;  // 57.60
outer_r = board_r + tray_clearance - fit_clearance;      // 3.05

/* [Operating openings] */
button_x = -17.760;
button_y = 1.211;
button_d = 3.0;

// Narrow central access: side pins stay covered, sliders remain accessible.
dip_x = -13.65;
dip_y = 10.81;
dip_w = 6.6;
dip_l = 10.4;

led_y = 26.186;
led_w = 1.35;
led_l = 2.10;
led_xs = [-12.999, -11.385, -9.738, -8.092, 7.747, 9.406, 11.059, 12.719];

/* [Rear connector access] */
rear_term_x = -10.72;
rear_term_w = 15.2;
rear_term_edge_y = -14.6;   // Clear the full tallest terminal body (front edge -14.835)
rear_header_x = 8.42;
rear_header_w = 20.8;
rear_header_edge_y = -23.8;
rear_cut_y0 = -outer_l/2 - 1.0;

// Downward pressure rib moved inward onto the raised inner plastic pads.
// Outer pin tops are 10.6762 mm; the inner plastic contact plane is 11.5862 mm.
header_press_x = rear_header_x;
header_press_w = rear_header_w;
header_press_y = -22.70;
header_press_depth = 0.80;
header_body_top_z = 11.5862;

// Second short rib at the marked parallel edge; no diagonal connector.
parallel_rib_x = -6.12;
parallel_rib_w = 6.0;
parallel_rib_y = -13.50;
parallel_rib_depth = 0.80;

// Deep central divider support between the large terminal and pin header.
// Its lower face stops 0.05 mm above the PCB top surface.
center_support_x0 = rear_term_x + rear_term_w/2;
center_support_x1 = rear_header_x - rear_header_w/2;
center_support_y0 = -28.0;
center_support_y1 = rear_term_edge_y;
center_support_bottom_z = pcb_top_z + 0.05;

/* [Six PCB support posts] */
mount_post_od = 4.0;
mount_post_id = 2.2;        // Blind inside the 2 mm cover; does not add top holes
extra_post_d = 3.5;
mount_holes = [[-17,25.71], [17,25.71], [-17,-6.29], [17,-6.29]];
extra_posts = [[-3.5,14.0], [14.5,-11.0]];  // Verified clear PCB areas

/* [Local supports around openings] */
button_body_top_z = 8.596;
button_sleeve_od = 4.4;
dip_body_top_z = 10.586;
dip_sleeve_wall = 0.8;
led_group_wall = 0.6;
led_group_w = 7.457;
led_group_l = 3.30;
led_group_centers = [-10.5535, 10.23275];

cut_z0 = pcb_top_z - 0.20;
cut_z1 = lid_top_z + 0.50;
cut_h = cut_z1 - cut_z0;
post_h = lid_bottom_z - pcb_top_z;
$fn = 64;

module rounded_rect(w, l, r) {
    offset(r = r)
    offset(delta = -r)
    square([w, l], center = true);
}

module through_slot(x, y, w, l) {
    translate([x, y, (cut_z0 + cut_z1)/2])
        cube([w, l, cut_h], center = true);
}

module through_round(x, y, d) {
    translate([x, y, (cut_z0 + cut_z1)/2])
        cylinder(h = cut_h, d = d, center = true);
}

module rear_access_cut(x, w, edge_y) {
    translate([x, (rear_cut_y0 + edge_y)/2, (cut_z0 + cut_z1)/2])
        cube([w, edge_y - rear_cut_y0, cut_h], center = true);
}

module cover_plate() {
    translate([0, 0, lid_bottom_z])
        linear_extrude(height = lid_t)
            rounded_rect(outer_w, outer_l, outer_r);
}

module six_pcb_posts() {
    for (p = mount_holes)
        translate([p[0], p[1], pcb_top_z])
            cylinder(h = post_h, d = mount_post_od);
    for (p = extra_posts)
        translate([p[0], p[1], pcb_top_z])
            cylinder(h = post_h, d = extra_post_d);
}

module header_press_rib() {
    translate([header_press_x - header_press_w/2,
               header_press_y,
               header_body_top_z])
        cube([header_press_w,
              header_press_depth,
              lid_bottom_z - header_body_top_z]);
}

module parallel_edge_rib() {
    translate([parallel_rib_x - parallel_rib_w/2,
               parallel_rib_y,
               header_body_top_z])
        cube([parallel_rib_w,
              parallel_rib_depth,
              lid_bottom_z - header_body_top_z]);
}

module center_support_wall() {
    translate([center_support_x0,
               center_support_y0,
               center_support_bottom_z])
        cube([center_support_x1 - center_support_x0,
              center_support_y1 - center_support_y0,
              lid_bottom_z - center_support_bottom_z]);
}

module opening_supports() {
    // Button guide/support lands on the button body, not on the moving actuator.
    translate([button_x, button_y, button_body_top_z])
        cylinder(h = lid_bottom_z - button_body_top_z, d = button_sleeve_od);

    // Rectangular DIP support surrounds only the central operating opening.
    translate([dip_x - (dip_w + 2*dip_sleeve_wall)/2,
               dip_y - (dip_l + 2*dip_sleeve_wall)/2,
               dip_body_top_z])
        cube([dip_w + 2*dip_sleeve_wall,
              dip_l + 2*dip_sleeve_wall,
              lid_bottom_z - dip_body_top_z]);

    // Two LED support bars sit on clear PCB between the individual LED holes.
    for (x = led_group_centers)
        translate([x - led_group_w/2, led_y - led_group_l/2, pcb_top_z])
            cube([led_group_w, led_group_l, post_h]);
}

difference() {
    union() {
        cover_plate();
        six_pcb_posts();
        opening_supports();
        header_press_rib();
        parallel_edge_rib();
        center_support_wall();
    }

    rear_access_cut(rear_term_x, rear_term_w, rear_term_edge_y);
    rear_access_cut(rear_header_x, rear_header_w, rear_header_edge_y);

    through_round(button_x, button_y, button_d);
    through_slot(dip_x, dip_y, dip_w, dip_l);
    for (x = led_xs)
        through_slot(x, led_y, led_w, led_l);

    // Blind bores in the four mounting-hole supports; the outer top stays closed.
    for (p = mount_holes)
        translate([p[0], p[1], pcb_top_z - 0.05])
            cylinder(h = post_h + 0.05, d = mount_post_id);
}

assert(lid_t == 2.0, "Cover plate must be 2 mm thick.");
assert(fit_clearance == 0.05, "Insert clearance must remain 0.05 mm per side.");
assert(post_h > 0, "Support posts must reach the PCB.");
