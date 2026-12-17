"""Generate the two enclosure shell STLs. Requires numpy and manifold3d.

All dimensions are mm. Parts share the assembly coordinates. Exported lid
is flipped with its exterior face down for printing.
"""
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold
from rear_screw_engraving import engrave_top

DIRECTORY = Path(__file__).resolve().parent

WIDTH, LENGTH, HEIGHT = 44.0, 61.3, 15.6
RADIUS = 4.72
INNER_WIDTH, INNER_LENGTH, INNER_RADIUS = 40.56, 57.96, 3.0
FLOOR = 1.20
SEAM = HEIGHT / 2
LAP_FLOOR, LIP_START = SEAM - 0.89, SEAM - 0.67
ROOF_UNDERSIDE = 14.35
SIDE_WALL_REDUCTION = 0.30
TRAY_WALL_THICKNESS = 1.20
TRAY_REAR_WALL_THICKNESS = 0.90
PCB_BOTTOM = 3.75
PCB_THICKNESS = 1.58616
MOUNT_HOLES = [
    (-17.01254, 25.71485), (16.98754, 25.71485),
    (-17.01254, -6.28521), (16.98754, -6.28521),
]
POST_START = PCB_BOTTOM + PCB_THICKNESS + 0.06
SCREW_CLEAR_D = 2.00
HEAD_RECESS_D, HEAD_RECESS_DEPTH = 4.0, 2.30
# 90-degree included angle: axial cone length equals the radius change.
HEAD_CONE_LENGTH = (HEAD_RECESS_D - SCREW_CLEAR_D) / 2
PILOT_D, PILOT_END = 1.60, 10.25  # Blind pilot for 2 mm plastic self-tapping screws
PCB_SUPPORTS = ((14.0, -24.5), (-14.5, -20.8))
PCB_SUPPORT_D = 3.6

# Rear openings leave space to approach the mating faces from outside.
# Give the 2x8 plug a rectangular passage, including the recessed pins.
USB_X, USB_Z = -0.0125, 7.00616
USB_WIDTH, USB_RADIUS = 9.54, 1.83
USB_LEFT, USB_RIGHT = USB_X - USB_WIDTH / 2, USB_X + USB_WIDTH / 2
TERMINAL_LEFT, TERMINAL_RIGHT, TERMINAL_CEILING = -18.65, -3.12, 14.15
TERMINAL_ACCESS_END_Y = -26.85
TERMINAL_ACCESS_BEVEL = 0.80
HEADER_LEFT, HEADER_RIGHT, HEADER_CEILING = -2.24, 19.28, 11.36
HEADER_SEAT_START_Y, HEADER_SEAT_END_Y = -22.43, -20.02
HEADER_SEAT_Z = 10.58
REAR_RIB_PCB_CLEARANCE = 0.23

CONTROL_INNER_X = -9.98
CONTROL_Y_MIN, CONTROL_Y_MAX = 1.55, 16.75
CONTROL_LINER_BOTTOM = PCB_BOTTOM + PCB_THICKNESS
CONTROL_LINER_THICKNESS = 0.90
CONTROL_GUARD_TOP = CONTROL_LINER_BOTTOM + 2.01  # U18 RESET plunger, Z=7.34616
CONTROL_GUARD_X = -19.00  # 0.59 mm clear of SW1 leads
CONTROL_GUARD_GAP = 0.22
CONTROL_ROOF_GUSSETS = False  # Match the existing printed lid
SNAP_STATIONS = (-20.0, -9.5, 22.5)
FRONT_SNAP_STATIONS = (-11.8, 11.8)
SNAP_HALF_WIDTH = 2.40
SNAP_CLEAR_HALF_WIDTH = SNAP_HALF_WIDTH + 0.30
DIP_SWITCH_YS = (7.0, 9.54, 12.08, 14.62)
LED_X_GROUPS = (
    (-12.999, -11.385, -9.738, -8.092),
    (7.747, 9.406, 11.059, 12.719),
)
LED_Y = 26.186
LED_GUIDE_BOTTOM = 7.40  # 1.50 mm above the modeled LED package tops


def rounded_rectangle(width, length, radius):
    corners = []
    centers = (
        (width / 2 - radius, length / 2 - radius),
        (-width / 2 + radius, length / 2 - radius),
        (-width / 2 + radius, -length / 2 + radius),
        (width / 2 - radius, -length / 2 + radius),
    )
    for index, (x, y) in enumerate(centers):
        angles = np.linspace(index * np.pi / 2, (index + 1) * np.pi / 2, 25)
        corners.extend(np.column_stack((x + radius * np.cos(angles), y + radius * np.sin(angles))))
    return CrossSection([np.asarray(corners)])


def outer(inset=0):
    return rounded_rectangle(WIDTH - 2 * inset, LENGTH - 2 * inset, RADIUS - inset)


INNER = rounded_rectangle(INNER_WIDTH, INNER_LENGTH, INNER_RADIUS)
# Thin the sidewalls inward while retaining the original mating rim profile.
WALL_CAVITY = INNER.offset(SIDE_WALL_REDUCTION)


def prism(section, start, end):
    return section.extrude(end - start).translate((0, 0, start))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cylinder(cx, cy, diameter, start, end):
    return Manifold.cylinder(end - start, diameter / 2, circular_segments=72).translate((cx, cy, start))


def pocket(x0, x1, y0, y1, ceiling):
    return box(x0, x1, y0, y1, LIP_START - 0.3, ceiling)


def usb_profile():
    run = USB_WIDTH - 2 * USB_RADIUS
    shape = CrossSection.square((run, 2 * USB_RADIUS), center=True)
    for x in (-run / 2, run / 2):
        shape += CrossSection.circle(USB_RADIUS, 96).translate((x, 0))
    shape = shape.translate((USB_X, USB_Z))
    return shape.extrude(7).rotate((90, 0, 0)).translate((0, 33, 0))


def snap_placements():
    """Map right-wall snap geometry at Y=0 to each mounting location."""
    for y in SNAP_STATIONS:
        yield ((1, 0, 0, 0), (0, 1, 0, y), (0, 0, 1, 0))
        yield ((-1, 0, 0, 0), (0, 1, 0, y), (0, 0, 1, 0))
    front_offset = (INNER_LENGTH - INNER_WIDTH) / 2
    for x in FRONT_SNAP_STATIONS:
        yield ((0, -1, 0, x), (1, 0, 0, front_offset), (0, 0, 1, 0))


def tray():
    cavity = prism(outer(TRAY_WALL_THICKNESS), FLOOR, LAP_FLOOR)
    # Thin only the rear wall span below the connector openings.
    rear_region = box(TERMINAL_LEFT, HEADER_RIGHT, -32, -28.20,
                      FLOOR - 0.05, 5.10)
    cavity += rear_region ^ prism(outer(TRAY_REAR_WALL_THICKNESS), FLOOR, LAP_FLOOR)
    # Keep the original inner face locally around each snap seat.
    seat_land = box(20.58, 21.10, -SNAP_CLEAR_HALF_WIDTH - 0.40,
                    SNAP_CLEAR_HALF_WIDTH + 0.40, 5.62, LAP_FLOOR + 0.02)
    for placement in snap_placements():
        cavity -= seat_land.transform(placement)
    body = prism(outer(), 0, SEAM) - cavity
    body -= prism(outer(0.75), LAP_FLOOR, SEAM + 0.05)
    # Sealant channel in the outer shoulder. The lid presents a flat mating face.
    bead_channel = outer(0.16) - outer(0.61)
    body -= prism(bead_channel, SEAM - 0.28, SEAM + 0.05)

    body -= usb_profile()
    body -= box(USB_LEFT + 0.10, USB_RIGHT - 0.10, 26, 33, USB_Z, SEAM + 0.10)
    body -= box(TERMINAL_LEFT, HEADER_RIGHT, -32, -28.15, 5.05, SEAM + 0.10)
    body -= prism(control_opening(), CONTROL_GUARD_TOP, SEAM + 0.10)
    # Carry the full tray wall up to the button. Leave room for the lid lip
    # at both ends and stop outside the PCB so it can still drop straight in.
    body += box(-WIDTH / 2, -WIDTH / 2 + TRAY_WALL_THICKNESS,
                CONTROL_Y_MIN + CONTROL_GUARD_GAP, CONTROL_Y_MAX - CONTROL_GUARD_GAP,
                LAP_FLOOR - 0.05, CONTROL_GUARD_TOP)

    # Leave a small closing clearance above the hook's retaining face.
    seat = box(20.40, 21.18, -SNAP_CLEAR_HALF_WIDTH, SNAP_CLEAR_HALF_WIDTH, 5.89, 6.75)
    for placement in snap_placements():
        body -= seat.transform(placement)

    for x, y in MOUNT_HOLES:
        body += cylinder(x, y, 4.8, FLOOR - 0.05, PCB_BOTTOM)
        body -= cylinder(x, y, SCREW_CLEAR_D, -0.05, PCB_BOTTOM + 0.05)
        cone_start = HEAD_RECESS_DEPTH - HEAD_CONE_LENGTH
        head_seat = Manifold.cylinder(
            HEAD_CONE_LENGTH, HEAD_RECESS_D / 2, SCREW_CLEAR_D / 2, 72
        ).translate((x, y, cone_start))
        body -= cylinder(x, y, HEAD_RECESS_D, -0.05, cone_start) + head_seat
    for x, y in PCB_SUPPORTS:
        body += cylinder(x, y, PCB_SUPPORT_D, FLOOR - 0.05, PCB_BOTTOM)
    return body


def control_opening():
    outer_x = -WIDTH / 2 - 2.0
    return rounded_rectangle(
        CONTROL_INNER_X - outer_x, CONTROL_Y_MAX - CONTROL_Y_MIN, 1.25
    ).translate(((CONTROL_INNER_X + outer_x) / 2, (CONTROL_Y_MIN + CONTROL_Y_MAX) / 2))


def control_guard():
    """Bridge the ends of the liner above the PCB edge, level with RESET."""
    x0 = -WIDTH / 2 + TRAY_WALL_THICKNESS + CONTROL_GUARD_GAP
    y0, y1 = CONTROL_Y_MIN, CONTROL_Y_MAX
    # Round the two inside corners where the bridge meets the end walls.
    radius = 0.60
    notch = rounded_rectangle(
        CONTROL_INNER_X - CONTROL_GUARD_X, y1 - y0 + 0.10, radius
    ).translate(((CONTROL_INNER_X + CONTROL_GUARD_X) / 2, (y0 + y1) / 2))
    # Embed both ends in the liner to avoid coincident faces at the joins.
    band = CrossSection.square((CONTROL_GUARD_X + radius - x0, y1 - y0 + 0.40)).translate(
        (x0, y0 - 0.20)
    )
    return prism(band - notch, CONTROL_LINER_BOTTOM + 0.25, CONTROL_GUARD_TOP)


def top_controls(body):
    support_top = ROOF_UNDERSIDE + 0.18
    through_top = HEIGHT + 0.10

    # One rounded opening wraps from the roof down through the left wall.
    opening = control_opening()
    # Line the three cut edges below the roof.
    liner_blank = opening.offset(CONTROL_LINER_THICKNESS) ^ outer()
    liner = prism(liner_blank, CONTROL_LINER_BOTTOM, support_top)
    liner -= prism(outer() - WALL_CAVITY.offset(-0.15), CONTROL_LINER_BOTTOM, SEAM + 0.025)
    # Leave 1 mm over the measured tops of the RESET-side components
    # and the DIP switch leads; the remaining liner reaches the board.
    liner -= box(-13.80, -12.18, 0.45, 1.02, CONTROL_LINER_BOTTOM - 0.10, 6.70)
    liner -= box(-10.20, -8.85, 2.20, 5.84, CONTROL_LINER_BOTTOM - 0.10, 7.39)
    liner -= box(-10.20, -8.85, 5.84, 15.62, CONTROL_LINER_BOTTOM - 0.10, 7.73)
    # Taper four local gussets into the roof. The opening cutter trims
    # their inner faces, so the usable control opening keeps its profile.
    for x0, x1, y0, y1 in (
        (-20.05, -18.15, CONTROL_Y_MIN - 0.65, CONTROL_Y_MIN + 0.10),
        (-20.05, -18.15, CONTROL_Y_MAX - 0.10, CONTROL_Y_MAX + 0.65),
        (CONTROL_INNER_X - 0.55, CONTROL_INNER_X + 0.65, 2.00, 3.95),
        (CONTROL_INNER_X - 0.55, CONTROL_INNER_X + 0.65, 14.35, 16.30),
    ):
        foot = box(x0, x1, y0, y1, ROOF_UNDERSIDE - 1.20, ROOF_UNDERSIDE - 1.16)
        root = box(x0 - 0.50, x1 + 0.50, y0 - 0.50, y1 + 0.50,
                   ROOF_UNDERSIDE - 0.04, support_top)
        if CONTROL_ROOF_GUSSETS:
            liner += (foot + root).hull()
    body = (body + liner) - prism(opening, CONTROL_LINER_BOTTOM - 0.10, through_top)
    body += control_guard()

    # Individual channels hide the PCB and leave space above the LED packages.
    throat_start = LED_GUIDE_BOTTOM - 0.06
    throat_length = 1.0
    for xs in LED_X_GROUPS:
        body += box(xs[0] - 1.25, xs[-1] + 1.25,
                    LED_Y - 1.58, LED_Y + 1.58, LED_GUIDE_BOTTOM, support_top)
        for x in xs:
            # Narrow the last millimeter over the LED to mask the board
            # around the package while retaining the larger top opening.
            throat = CrossSection.square((0.68, 1.37), center=True).extrude(
                throat_length, scale_top=(1.20 / 0.68, 1.90 / 1.37)
            ).translate((x, LED_Y, throat_start))
            body -= throat + box(x - 0.60, x + 0.60, LED_Y - 0.95,
                                 LED_Y + 0.95, throat_start + throat_length, through_top)
    return body


def lid_mating_rim():
    return prism(outer(0.94) - INNER, LIP_START, SEAM + 0.06)


def snap_arm():
    # Profile in X/Z, extruded across the width of the arm.
    profile = CrossSection([np.array([
        (19.64, 5.75), (20.34, 5.75), (20.99, 6.43),
        (20.99, 6.60), (20.34, 6.72), (20.34, 11.92),
        (21.02, 12.55), (21.02, 13.30), (19.64, 12.40),
    ])])
    return profile.extrude(2 * SNAP_HALF_WIDTH).rotate((90, 0, 0)).translate(
        (0, SNAP_HALF_WIDTH, 0)
    )


def lid():
    body = prism(outer(), SEAM, HEIGHT - 0.35) - prism(
        WALL_CAVITY, SEAM - 0.05, ROOF_UNDERSIDE
    )
    # The top edge tapers inward by approximately 0.35 mm.
    top = outer().extrude(
        0.35, scale_top=((WIDTH - 0.7) / WIDTH, (LENGTH - 0.7) / LENGTH)
    ).translate((0, 0, HEIGHT - 0.35))
    body += top
    body += lid_mating_rim()

    # Split ports down to the bottom of the lid so it can lower over a seated PCB.
    body -= usb_profile()
    body -= pocket(TERMINAL_LEFT, TERMINAL_RIGHT, -32, -25.8, TERMINAL_CEILING)
    body -= pocket(HEADER_LEFT, HEADER_RIGHT, -32, -24.5, HEADER_CEILING)
    # Close the rear side gaps with three ribs. Keep the reduced profile
    # through the mating envelope and reinforce the divider above the header.
    rear_inner_face = -INNER_LENGTH / 2
    rib_back = rear_inner_face - 0.25
    rib_bottom = PCB_BOTTOM + PCB_THICKNESS + REAR_RIB_PCB_CLEARANCE
    rib_top = ROOF_UNDERSIDE + 0.18
    rib_envelope = prism(outer(0.20), rib_bottom, rib_top)
    # Both side ribs stop at the same station. The right rib stays narrower
    # to clear the header and its connector.
    side_rib_end = -1.40
    for x0, x1, rib_front in [
        (-21.1, -18.42, side_rib_end),
        (-3.18, -2.12, -6.85),
        (19.12, 21.1, side_rib_end),
    ]:
        rib = box(x0, x1, rib_back, rib_front, rib_bottom, rib_top) ^ rib_envelope
        rib -= prism(outer() - WALL_CAVITY.offset(-0.15), rib_bottom - 0.05, SEAM + 0.025)
        body += rib
    body += box(-3.18, -1.41, rib_back, -6.85, HEADER_CEILING + 0.02, rib_top)
    # Fill the roof between the header rails. Stop above the mating envelope.
    body += box(-2.32, 19.32, rear_inner_face - 0.10, -16.80,
                HEADER_CEILING + 0.04, rib_top) ^ rib_envelope
    # Lower the roof over the plastic header body, behind the mating face.
    body += box(-1.95, 18.80, HEADER_SEAT_START_Y, HEADER_SEAT_END_Y,
                HEADER_SEAT_Z, HEADER_CEILING + 0.20)
    for x, y in MOUNT_HOLES:
        body += cylinder(x, y, 4.30, POST_START, ROOF_UNDERSIDE + 0.18)
        body -= cylinder(x, y, PILOT_D, POST_START - 0.06, PILOT_END)
        # A short lead-in guides the screw into the blind pilot bore.
        lead = Manifold.cylinder(0.36, 1.05, PILOT_D / 2, 72)
        body -= lead.translate((x, y, POST_START - 0.02))
    # Keep the top opening close to the rear edge and relieve its underside
    # so a tool can still reach the terminal buttons at an angle.
    access_start_y = -33.5
    terminal_access = rounded_rectangle(
        TERMINAL_RIGHT - TERMINAL_LEFT - 0.10,
        TERMINAL_ACCESS_END_Y - access_start_y, 0.80
    ).translate(((TERMINAL_LEFT + TERMINAL_RIGHT) / 2,
                 (TERMINAL_ACCESS_END_Y + access_start_y) / 2))
    access_cut = prism(terminal_access, TERMINAL_CEILING - 0.40, HEIGHT + 0.10)
    body -= access_cut.transform((
        (1, 0, 0, 0),
        (0, 1, -TERMINAL_ACCESS_BEVEL, TERMINAL_ACCESS_BEVEL * HEIGHT),
        (0, 0, 1, 0),
    ))
    body = top_controls(body)
    # Free each arm from the alignment lip so it can flex on its own.
    relief = box(18.95, 21.30, -SNAP_CLEAR_HALF_WIDTH, SNAP_CLEAR_HALF_WIDTH, 5.45, 12.08)
    arm = snap_arm()
    for placement in snap_placements():
        body -= relief.transform(placement)
        body += arm.transform(placement)
    return engrave_top(body, HEIGHT, LED_X_GROUPS, DIP_SWITCH_YS)


def write_stl(solid, path):
    # Remove Boolean slivers smaller than the float precision of binary STL.
    solid = solid.simplify(0.00002)
    if str(solid.status()) != "Error.NoError" or len(solid.decompose()) != 1:
        raise ValueError(f"Expected one closed solid for {path.name}: {solid.status()}")
    mesh = solid.to_mesh()
    triangles = np.asarray(mesh.vert_properties)[np.asarray(mesh.tri_verts), :3]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    if np.any(lengths <= 0):
        raise ValueError(f"Degenerate STL triangles in {path.name}")
    records = np.zeros(len(triangles), dtype=[("normal", "<f4", 3), ("vertex", "<f4", (3, 3)), ("attribute", "<u2")])
    records["normal"] = normals / lengths
    records["vertex"] = triangles
    with path.open("wb") as file:
        file.write(b"LINK4 rear-screw enclosure | millimeters".ljust(80))
        file.write(len(triangles).to_bytes(4, "little"))
        records.tofile(file)


if __name__ == "__main__":
    lower, upper = tray(), lid()
    if (lower ^ upper).volume() > 1e-5:
        raise ValueError("The lid and tray overlap in assembly coordinates")
    write_stl(lower, DIRECTORY / "rear_screw_tray.stl")
    write_stl(upper.rotate((180, 0, 0)).translate((0, 0, HEIGHT)), DIRECTORY / "rear_screw_lid.stl")

