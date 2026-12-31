"""Data hall MEP coordination model - MDC-2026-014, Data Hall 1 (dc_model hall_seed000_d000).

Builds the hall background (access floor, columns, racks, in-row and perimeter CRAHs, PDUs,
cold-aisle containment, sprinkler heads) and routes telecom tray, busway and chilled water
overhead as straight axis-aligned segments. Writes IFC4 to sys.argv[1].
All values below were read off sheets A-101, A-301, A-601, A-602, M-101, E-101, F-101
and are baked in as literals (no PNG is read at run time).
Units: millimetres in geometry; ObjectPlacement matrices are passed to the API in metres.
"""
import sys
import os
import json
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import ifcopenshell.api.project

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "model.ifc")

# ----------------------------------------------------------------------------------------
# Drawing data (mm, origin = SW internal corner, x east, y north, z above finished floor)
# ----------------------------------------------------------------------------------------
HALL_X_MM, HALL_Y_MM = 27000.0, 21000.0            # A-101 overall dims
TILE_MM = 600.0                                     # A-101 note 3 / A-602
FFL_MM = 0.0                                        # A-602 general construction data
SLAB_TOP_MM = -900.0
ACCESS_PANEL_THK_MM = 35.0
SOFFIT_MM = 3600.0
MIN_CLEAR_MM = 2600.0
DEFLECTOR_MM = SOFFIT_MM - 25.4                     # A-301 section: deflector 25.4 below soffit
STANDOFF_MM = 460.0
INAISLE_DEFLECTOR_MM = 1890.0                       # A-301 detail 3
CAB_DEPTH_MM, CAB_HEIGHT_MM = 1200.0, 2000.0        # A-601
BAY_W = {"C1": 600.0, "N1": 800.0, "CU": 600.0, "SP": 600.0, "G600": 600.0}
CA_EAST_EDGE_MM = 11400.0                           # A-101 note 5 (common east edge of cross aisle)
ROW_FIRST_X_MM = 1800.0                             # first tile D (index 3)

ROWS = {  # row: (centreline y A-101, facing A-601, bay sequence west->east A-601)
    "A": (3000.0, "SOUTH", "4C1 CU 3C1 N1 3C1 CU CA 6C1 SP CU 5C1"),
    "B": (6000.0, "NORTH", "4C1 CU 5C1 2N1 CU CA 7C1 SP CU 5C1"),
    "C": (8400.0, "SOUTH", "3C1 CU 6C1 2G600 CU CA N1 4C1 CU SP C1 2G600 3C1"),
    "D": (11400.0, "NORTH", "4C1 CU 3C1 2N1 2C1 CU CA 7C1 SP CU 5C1"),
    "E": (13800.0, "SOUTH", "4C1 CU 5C1 N1 C1 CU CA 6C1 SP CU 5C1"),
    "F": (16800.0, "NORTH", "4C1 CU 5C1 2G600 CU CA 2N1 5C1 SP G600 CU 4C1"),
}
ROW_LAST_TILE = {"A": "AF05", "B": "AG10", "C": "AF14", "D": "AG19", "E": "AF23", "F": "AG28"}
ROW_QTY = {"A": 22, "B": 23, "C": 18, "D": 23, "E": 22, "F": 20}

COLUMN_GRID_X = [8400.0, 16800.0, 25200.0]          # grids A, B, C
COLUMN_GRID_Y = [8400.0, 16800.0]                   # grids 1, 2
COLUMN_SIZE_MM = 600.0

PERIM_CRAH = [("CRAH-01", "B01"), ("CRAH-02", "P01"), ("CRAH-03", "AC01"), ("CRAH-04", "AQ01")]
PERIM_CRAH_W, PERIM_CRAH_D, CRAH_H = 1200.0, 900.0, 2000.0

PDU_W, PDU_D, PDU_H = 762.0, 813.0, 1959.0
PDU_OFFSET_FROM_ROW_END_MM = 1800.0                 # measured A-101/E-101; 4238 dim to PDU-06
PDUS = [("PDU-01", "A", "AJ05"), ("PDU-02", "B", "AK10"), ("PDU-03", "C", "AJ14"),
        ("PDU-04", "D", "AK19"), ("PDU-05", "E", "AJ23"), ("PDU-06", "F", "AK28")]
PDU_DEDICATED_MM = 1800.0

CONTAINMENT = [("CAC-BC", "B", "C"), ("CAC-DE", "D", "E")]
ROOF_W, ROOF_THK, ROOF_UNDERSIDE = 1400.0, 55.5, 2000.0
DOOR_THK, DOOR_H = 60.0, 2055.5
CONT_SEGMENTS_X = [(1800.0, 10200.0), (11400.0, 19800.0)]   # A-101 door marks / F-101 in-aisle heads
INAISLE_HEAD_X = [2300.0, 4766.7, 7233.3, 9700.0, 11900.0, 14366.7, 16833.3, 19300.0]

CEILING_HEADS = [(1500.0 + 3000.0 * i, 1500.0 + 3000.0 * j) for j in range(7) for i in range(9)]
RELOCATED = {(16500.0, 16500.0): (16440.0, 16500.0), (25500.0, 16500.0): (25500.0, 16460.0)}

# pathway sections (A-602)
TRAY_W, TRAY_H = 683.0, 127.0
BUS_W, BUS_H = 128.0, 147.0
PIPE_OD = 114.3
INSUL_THK = 25.4
PIPE_OD_INSUL = 168.3                               # M-101 note 4: ASTM C585 jacket OD over 25 min insulation (> 114.3 + 2 x 25.4 = 165.1)
ENTRY_XY = (0.0, 9900.0)                            # M-101 / E-101 entry marks (9900 from S wall)

# ----------------------------------------------------------------------------------------
# Derived layout
# ----------------------------------------------------------------------------------------
def tile_xy(addr):
    letters = "".join(c for c in addr if c.isalpha())
    num = int("".join(c for c in addr if c.isdigit()))
    idx = 0
    for c in letters:
        idx = idx * 26 + (ord(c) - 64)
    idx -= 1
    return idx * TILE_MM, (num - 1) * TILE_MM


def expand(seq):
    out = []
    for tok in seq.split():
        n = 1
        k = 0
        while tok[k].isdigit() and not tok.startswith("G"):
            k += 1
        if k and tok[k:] in ("C1", "N1", "CU", "SP", "G600"):
            n = int(tok[:k]); tok = tok[k:]
        out.extend([tok] * n)
    return out


racks, inrow_crahs, row_extent = [], [], {}
for row, (yc, facing, seq) in ROWS.items():
    bays = expand(seq)
    ica = bays.index("CA")
    x = ROW_FIRST_X_MM
    nr = nc = 0
    placed = []
    for k_part, (part, start) in enumerate(((bays[:ica], ROW_FIRST_X_MM), (bays[ica + 1:], CA_EAST_EDGE_MM))):
        x = start
        for b in part:
            w = BAY_W[b]
            if b in ("C1", "N1"):
                nr += 1
                placed.append(("RACK-%s%02d" % (row, nr), b, x, w))
            elif b == "CU":
                nc += 1
                inrow_crahs.append(("CRAH-%s%02d" % (row, nc), row, x, w, yc, facing))
            x += w
        if k_part == 0:
            west_end = x
            assert west_end < CA_EAST_EDGE_MM
    east_end = x
    assert nr == ROW_QTY[row], (row, nr)
    lx, _ = tile_xy(ROW_LAST_TILE[row])
    assert lx <= placed[-1][2] < lx + TILE_MM, (row, placed[-1])
    row_extent[row] = (ROW_FIRST_X_MM, east_end, west_end)
    for tag, typ, x0, w in placed:
        racks.append((tag, row, typ, x0, w, yc, facing))

# ----------------------------------------------------------------------------------------
# Routing (all overhead, single tier per service, no vertical segments).
# One line per row pair (A/B, C/D, E/F) within 2500 of both rows; lines trimmed to >= 90 % row cover.
# CHW: lines at 1900 (row A + perimeter CRAH-01..04), 7200 (B/C), 12600 (D/E), 15800 (F).
# ----------------------------------------------------------------------------------------
Z_LOW_BOTTOM = 2625.0                       # >= 2600 min clear height
Z_TRAY = Z_LOW_BOTTOM + TRAY_H / 2.0        # centreline elevations above FFL
Z_BUS = Z_LOW_BOTTOM + BUS_H / 2.0
Z_CHW = 2900.0                              # upper tier: insulated 2815.85..2984.15 (< 3114.6)
DY = 390.0                                  # tray / busway offset either side of the pair line
PAIR_Y = {"AB": 4500.0, "CD": 9900.0, "EF": 15300.0}
YT = {k: v - DY for k, v in PAIR_Y.items()}  # tray lines
YB = {k: v + DY for k, v in PAIR_Y.items()}  # busway lines
X_W = 900.0          # west spines (tray south part / busway north part)
X_TE = 20600.0       # tray east spine
X_BE = 21400.0       # busway east spine
X_CHW_SPINE = 300.0
Y_CHW = {"A+perim": 1900.0, "BC": 7200.0, "DE": 12600.0, "F": 15800.0}

def P(x, y):
    return (float(x), float(y))

tray_paths = [
    [P(0, YT["CD"]), P(X_W, YT["CD"]), P(X_TE, YT["CD"]), P(X_TE, YT["EF"]), P(3300, YT["EF"])],
    [P(X_W, YT["CD"]), P(X_W, YT["AB"]), P(18000, YT["AB"])],
]
bus_paths = [
    [P(0, YB["CD"]), P(X_W, YB["CD"]), P(X_W, YB["EF"]), P(X_BE, YB["EF"]), P(X_BE, YB["AB"]), P(3300, YB["AB"])],
    [P(X_W, YB["CD"]), P(18200, YB["CD"])],
]
chw_paths = [
    [P(0, 9900), P(X_CHW_SPINE, 9900)],
    [P(X_CHW_SPINE, 9900), P(X_CHW_SPINE, Y_CHW["DE"]), P(X_CHW_SPINE, Y_CHW["F"]), P(18600, Y_CHW["F"])],
    [P(X_CHW_SPINE, Y_CHW["DE"]), P(18200, Y_CHW["DE"])],
    [P(X_CHW_SPINE, 9900), P(X_CHW_SPINE, Y_CHW["BC"]), P(X_CHW_SPINE, Y_CHW["A+perim"]), P(25800, Y_CHW["A+perim"])],
    [P(X_CHW_SPINE, Y_CHW["BC"]), P(18200, Y_CHW["BC"])],
]

def segments(paths, z):
    segs = []
    for p in paths:
        for a, b in zip(p[:-1], p[1:]):
            segs.append(((a[0], a[1], z), (b[0], b[1], z)))
    return segs

SERVICES = {
    "TRAY": dict(segs=segments(tray_paths, Z_TRAY), cls="IfcCableCarrierSegment", pdt="CABLETRAYSEGMENT",
                 w=TRAY_W, h=TRAY_H, tag="CT-1", name="Telecom cable tray (ladder) 683x127",
                 sys_cls="IfcDistributionSystem", sys_pdt="DATA"),
    "BUSWAY": dict(segs=segments(bus_paths, Z_BUS), cls="IfcCableSegment", pdt="BUSBARSEGMENT",
                   w=BUS_W, h=BUS_H, tag="BW-1", name="Power busway 128x147",
                   sys_cls="IfcDistributionSystem", sys_pdt="ELECTRICAL"),
    "CHW": dict(segs=segments(chw_paths, Z_CHW), cls="IfcPipeSegment", pdt="RIGIDSEGMENT",
                w=PIPE_OD_INSUL, h=PIPE_OD_INSUL, tag="CHW-1", name="Chilled water DN100 + 25.4 insulation",
                sys_cls="IfcDistributionSystem", sys_pdt="CHILLEDWATER"),
}

# ----------------------------------------------------------------------------------------
# IFC authoring
# ----------------------------------------------------------------------------------------
api = ifcopenshell.api
f = ifcopenshell.api.project.create_file(version="IFC4")
project = api.run("root.create_entity", f, ifc_class="IfcProject", name="MDC-2026-014 Data Hall 1")
lu = api.run("unit.add_si_unit", f, unit_type="LENGTHUNIT", prefix="MILLI")
au = api.run("unit.add_si_unit", f, unit_type="AREAUNIT")
vu = api.run("unit.add_si_unit", f, unit_type="VOLUMEUNIT")
pu = api.run("unit.add_si_unit", f, unit_type="PLANEANGLEUNIT")
api.run("unit.assign_unit", f, units=[lu, au, vu, pu])
project.UnitsInContext.Units = [lu, au, vu, pu]   # fixed order (determinism)
model_ctx = api.run("context.add_context", f, context_type="Model")
body = api.run("context.add_context", f, context_type="Model", context_identifier="Body",
               target_view="MODEL_VIEW", parent=model_ctx)
site = api.run("root.create_entity", f, ifc_class="IfcSite", name="Meridian Data Center")
building = api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Phase 1")
storey = api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Data Hall 1")
storey.Elevation = 0.0
space = api.run("root.create_entity", f, ifc_class="IfcSpace", name="DATA HALL 1")
api.run("aggregate.assign_object", f, relating_object=project, products=[site])
api.run("aggregate.assign_object", f, relating_object=site, products=[building])
api.run("aggregate.assign_object", f, relating_object=building, products=[storey])
api.run("aggregate.assign_object", f, relating_object=storey, products=[space])
I4 = np.eye(4)
for e in (site, building, storey, space):
    api.run("geometry.edit_object_placement", f, product=e, matrix=I4.copy())

contained = []


def place(prod, origin_mm, xdir=(1.0, 0.0, 0.0), zdir=(0.0, 0.0, 1.0)):
    z = np.array(zdir, float); x = np.array(xdir, float)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = x, y, z
    m[:3, 3] = np.array(origin_mm, float) / 1000.0     # API expects metres (is_si=True)
    api.run("geometry.edit_object_placement", f, product=prod, matrix=m, is_si=True)


def extrusion(profile, depth, pos=(0.0, 0.0, 0.0)):
    ap = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([float(v) for v in pos]), None, None)
    solid = f.createIfcExtrudedAreaSolid(profile, ap, f.createIfcDirection((0.0, 0.0, 1.0)), float(depth))
    rep = f.createIfcShapeRepresentation(body, "Body", "SweptSolid", [solid])
    return f.createIfcProductDefinitionShape(None, None, [rep])


def rect(w, d, cx=0.0, cy=0.0, name=None):
    return f.createIfcRectangleProfileDef("AREA", name,
                                          f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((float(cx), float(cy))), None),
                                          float(w), float(d))


def circle(r, name=None):
    return f.createIfcCircleProfileDef("AREA", name,
                                       f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None), float(r))


def pset(prod, name, props):
    ps = api.run("pset.add_pset", f, product=prod, name=name)
    api.run("pset.edit_pset", f, pset=ps, properties=props)


def make(cls, name, pdt=None, otype=None, tag=None):
    e = api.run("root.create_entity", f, ifc_class=cls, predefined_type=pdt, name=name)
    if otype is not None:
        e.ObjectType = otype
    if tag is not None and hasattr(e, "Tag"):
        e.Tag = tag
    contained.append(e)
    api.run("spatial.assign_container", f, products=[e], relating_structure=storey)
    pset(e, "Pset_DCM_Common", {"Tag": tag or name, "Category": otype or (pdt or cls),
                                "Project": "MDC-2026-014", "Space": "DATA HALL 1"})
    return e


FACING_XDIR = {"NORTH": (1.0, 0.0, 0.0), "SOUTH": (-1.0, 0.0, 0.0)}   # local +Y = front direction

# --- access floor
floor = make("IfcSlab", "Access floor 600 tile, 35 panel", "FLOOR", None, "AF-1")
place(floor, (0.0, 0.0, -ACCESS_PANEL_THK_MM))
floor.Representation = extrusion(rect(HALL_X_MM, HALL_Y_MM, HALL_X_MM / 2, HALL_Y_MM / 2), ACCESS_PANEL_THK_MM)
pset(floor, "Pset_DCM_AccessFloor", {"TopElevation": 0.0, "PanelThickness": ACCESS_PANEL_THK_MM,
                                     "TileSize": TILE_MM, "SlabTopElevation": SLAB_TOP_MM})

# --- columns
for gi, gx in zip("ABC", COLUMN_GRID_X):
    for gj, gy in zip("12", COLUMN_GRID_Y):
        c = make("IfcColumn", "COL-%s%s" % (gi, gj), "COLUMN", None, "COL-%s%s" % (gi, gj))
        place(c, (gx, gy, FFL_MM))
        c.Representation = extrusion(rect(COLUMN_SIZE_MM, COLUMN_SIZE_MM), SOFFIT_MM - FFL_MM)
        pset(c, "Pset_DCM_Column", {"Grid": "%s/%s" % (gi, gj), "Width": COLUMN_SIZE_MM,
                                    "Depth": COLUMN_SIZE_MM, "Height": SOFFIT_MM})

# --- racks
for tag, row, typ, x0, w, yc, facing in racks:
    r = make("IfcFurniture", tag, "USERDEFINED", "Rack", tag)
    cx, cy = x0 + w / 2.0, yc
    place(r, (cx, cy, FFL_MM), xdir=FACING_XDIR[facing])
    r.Representation = extrusion(rect(w, CAB_DEPTH_MM), CAB_HEIGHT_MM)
    ti = int(x0 // TILE_MM)
    tile = "%s%02d" % (chr(65 + ti) if ti < 26 else chr(64 + ti // 26) + chr(65 + ti % 26),
                       int((yc - CAB_DEPTH_MM / 2) // TILE_MM) + 1)
    pset(r, "Pset_DCM_Rack", {"Tag": tag, "Row": row, "CabinetType": typ, "Width": w,
                              "Depth": CAB_DEPTH_MM, "Height": CAB_HEIGHT_MM, "RU": 42,
                              "Facing": facing, "Tile": tile, "PowerKW": 8.0, "LoadKg": 1363.0})

# --- in-row CRAHs
for tag, row, x0, w, yc, facing in inrow_crahs:
    u = make("IfcUnitaryEquipment", tag, "USERDEFINED", "CRAH", tag)
    place(u, (x0 + w / 2.0, yc, FFL_MM), xdir=FACING_XDIR[facing])
    u.Representation = extrusion(rect(w, CAB_DEPTH_MM), CRAH_H)
    pset(u, "Pset_DCM_CRAH", {"Tag": tag, "Placement": "IN ROW", "Row": row, "Width": w,
                              "Depth": CAB_DEPTH_MM, "Height": CRAH_H, "CapacityKW": 50.0,
                              "AirflowM3h": 9000.0, "Facing": facing, "Service": "CHILLED WATER, DN50"})
# --- perimeter CRAHs
for tag, tile in PERIM_CRAH:
    x0, y0 = tile_xy(tile)
    u = make("IfcUnitaryEquipment", tag, "USERDEFINED", "CRAH", tag)
    place(u, (x0 + PERIM_CRAH_W / 2, y0 + PERIM_CRAH_D / 2, FFL_MM), xdir=FACING_XDIR["NORTH"])
    u.Representation = extrusion(rect(PERIM_CRAH_W, PERIM_CRAH_D), CRAH_H)
    pset(u, "Pset_DCM_CRAH", {"Tag": tag, "Placement": "PERIMETER", "Tile": tile, "Width": PERIM_CRAH_W,
                              "Depth": PERIM_CRAH_D, "Height": CRAH_H, "CapacityKW": 100.0,
                              "AirflowM3h": 20000.0, "Facing": "NORTH", "Service": "CHILLED WATER, DN100"})

# --- PDUs (front flush with the row front face, x = row east end + 1800)
pdu_boxes = []
for tag, row, tile in PDUS:
    yc, facing, _ = ROWS[row]
    x0 = row_extent[row][1] + PDU_OFFSET_FROM_ROW_END_MM
    tx, ty = tile_xy(tile)
    if facing == "SOUTH":
        y0 = yc - CAB_DEPTH_MM / 2
    else:
        y0 = yc + CAB_DEPTH_MM / 2 - PDU_D
    assert tx <= x0 < tx + TILE_MM and ty <= y0 < ty + TILE_MM, (tag, x0, y0)
    pdu_boxes.append((x0, y0))
    p = make("IfcElectricDistributionBoard", tag, "USERDEFINED", "PDU", tag)
    place(p, (x0 + PDU_W / 2, y0 + PDU_D / 2, FFL_MM), xdir=FACING_XDIR[facing])
    p.Representation = extrusion(rect(PDU_W, PDU_D), PDU_H)
    pset(p, "Pset_DCM_PDU", {"Tag": tag, "ServesRow": row, "Tile": tile, "Width": PDU_W, "Depth": PDU_D,
                             "Height": PDU_H, "RatingKVA": 225.0, "Facing": facing,
                             "WorkingSpaceFront": 900.0, "DedicatedSpaceAbove": PDU_DEDICATED_MM})

# --- containment (roof panels + end doors) and in-aisle heads
for tag, r1, r2 in CONTAINMENT:
    yc = (ROWS[r1][0] + ROWS[r2][0]) / 2.0
    for si, (xa, xb) in enumerate(CONT_SEGMENTS_X):
        roof = make("IfcCovering", "%s roof %d" % (tag, si + 1), "ROOFING", None, tag)
        roof.ObjectType = "ContainmentRoof"
        roof.PredefinedType = "USERDEFINED"
        place(roof, ((xa + xb) / 2, yc, ROOF_UNDERSIDE))
        roof.Representation = extrusion(rect(xb - xa, ROOF_W), ROOF_THK)
        pset(roof, "Pset_DCM_Containment", {"Tag": tag, "Contains": "ROWS %s / %s" % (r1, r2),
                                            "RoofWidth": ROOF_W, "RoofThickness": ROOF_THK,
                                            "RoofUnderside": ROOF_UNDERSIDE, "EndDoors": 4})
        for dx in (xa - DOOR_THK / 2, xb + DOOR_THK / 2):
            d = make("IfcDoor", "%s end door" % tag, "DOOR", None, tag)
            place(d, (dx, yc, FFL_MM))
            d.OverallHeight = DOOR_H
            d.OverallWidth = ROOF_W - 200.0
            d.Representation = extrusion(rect(DOOR_THK, ROOF_W - 200.0), DOOR_H)
            pset(d, "Pset_DCM_Containment", {"Tag": tag, "Element": "END DOOR", "Thickness": DOOR_THK,
                                             "Height": DOOR_H})
        for hx in INAISLE_HEAD_X:
            if xa < hx < xb:
                h = make("IfcFireSuppressionTerminal", "SPK in-aisle %s" % tag, "SPRINKLER", None, None)
                place(h, (hx, yc, INAISLE_DEFLECTOR_MM))
                h.Representation = extrusion(circle(40.0), ROOF_UNDERSIDE - INAISLE_DEFLECTOR_MM)
                pset(h, "Pset_DCM_Sprinkler", {"Location": "IN-AISLE", "Containment": tag,
                                               "DeflectorElevation": INAISLE_DEFLECTOR_MM,
                                               "KeepClearBelow": STANDOFF_MM})

# --- ceiling heads
heads_xy = []
for hxy in CEILING_HEADS:
    hx, hy = RELOCATED.get(hxy, hxy)
    heads_xy.append((hx, hy))
    h = make("IfcFireSuppressionTerminal", "SPK ceiling", "SPRINKLER", None, None)
    place(h, (hx, hy, DEFLECTOR_MM))
    h.Representation = extrusion(circle(40.0), SOFFIT_MM - DEFLECTOR_MM)
    pset(h, "Pset_DCM_Sprinkler", {"Location": "CEILING", "DeflectorElevation": DEFLECTOR_MM,
                                   "KeepClearBelow": STANDOFF_MM,
                                   "Relocated": bool(hxy in RELOCATED)})

# --- services
diag = {}
for sname, s in SERVICES.items():
    system = api.run("root.create_entity", f, ifc_class=s["sys_cls"], name=s["tag"] + " " + sname)
    system.PredefinedType = s["sys_pdt"]
    members = []
    total = 0.0
    for i, (a, b) in enumerate(s["segs"]):
        a = np.array(a); b = np.array(b)
        L = float(np.linalg.norm(b - a))
        d = (b - a) / L
        up = np.array([0.0, 0.0, 1.0])
        xdir = np.cross(up, d) if abs(d[2]) < 0.5 else np.array([1.0, 0.0, 0.0])
        seg = make(s["cls"], "%s-%s-%02d" % (s["tag"], sname, i + 1), s["pdt"], None, "%s-%02d" % (s["tag"], i + 1))
        place(seg, tuple(a), xdir=tuple(xdir), zdir=tuple(d))
        if sname == "CHW":
            prof = circle(PIPE_OD_INSUL / 2.0, "DN100 OD114.3 + 25.4 insulation")
        else:
            prof = rect(s["w"], s["h"], name="%gx%g" % (s["w"], s["h"]))
        seg.Representation = extrusion(prof, L)
        z = float(a[2])
        props = {"Service": sname, "SectionTag": s["tag"], "SegmentIndex": i + 1,
                 "StartX": float(a[0]), "StartY": float(a[1]), "EndX": float(b[0]), "EndY": float(b[1]),
                 "ElevationFFL": z, "BottomElevationFFL": z - s["h"] / 2.0, "TopElevationFFL": z + s["h"] / 2.0,
                 "Zone": "OVERHEAD", "Tier": "UPPER" if sname == "CHW" else "LOWER",
                 "Length": L, "Width": s["w"], "Height": s["h"]}
        if sname == "CHW":
            props.update({"NominalDiameter": "DN100", "OuterDiameter": PIPE_OD,
                          "InsulationThickness": INSUL_THK, "InsulatedOuterDiameter": PIPE_OD_INSUL})
        pset(seg, "Pset_DCM_Route", props)
        members.append(seg)
        total += L
    api.run("system.assign_system", f, products=members, system=system)
    diag[sname] = total

for rel in f.by_type("IfcRelContainedInSpatialStructure"):
    rel.RelatedElements = sorted(rel.RelatedElements, key=lambda e: e.id())
for rel in f.by_type("IfcRelAssignsToGroup"):
    rel.RelatedObjects = sorted(rel.RelatedObjects, key=lambda e: e.id())
for rel in f.by_type("IfcRelAggregates") + f.by_type("IfcRelDefinesByProperties"):
    rel.RelatedObjects = sorted(rel.RelatedObjects, key=lambda e: e.id())
# deterministic GlobalIds and header (same input -> same file)
import uuid
for i, e in enumerate(sorted(f.by_type("IfcRoot"), key=lambda e: e.id())):
    e.GlobalId = ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, "MDC-2026-014/%d/%s" % (i, e.is_a())).hex)
f.header.file_name.time_stamp = "2026-07-27T00:00:00"
f.write(OUT_PATH)
print("wrote", OUT_PATH, {k: round(v) for k, v in diag.items()}, "elements", len(contained))
