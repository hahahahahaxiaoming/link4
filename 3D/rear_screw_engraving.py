"""Top-face engraving layout for the LINK4 shell. Dimensions in mm."""
import json
import subprocess
from functools import lru_cache

import numpy as np
from manifold3d import CrossSection, FillRule

ENGRAVING_DEPTH = 0.35
# Move the five pinout lines together toward the terminal edge.
PINOUT_OFFSET_Y = -1.40
PIN_ROWS = (
    ("GD", "TCK", "TMS", "VREF", "nRST", "TDO", "TDI", "NC"),
    ("GD", "GD", "RXD", "TXD", "Uref", "TRST", "3V3", "5V"),
)

# Use Windows' Arial Bold outlines so the annotations stay editable as text.
# Flatten vector contours at a large font size before scaling to millimeters.
FONT_OUTLINES = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$family = [System.Drawing.FontFamily]::new('Arial')
$format = [System.Drawing.StringFormat]::GenericTypographic
$result = @{}
$words = ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
foreach ($word in $words) {
    $path = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $path.AddString($word, $family, 1, 100, [System.Drawing.PointF]::Empty, $format)
    $path.Flatten($null, 0.16)
    $contours = [Collections.Generic.List[object]]::new()
    $contour = [Collections.Generic.List[object]]::new()
    $points = $path.PathPoints
    $types = $path.PathTypes
    for ($i = 0; $i -lt $points.Length; $i++) {
        $contour.Add(@($points[$i].X, -$points[$i].Y))
        if ($types[$i] -band 128) {
            $contours.Add($contour.ToArray())
            $contour.Clear()
        }
    }
    $result[$word] = $contours.ToArray()
    $path.Dispose()
}
$family.Dispose()
ConvertTo-Json -InputObject $result -Depth 6 -Compress
"""


def outline_sections(words):
    process = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", FONT_OUTLINES],
        input=json.dumps(sorted(set(words) | {"H"})),
        text=True,
        capture_output=True,
        check=True,
    )
    outline = json.loads(process.stdout)
    return {
        word: CrossSection([np.asarray(contour) for contour in contours], FillRule.EvenOdd)
        for word, contours in outline.items()
    }


@lru_cache(maxsize=2)
def engraving_layout(led_x_groups, dip_switch_ys):
    # (text, x, y, cap height, maximum width, left-aligned)
    labels = [
        ("USB-C", 0, 25.1, 1.50, 8.0, False),
        ("RESET", -8.65, 3.865, 1.55, 7.5, True),
        ("JTAG & UART", 0.0, -13.1 + PINOUT_OFFSET_Y, 1.72, 19.0, False),
        ("RS485", -14.23, -20.85 + PINOUT_OFFSET_Y, 1.50, 6.8, False),
        ("CAN", -7.23, -20.85 + PINOUT_OFFSET_Y, 1.50, 5.0, False),
        ("JTAG & UART", 8.42, -28.35, 1.55, 17.0, False),
    ]
    led_pairs = (led_x_groups[0][:2], led_x_groups[0][2:],
                 led_x_groups[1][:2], led_x_groups[1][2:])
    for text, xs, width in zip(("RS485", "CAN", "UART", "JLINK"), led_pairs,
                               (3.35, 2.65, 3.00, 3.10)):
        spacing = -0.23 if text in ("RS485", "UART") else 0.23
        labels.append((text, sum(xs) / 2 + spacing, 23.35, 1.10, width, False))
    dip_labels = ("1 LINK-3V3", "2 UART-3V3", "3 CAN 120R", "4 485 120R")
    labels.extend((word, -8.65, y, 1.56, 16.0, True)
                  for word, y in zip(dip_labels, reversed(dip_switch_ys)))
    for row, y in zip(PIN_ROWS, (-16.30, -18.95)):
        labels.extend((text, -16.1 + 4.6 * column, y + PINOUT_OFFSET_Y, 1.52, 4.05, False)
                      for column, text in enumerate(row))
    labels.extend((text, x, -23.15 + PINOUT_OFFSET_Y, 1.52, 2.15, False)
                  for text, x in zip("ABLH", (-15.98, -12.48, -8.98, -5.48)))

    outlines = outline_sections(label[0] for label in labels)
    _, reference_y0, _, reference_y1 = outlines["H"].bounds()
    cap_height = reference_y1 - reference_y0
    shapes = []
    for text, x, y, height, width, align_left in labels:
        outline = outlines[text]
        x0, y0, x1, y1 = outline.bounds()
        scale_y = height / cap_height
        scale_x = min(scale_y, width / (x1 - x0))
        anchor_x = x0 if align_left else (x0 + x1) / 2
        outline = outline.translate((-anchor_x, -(y0 + y1) / 2))
        outline = outline.scale((scale_x, scale_y)).offset(0.045).translate((x, y))
        shapes.append((text, outline))
    return shapes


def engrave_top(body, lid_height, led_x_groups, dip_switch_ys):
    outlines = engraving_layout(led_x_groups, dip_switch_ys)
    section = CrossSection.compose([outline for _, outline in outlines])
    cutter = section.extrude(ENGRAVING_DEPTH + 0.07).translate(
        (0, 0, lid_height - ENGRAVING_DEPTH)
    )
    return body - cutter

