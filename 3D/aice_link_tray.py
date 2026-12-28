"""AICE_LINK open tray, in mm. Run with Python and cadquery-ocp-novtk 7.9.3.1.1.

The STEP shares the PCB's coordinate system (board underside at Z=0).
The binary STL is lifted onto the build plate. Only the tray is exported.
"""
from pathlib import Path

from OCP.BRep import BRep_Tool
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepFilletAPI import BRepFilletAPI_MakeChamfer, BRepFilletAPI_MakeFillet
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

OUT = Path(__file__).resolve().parent
# Assembly coordinates from AICE_LINK.step. The USB-C face is at X=-1.0876.
CX, CY = 20.32, 10.16
IX0, IX1, IY0, IY1 = -0.18, 40.84, -0.18, 20.52
WALL = 1.20
X0, X1 = IX0 - WALL, IX1 + WALL
Y0, Y1 = IY0 - WALL, IY1 + WALL
# PCB underside and the four support faces are at Z=0.
STANDOFF, FLOOR = 2.00, 1.80
BED = -STANDOFF
BOTTOM = BED - FLOOR
USB_A_TOP = 7.950051
RIM = USB_A_TOP + 2.00
HOLES = [(x, y) for x in (2.500005, 38.140076) for y in (2.500005, 17.820036)]
BOSS_R = 2.10
# 2 x 3 mm plastic screws pass through the 1 mm PCB, leaving 0.3 mm tip clearance.
PILOT_D, PILOT_DEPTH = 1.60, 2.30
ENTRY_D, ENTRY_DEPTH = 2.10, 0.25
# Centre along the wall, Z centre, width, height and corner radius.
# J1 shell is 8.94 x 3.20 mm with 1.045 mm corners. Allow 0.10 mm per side.
USB_C = (10.16, 2.65, 9.14, 3.40, 1.145)
USB_A = (18.23724, 4.45, 13.30, 6.10, 0.85)
HEADER_WIDTH = 13.60


def explore(shape, kind):
    it = TopExp_Explorer(shape, kind)
    while it.More():
        yield it.Current()
        it.Next()


def block(x0, x1, y0, y1, z0, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def blend(shape, radius, select, chamfer=False):
    """Select edges by midpoint and absolute endpoint displacements."""
    op = (BRepFilletAPI_MakeChamfer if chamfer else BRepFilletAPI_MakeFillet)(shape)
    for item in explore(shape, TopAbs_EDGE):
        edge = TopoDS.Edge_s(item)
        a = BRep_Tool.Pnt_s(TopExp.FirstVertex_s(edge))
        b = BRep_Tool.Pnt_s(TopExp.LastVertex_s(edge))
        mid = [(p + q) / 2 for p, q in zip(a.Coord(), b.Coord())]
        delta = [abs(p - q) for p, q in zip(a.Coord(), b.Coord())]
        if select(*mid, *delta):
            op.Add(radius, edge)
    return op.Shape()


def outline(x0, x1, y0, y1, z0, z1, radius):
    return blend(block(x0, x1, y0, y1, z0, z1), radius,
                 lambda x, y, z, dx, dy, dz: dz > 0.1)


def window(side, dimensions):
    center, z_center, width, span, radius = dimensions
    lo, hi = center - width / 2, center + width / 2
    sill, top = z_center - span / 2, z_center + span / 2
    if side == 'south':
        cut = block(lo, hi, Y0 - 1, IY0 + 0.1, sill, top)
    else:
        cut = block(X0 - 1, IX0 + 0.1, lo, hi, sill, top)
    return blend(cut, radius, lambda x, y, z, dx, dy, dz:
                 (dy if side == 'south' else dx) > 1)


def corner(x, y):
    # Tie the support into both walls. The rounded inner corner clears the pin tails.
    xa, xb = (IX0 - 0.20, x + BOSS_R) if x < CX else (x - BOSS_R, IX1 + 0.20)
    ya, yb = (IY0 - 0.20, y + BOSS_R) if y < CY else (y - BOSS_R, IY1 + 0.20)
    pad = block(xa, xb, ya, yb, BED - 0.1, 0)
    # The H1 insulator hangs down almost to Z=0 beyond the end of the PCB.
    # Clip the outer corner, keeping the load path to each long wall intact.
    pad = blend(pad, 2.50, lambda u, v, z, dx, dy, dz:
                dz > 1 and (u - x) * (CX - x) < 0 and (v - y) * (CY - y) > 0, chamfer=True)
    return blend(pad, BOSS_R, lambda u, v, z, dx, dy, dz:
                 dz > 1 and (u - x) * (CX - x) > 0 and (v - y) * (CY - y) > 0)


def tray():
    if -BOTTOM - PILOT_DEPTH < 1.0 - 1e-6:
        raise ValueError('Keep at least 1 mm of material under each blind pilot')
    body = outline(X0, X1, Y0, Y1, BOTTOM, RIM, 2.50)
    body = blend(body, 0.40, lambda x, y, z, *d: abs(z - BOTTOM) < 1e-6, chamfer=True)
    cavity = outline(IX0, IX1, IY0, IY1, BED, RIM + 1, 1.40)
    body = BRepAlgoAPI_Cut(body, cavity).Shape()
    # The projecting five-pin header drops through this slot as the board pivots.
    slot = block(IX1 - 0.1, X1 + 1, CY - HEADER_WIDTH / 2, CY + HEADER_WIDTH / 2, -0.22, RIM + 1)
    slot = blend(slot, 0.55, lambda x, y, z, dx, dy, dz: z < 0 and dx > 1)
    body = BRepAlgoAPI_Cut(body, slot).Shape()
    body = blend(body, 0.65, lambda x, y, z, dx, dy, dz:
                 abs(z - RIM) < 1e-6 and x > IX1 and abs(dx - (X1 - IX1)) < 1e-6)
    body = blend(body, 0.20, lambda x, y, z, dx, dy, dz:
                 abs(z - RIM) < 1e-6 and dx > 25)
    for side, dims in [('west', USB_C), ('south', USB_A)]:
        body = BRepAlgoAPI_Cut(body, window(side, dims)).Shape()
    # Lead-in on the inside for tilted insertion of the USB-C receptacle.
    body = blend(body, 0.24, lambda x, y, z, dx, dy, dz:
                 abs(x - IX0) < 1e-6 and abs(z - USB_C[1]) < 2 and dy > 3, chamfer=True)
    # Keep the USB-A guides tight at the inside, flare the entry for the plug.
    body = blend(body, 0.60, lambda x, y, z, dx, dy, dz:
                 abs(y - Y0) < 1e-6 and abs(z - USB_A[1]) < 3.5 and dx > 10, chamfer=True)
    for x, y in HOLES:
        body = BRepAlgoAPI_Fuse(body, corner(x, y)).Shape()
        axis = gp_Ax2(gp_Pnt(x, y, 0), gp_Dir(0, 0, -1))
        pilot = BRepPrimAPI_MakeCylinder(axis, PILOT_D / 2, PILOT_DEPTH).Shape()
        lead = BRepPrimAPI_MakeCone(axis, ENTRY_D / 2, PILOT_D / 2, ENTRY_DEPTH).Shape()
        body = BRepAlgoAPI_Cut(body, pilot).Shape()
        body = BRepAlgoAPI_Cut(body, lead).Shape()
    solids = list(explore(body, TopAbs_SOLID))
    if len(solids) != 1 or not BRepCheck_Analyzer(body).IsValid():
        raise ValueError('Expected one valid tray solid')
    return solids[0]


def export(body):
    step = STEPControl_Writer()
    if step.Transfer(body, STEPControl_AsIs) != IFSelect_RetDone:
        raise RuntimeError('STEP transfer failed')
    if step.Write(str(OUT / 'AICE_LINK_tray.step')) != IFSelect_RetDone:
        raise RuntimeError('STEP export failed')
    lift = gp_Trsf()
    lift.SetTranslation(gp_Vec(0, 0, -BOTTOM))
    printable = body.Moved(TopLoc_Location(lift))
    BRepMesh_IncrementalMesh(printable, 0.005, False, 0.09, True)
    stl = StlAPI_Writer()
    stl.ASCIIMode = False
    if not stl.Write(printable, str(OUT / 'AICE_LINK_tray.stl')):
        raise RuntimeError('STL export failed')


if __name__ == '__main__':
    export(tray())
