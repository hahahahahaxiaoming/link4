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
SEAM = 5.05
LAP_FLOOR, LIP_START = 4.16, 4.38
ROOF_UNDERSIDE = 14.35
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
USB_SILL_TOP = 6.28
TERMINAL_LEFT, TERMINAL_RIGHT, TERMINAL_CEILING = -18.65, -3.12, 14.15
HEADER_LEFT, HEADER_RIGHT, HEADER_CEILING = -2.24, 19.28, 11.36
HEADER_SEAT_START_Y, HEADER_SEAT_END_Y = -22.43, -20.02
HEADER_SEAT_Z = 10.58
REAR_RIB_PCB_CLEARANCE = 0.23

CONTROL_INNER_X = -9.98
CONTROL_Y_MIN, CONTROL_Y_MAX = 1.55, 16.75
CONTROL_LINER_BOTTOM = PCB_BOTTOM + PCB_THICKNESS + 0.20
CONTROL_LINER_THICKNESS = 0.90
CONTROL_OUTER_GUARD_HEIGHT = 2.05
DIP_SWITCH_YS = (7.0, 9.54, 12.08, 14.62)
LED_X_GROUPS = (
    (-12.999, -11.385, -9.738, -8.092),
    (7.747, 9.406, 11.059, 12.719),
)
LED_Y = 26.186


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


def prism(section, start, end):
    return section.extrude(end - start).translate((0, 0, start))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cylinder(cx, cy, diameter, start, end):
    return Manifold.cylinder(end - start, diameter / 2, circular_segments=72).translate((cx, cy, start))


def pocket(x0, x1, y0, y1, ceiling):
    return box(x0, x1, y0, y1, LIP_START - 0.3, ceiling)


def usb_profile(clear_to_bottom=False):
    run = USB_WIDTH - 2 * USB_RADIUS
    shape = CrossSection.square((run, 2 * USB_RADIUS), center=True)
    for x in (-run / 2, run / 2):
        shape += CrossSection.circle(USB_RADIUS, 96).translate((x, 0))
    shape = shape.translate((USB_X, USB_Z))
    if clear_to_bottom:
        shape += CrossSection.square((USB_WIDTH + 0.10, USB_Z - 4)).translate((USB_LEFT - 0.05, 4))
    return shape.extrude(7).rotate((90, 0, 0)).translate((0, 33, 0))


def tray():
    body = prism(outer(), 0, SEAM) - prism(INNER, FLOOR, LAP_FLOOR)
    body -= prism(outer(0.75), LAP_FLOOR, SEAM + 0.05)
    # Sealant channel in the outer shoulder. The lid presents a flat mating face.
    bead_channel = outer(0.16) - outer(0.61)
    body -= prism(bead_channel, SEAM - 0.28, SEAM + 0.05)

    front_sill = box(USB_LEFT, USB_RIGHT, 29.88, LENGTH / 2, SEAM - 0.4, USB_SILL_TOP)
    body += front_sill - usb_profile()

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


def top_controls(body):
    support_top = ROOF_UNDERSIDE + 0.18
    through_top = HEIGHT + 0.10

    # One rounded opening wraps from the roof down through the left wall.
    opening = control_opening()
    # Line the three cut edges below the roof.
    liner_blank = opening.offset(CONTROL_LINER_THICKNESS) ^ outer()
    liner = prism(liner_blank, CONTROL_LINER_BOTTOM, support_top)
    # Reliefs above the small part at the RESET end, the parts beside
    # RESET, and the DIP switch leads, respectively.
    liner -= box(-13.80, -12.18, 0.45, 1.02, CONTROL_LINER_BOTTOM - 0.10, 5.94)
    liner -= box(-10.20, -8.85, 2.20, 5.70, CONTROL_LINER_BOTTOM - 0.10, 6.62)
    liner -= box(-10.20, -8.85, 5.98, 15.62, CONTROL_LINER_BOTTOM - 0.10, 6.96)
    body = (body + liner) - prism(opening, LIP_START - 0.10, through_top)
    # A low guard across the outside edge hides the PCB below the controls.
    side_x = -WIDTH / 2
    body += box(side_x, side_x + 1.15,
                CONTROL_Y_MIN - 0.25, CONTROL_Y_MAX + 0.25,
                SEAM, SEAM + CONTROL_OUTER_GUARD_HEIGHT)
    # Restore the mating rim cut by the opening, using the same profile as
    # the neighboring lid edge.
    guard_rim = box(side_x, -INNER_WIDTH / 2,
                    CONTROL_Y_MIN - 0.25, CONTROL_Y_MAX + 0.25,
                    LIP_START, SEAM + 0.06)
    body += guard_rim ^ lid_mating_rim()

    # Individual channels end just above the LED packages and hide the PCB.
    for xs in LED_X_GROUPS:
        body += box(xs[0] - 1.25, xs[-1] + 1.25,
                    LED_Y - 1.58, LED_Y + 1.58, 6.05, support_top)
        for x in xs:
            # Narrow the last millimeter over the LED to mask the board
            # around the package while retaining the larger top opening.
            throat = CrossSection.square((0.68, 1.37), center=True).extrude(
                1.0, scale_top=(1.20 / 0.68, 1.90 / 1.37)
            ).translate((x, LED_Y, 5.99))
            body -= throat + box(x - 0.60, x + 0.60, LED_Y - 0.95,
                                 LED_Y + 0.95, 6.99, through_top)
    return body


def lid_mating_rim():
    return prism(outer(0.94) - INNER, LIP_START, SEAM + 0.06)


def lid():
    body = prism(outer(), SEAM, HEIGHT - 0.35) - prism(INNER, SEAM - 0.05, ROOF_UNDERSIDE)
    # The top edge tapers inward by approximately 0.35 mm.
    top = outer().extrude(
        0.35, scale_top=((WIDTH - 0.7) / WIDTH, (LENGTH - 0.7) / LENGTH)
    ).translate((0, 0, HEIGHT - 0.35))
    body += top
    body += lid_mating_rim()

    # Split ports down to the bottom of the lid so it can lower over a seated PCB.
    body -= usb_profile(clear_to_bottom=True)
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
    return engrave_top(top_controls(body), HEIGHT, LED_X_GROUPS, DIP_SWITCH_YS)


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

