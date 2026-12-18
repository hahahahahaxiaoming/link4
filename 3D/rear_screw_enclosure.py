"""Build the JLINKV9 enclosure with hidden snaps and optional countersunk screws.

Dimensions in millimeters. The tray is built exterior down. The lid shares
assembly coordinates until export. Requires NumPy and manifold3d 3.5.5.
"""
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold

DIRECTORY = Path(__file__).resolve().parent
ROOF_UNDERSIDE = 14.35
PCB_BOTTOM, PCB_THICKNESS = 3.75, 1.58616
MOUNT_HOLES = [
    (-17.01254, 25.71485), (16.98754, 25.71485),
    (-17.01254, -6.28521), (16.98754, -6.28521),
]
PCB_SUPPORTS = ((14.0, -24.5), (-14.5, -20.8))
POST_START = PCB_BOTTOM + PCB_THICKNESS + 0.06
PILOT_D, PILOT_END = 1.60, 10.25
CLEAR_D = 2.15

USB_X, USB_Z = -0.0125, 7.00616
USB_WIDTH, USB_RADIUS = 9.74, 1.93
TERMINAL_LEFT, TERMINAL_RIGHT = -18.50, -3.11
# H9 pin centres span X -0.47748 .. 17.30252 and Z 6.56616 .. 9.10616.
# Allow 0.22 .. 0.27 around an array of sixteen 2.54 mm square housings.
HEADER_LEFT, HEADER_RIGHT = -1.97, 18.80
REAR_SILL, HEADER_CEILING = 5.05, 10.64
CONTROL_Y_MIN, CONTROL_Y_MAX = 1.55, 16.75
CONTROL_GUARD_TOP = PCB_BOTTOM + PCB_THICKNESS + 2.01
LED_X_GROUPS = (
    (-12.999, -11.385, -9.738, -8.092),
    (7.747, 9.406, 11.059, 12.719),
)
LED_Y = 26.186

WIDTH, LENGTH = 43.72, 60.46
CORNER_RADIUS = 4.30
WALL = 1.08
FLOOR, HEIGHT = WALL, ROOF_UNDERSIDE + WALL
FRONT_SEAM, SEAM = 7.80, 9.60
STEP_Y = 24.60
STATIONS = (-12.25, 21.45)
ARM_WIDTH, ENGAGEMENT = 3.20, 0.38
INNER_FACE = 20.20
ARM_OUTER, ARM_INNER = 19.92, 18.82
TIP_Z, RAMP_END = 6.34, 7.00
SHOULDER, RELEASE_SLOPE = 8.36, 0.60
WINDOW_CEILING = SHOULDER + 0.14
WINDOW_HALF, CATCH_HALF = 1.95, 3.05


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


def prism(section, start, end):
    return section.extrude(end - start).translate((0, 0, start))


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cylinder(cx, cy, diameter, start, end):
    return Manifold.cylinder(end - start, diameter / 2, circular_segments=72).translate((cx, cy, start))


def usb_opening(open_top=False):
    """Capsule in XZ, open above the centreline for vertical board insertion."""
    half_run = USB_WIDTH / 2 - USB_RADIUS
    profile = CrossSection.square((2 * half_run, 2 * USB_RADIUS), center=True)
    for x in (-half_run, half_run):
        profile += CrossSection.circle(USB_RADIUS, 96).translate((x, 0))
    if open_top:
        # Straight sides above the centreline let the PCB drop in vertically.
        profile += CrossSection.square((USB_WIDTH, 3)).translate((-USB_WIDTH / 2, 0))
    return profile.extrude(7).rotate((90, 0, 0)).translate((USB_X, 33, USB_Z))


def perimeter(inset=0):
    return rounded_rectangle(WIDTH - 2 * inset, LENGTH - 2 * inset, CORNER_RADIUS - inset)


def rear_opening(left, right, end_y, bottom, top):
    """Ease the outer ends of both connector openings into the rear arcs."""
    # The flange flares only at the curved outer edge. The straight guide
    # behind it defines the clear width of the plug passage.
    opening = box(left, right, -32, end_y, bottom, top)
    # (jamb X, start Y, outward X per mm toward the rear). The openings end
    # at different distances from the corner centres, so the bevels differ.
    for x, y, slope in ((TERMINAL_LEFT, -29.51, -0.59), (HEADER_RIGHT, -29.20, 0.65)):
        if x not in (left, right):
            continue
        # Overlap the rectangular cutter slightly at the inner end of the flare.
        inside = x - 0.4 * slope
        path = np.array([(inside, y + 0.4), (inside, y - 2), (x + 2 * slope, y - 2)])
        if slope < 0:
            path = path[::-1]
        opening += prism(CrossSection([path]), bottom, top)
    return opening


def placements():
    for y in STATIONS:
        for sign in (1, -1):
            yield ((sign, 0, 0, 0), (0, 1, 0, y), (0, 0, 1, 0))


def tray():
    shell = perimeter()
    body = prism(shell, 0, SEAM) - prism(perimeter(WALL), FLOOR, SEAM + 0.1)
    # Lower the joint around the USB end only. The sides stay continuous
    # outside all four catches. The short step also registers the halves.
    body -= box(-23, 23, STEP_Y, 32, FRONT_SEAM, SEAM + 0.1)
    body -= usb_opening(open_top=True)
    body -= rear_opening(TERMINAL_LEFT, HEADER_RIGHT, -28, REAR_SILL, SEAM + 0.1)
    body -= box(-23, -19, CONTROL_Y_MIN, CONTROL_Y_MAX, CONTROL_GUARD_TOP, SEAM + 0.1)

    # Local stops locate the PCB when the enclosure is used without screws.
    # The stops end below every connector and above the bottom of the board.
    for sign in (-1, 1):
        for y in (-22, 19):
            body += box(20.20, 21.0, y - 2, y + 2, FLOOR - 0.05, 5.0).translate(
                (0 if sign > 0 else -41.20, 0, 0))
        for x in (-10, 10):
            body += box(x - 2, x + 2, 28.90, 29.5, FLOOR - 0.05, 5.0).translate(
                (0, 0 if sign > 0 else -58.40, 0))

    # The blind pocket is added to the inside of a 1.08 mm skin. Its two
    # cheeks and retaining bar are 1.10 mm wide. Nothing pierces the skin.
    pad = box(INNER_FACE, 21, -CATCH_HALF, CATCH_HALF, 5.72, SEAM)
    pocket = box(20, 21.1, -WINDOW_HALF, WINDOW_HALF, 5.65, WINDOW_CEILING)
    for placement in placements():
        body += (pad - pocket).transform(placement)

    # Keep the original 4 mm head recess and 90 degree seating cone.
    # Tie each support into the nearest wall without filling the whole corner.
    for x, y in MOUNT_HOLES:
        seat = cylinder(x, y, 6.20, FLOOR - 0.05, PCB_BOTTOM)
        edge = 21 if x > 0 else -21
        seat += box(min(edge, x), max(edge, x), y - 2.0, y + 2.0, FLOOR - 0.05, PCB_BOTTOM)
        if y > 0:
            seat += box(min(x - 2, edge), max(x + 2, edge), y, 29.5, FLOOR - 0.05, PCB_BOTTOM)
        body += seat ^ prism(shell, 0, PCB_BOTTOM + 0.1)
        body -= cylinder(x, y, 4.0, -0.05, 1.30)
        body -= Manifold.cylinder(1.0, 2.0, 1.0, 72).translate((x, y, 1.30))
        body -= cylinder(x, y, CLEAR_D, -0.05, PCB_BOTTOM + 0.05)
    for x, y in PCB_SUPPORTS:
        body += cylinder(x, y, 3.0, FLOOR - 0.05, PCB_BOTTOM)
    return body


def arm():
    # A straight lead-in and a sloping release face let the hooks slide
    # out on opening. No tool has to pass through a sidewall toward the PCB.
    x = INNER_FACE + ENGAGEMENT
    profile = [
        (ARM_INNER, TIP_Z), (ARM_OUTER, TIP_Z), (x, RAMP_END),
        (x, SHOULDER - RELEASE_SLOPE * ENGAGEMENT),
        (ARM_OUTER, SHOULDER + RELEASE_SLOPE * (INNER_FACE - ARM_OUTER)),
    ]
    for x, r, side in ((ARM_OUTER, 0.50, 1), (ARM_INNER, 0.55, -1)):
        angles = np.linspace(0, np.pi / 2, 17)
        if side < 0:
            angles = angles[::-1]
        profile.extend((x + side * r * (1 - np.cos(t)), ROOF_UNDERSIDE - r * (1 - np.sin(t)))
                       for t in angles)
    section = CrossSection([np.asarray(profile)])
    return section.extrude(ARM_WIDTH).rotate((90, 0, 0)).translate((0, ARM_WIDTH / 2, 0))


def lid():
    roof = ROOF_UNDERSIDE
    outline = perimeter()
    body = prism(outline, FRONT_SEAM, HEIGHT) - prism(perimeter(WALL), FRONT_SEAM - 0.1, roof)
    body -= box(-23, 23, -32, STEP_Y + 0.18, FRONT_SEAM - 0.1, SEAM)
    body -= usb_opening()
    # The roof carries a short divider and side guides at the connector
    # mouths. Leave the rest of the volume over the header empty.
    left, right = TERMINAL_LEFT, HEADER_RIGHT
    a, b = TERMINAL_RIGHT, HEADER_LEFT
    # Close the visible notch under the divider at the mouth only.
    # Step back up inside the wall to keep the PCB insertion path clear.
    mouth_y = outline.bounds()[1]
    divider = box(a, b, mouth_y, -20.0, REAR_SILL + 0.14, roof + 0.1)
    body += divider - box(a - 0.1, b + 0.1, mouth_y + WALL, -19.9, 5, 5.68)
    # Keep the lower guides clear of the tray's inner corner radii.
    for x0, x1 in ((-19.60, left), (right, right + 1.10)):
        body += box(x0, x1, -29.15, -21.0, SEAM, roof + 0.1)
        body += box(x0, x1, -27.50, -21.0, 5.68, SEAM + 0.1)
    body -= rear_opening(left, a, -24.2, 5, HEIGHT + 0.1)
    body -= rear_opening(b, right, -22, 5, HEADER_CEILING)

    # Recess the end walls behind the seam and clear the components by SW1.
    opening = rounded_rectangle(14.20, CONTROL_Y_MAX - CONTROL_Y_MIN, 1.25)
    opening = opening.translate((-16.90, (CONTROL_Y_MIN + CONTROL_Y_MAX) / 2))
    surround = opening.offset(1.10, circular_segments=96)
    liner = prism(surround ^ outline, FRONT_SEAM, roof + 0.1)
    body += liner - box(-24, -20.55, -2, 20, 7, SEAM)
    for y in (CONTROL_Y_MIN - 1.10, CONTROL_Y_MAX):
        body += box(-20.55, -11.10, y, y + 1.10, 6.10, FRONT_SEAM + 0.1)
    body -= prism(opening, 6.0, HEIGHT + 0.1)
    body += box(-20.55, -19.35, CONTROL_Y_MIN - 1.10, CONTROL_Y_MAX + 1.10,
                5.65, CONTROL_GUARD_TOP)

    # Retain two optically separated LED pairs per bank with hollow guides.
    for xs in LED_X_GROUPS:
        mid = (xs[1] + xs[2]) / 2
        lo, hi = xs[0] - 0.65, xs[-1] + 0.65
        body += box(lo - 1.10, hi + 1.10, LED_Y - 2.15, LED_Y + 2.15, 7.50, roof + 0.1)
        for x0, x1 in ((lo, mid - 0.55), (mid + 0.55, hi)):
            body -= box(x0, x1, LED_Y - 1.05, LED_Y + 1.05, 7.4, HEIGHT + 0.1)

    for x, y in MOUNT_HOLES:
        body += cylinder(x, y, 4.30, POST_START, roof + 0.1)
        body -= cylinder(x, y, PILOT_D, POST_START - 0.06, PILOT_END)
        body -= Manifold.cylinder(0.36, 1.05, PILOT_D / 2, 72).translate((x, y, POST_START - 0.02))
    spring = arm()
    for placement in placements():
        body += spring.transform(placement)
    return body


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
    if abs((lower ^ upper).volume()) > 1e-5:
        raise ValueError("The lid and tray overlap in assembly coordinates")
    write_stl(lower, DIRECTORY / "rear_screw_tray.stl")
    write_stl(upper.rotate((180, 0, 0)).translate((0, 0, HEIGHT)), DIRECTORY / "rear_screw_lid.stl")

