"""Data Hall 1 (MDC-2026-014) - coordination model + under-floor MEP routing.

Builds the hall from drawing sheets A-101/A-301/A-601/A-602/M-101/E-101/F-101
(all values baked in as literals, read off the sheets) and writes one IFC4 file
to sys.argv[1] (default output/model.ifc) plus output/reconciliation.json next to it.

Units: millimetres throughout (IfcSIUnit LENGTHUNIT MILLI METRE); placements are
written directly as IfcLocalPlacement in mm (no metre matrices are used).

Routing decision (A-602 detail 4 / A-301 note 2): deflector +3025 - 460 standoff
= +2565 < 2600 minimum clear height, so there is NO overhead pathway zone. All
three services run in the 565 mm access-floor plenum (slab -600 .. panel
underside -35, tops >= 20 mm below panel per A-301 note 3).
"""
import sys, os, json, hashlib, uuid
import ifcopenshell
import ifcopenshell.guid
import ifcopenshell.api

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "model.ifc")

# ----------------------------------------------------------------------------
# 1. DRAWING DATA (literals)
# ----------------------------------------------------------------------------
TILE_MM = 600.0                                  # A-101 note 3
ROOM_OUTLINE_MM = [(0, 0), (27000, 0), (27000, 15600), (18600, 15600),
                   (18600, 24000), (0, 24000)]   # A-101 dims 27000/24000, notch 8400x8400
FF_MM, SLAB_TOP_MM, FLOOR_PANEL_MM = 0.0, -600.0, 35.0   # A-602 general construction data
SOFFIT_MM, MIN_CLEAR_MM, STANDOFF_MM = 3050.0, 2600.0, 460.0
DEFLECTOR_MM = 3025.0                            # A-602 detail 4
INAISLE_DEFLECTOR_MM = 1890.0                    # A-301 detail 3
UNDERPANEL_CLEAR_MM = 20.0                       # A-301 note 3 / detail 2
COLUMN_SIZE_MM = 600.0                           # A-101/M-101 plan symbol, F-101 keep-out geometry
COLUMN_HEIGHT_MM = SOFFIT_MM                     # A-301 note 4: FF to soffit
GRID_X_MM = {"A": 7050.0, "B": 14250.0, "C": 21450.0}   # A-101 7050/7200/7200
GRID_Y_MM = {"1": 7050.0, "2": 14250.0, "3": 21450.0}
COLUMNS = ["A1", "B1", "C1", "A2", "B2", "C2", "A3", "B3"]   # C3 falls in the no-slab notch

CAB_TYPES = {  # A-601 cabinet type schedule: width, depth
    "C1": (600.0, 1200.0), "C2": (600.0, 1070.0), "N1": (800.0, 1200.0), "N2": (800.0, 1070.0)}
CAB_HEIGHT_MM, CAB_RU = 2000.0, 42
ROWS = {  # A-601 cabinet schedule + A-101 row centrelines
    "A": dict(cl=3000.0, depth=1200.0, face="SOUTH", start_tile="D05", end_tile="AJ05", qty=26,
              seq="4C1 CU 4C1 N1 4C1 CU CA 7C1 SP CU 6C1"),
    "B": dict(cl=5935.0, depth=1070.0, face="NORTH", start_tile="D10", end_tile="AI10", qty=21,
              seq="4C2 CU 3C2 2-600 2C2 2N2 CU CA 2C2 2-600 3C2 CU SP 5C2 2-600"),
    "C": dict(cl=8400.0, depth=1200.0, face="SOUTH", start_tile="D14", end_tile="AH14", qty=20,
              seq="4C1 CU 3C1 2-600 2C1 CU 2C1 CA N1 2-600 4C1 SP CU 4C1 2-600"),
    "D": dict(cl=11335.0, depth=1070.0, face="NORTH", start_tile="D19", end_tile="AK19", qty=27,
              seq="5C2 CU 3C2 2N2 3C2 CU CA 8C2 SP CU 6C2"),
}
CROSS_AISLE_EAST_MM = 12600.0    # A-101 note 5: east edge common to every row (D: 20400 overall)
PERIM_CRAHS = [("CRAH-01", "B01"), ("CRAH-02", "P01"), ("CRAH-03", "AC01"), ("CRAH-04", "AQ01")]
PERIM_CRAH_WD_MM = (1200.0, 900.0)
CRAH_HEIGHT_MM = 2000.0
PDUS = [  # tag, row, tile, x_sw (A-101/E-101 plan, SW corner inside tile), front
    ("PDU-01", "A", "AN05", 23400.0, "SOUTH"), ("PDU-02", "B", "AM10", 22800.0, "NORTH"),
    ("PDU-03", "C", "AL14", 22400.0, "SOUTH"), ("PDU-04", "D", "AO19", 24000.0, "NORTH")]
PDU_W_MM, PDU_D_MM, PDU_H_MM = 762.0, 813.0, 1959.0
PDU_DEDICATED_MM = 1800.0
# A-602 containment schedule
CAC = dict(tag="CAC-BC", roof_w=1530.0, roof_t=55.5, roof_under=2000.0, door_t=60.0, door_h=2055.5)
CAC_AISLE_Y = (6470.0, 7800.0)                    # row B front .. row C front
CAC_ROOF_SEGS = [(1800.0, 6750.0), (7350.0, 11200.0), (12600.0, 13950.0), (14550.0, 21000.0)]
CAC_DOORS_X = [(1740.0, 1800.0), (11200.0, 11260.0), (12540.0, 12600.0), (21000.0, 21060.0)]
# F-101 sprinkler heads (plan positions scaled off the sheet, rounded to 10 mm)
CEIL_X = [1250.0 + 2500.0 * i for i in range(11)]
CEIL_Y_S = [1250.0, 3750.0, 6250.0, 8750.0, 11250.0]
HEADS_CEIL = [(x, y) for y in CEIL_Y_S for x in CEIL_X]
HEADS_CEIL += [(x, 13750.0) for x in CEIL_X[:7]] + [(21250.0, 13750.0)]
HEADS_CEIL += [(18750.0, 14350.0), (23750.0, 14350.0), (26250.0, 14350.0)]
for _y in (16250.0, 18750.0, 21250.0, 23750.0):
    HEADS_CEIL += [(x, _y) for x in CEIL_X[:6]] + [(17350.0, _y)]
HEADS_AISLE = [(x, 7135.0) for x in (2300.0, 4280.0, 6240.0, 7840.0, 10890.0, 13270.0,
                                     15040.0, 16860.0, 18680.0, 20490.0)]
HEAD_R_MM = 40.0
# A-602 pathway schedule
TRAY_W, TRAY_H = 683.0, 127.0
BUS_W, BUS_H = 128.0, 147.0
PIPE_OD, INSUL_MM = 114.3, 25.4
PIPE_OD_INS = 168.3                               # M-101 note 4 (jacket to next ASTM C585 size)
BUS_SUPPORT_MAX_MM, BUS_SUPPORT_PITCH_MM = 1500.0, 1400.0
ENTRY_MM = (0.0, 12470.0)                         # M-101 / E-101 west-wall entry
COVER_LAT_MM = 2500.0

# ----------------------------------------------------------------------------
# 2. DERIVED LAYOUT
# ----------------------------------------------------------------------------
def tile_col(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def parse_tile(addr):
    i = 0
    while addr[i].isalpha():
        i += 1
    return tile_col(addr[:i]), int(addr[i:]) - 1


def build_rows():
    racks, inrow, rowext = [], [], {}
    for r, d in ROWS.items():
        c0, r0 = parse_tile(d["start_tile"])
        x = c0 * TILE_MM
        y0, y1 = d["cl"] - d["depth"] / 2, d["cl"] + d["depth"] / 2
        assert r0 == int(y0 // TILE_MM), (r, y0)
        n_rack, n_cu, cab_x = 0, 0, []
        for term in d["seq"].split():
            if term == "CA":
                x = CROSS_AISLE_EAST_MM
                continue
            if term == "SP":
                x += 600.0
                continue
            if term == "CU":
                n_cu += 1
                inrow.append(dict(tag="CRAH-%s%02d" % (r, n_cu), row=r, x0=x, x1=x + 600.0,
                                  y0=y0, y1=y1, face=d["face"]))
                cab_x.append((x, x + 600.0))
                x += 600.0
                continue
            if "-" in term:
                k, w = term.split("-")
                x += int(k or 1) * float(w)
                continue
            k = int(term[:-2]) if len(term) > 2 else 1
            t = term[-2:]
            w = CAB_TYPES[t][0]
            assert abs(CAB_TYPES[t][1] - d["depth"]) < 1e-6
            for _ in range(k):
                n_rack += 1
                racks.append(dict(tag="RACK-%s%02d" % (r, n_rack), row=r, type=t, x0=x, x1=x + w,
                                  y0=y0, y1=y1, face=d["face"]))
                cab_x.append((x, x + w))
                x += w
        assert n_rack == d["qty"], (r, n_rack)
        last = [rk for rk in racks if rk["row"] == r][-1]
        ce, re_ = parse_tile(d["end_tile"])
        assert int(last["x0"] // TILE_MM) == ce and int(last["y0"] // TILE_MM) == re_, (r, last)
        rowext[r] = (min(a for a, b in cab_x), max(b for a, b in cab_x), x)
    return racks, inrow, rowext


RACKS, INROW, ROW_EXT = build_rows()
PERIM = []
for tag, addr in PERIM_CRAHS:
    c, rr = parse_tile(addr)
    PERIM.append(dict(tag=tag, x0=c * TILE_MM, x1=c * TILE_MM + PERIM_CRAH_WD_MM[0],
                      y0=rr * TILE_MM, y1=rr * TILE_MM + PERIM_CRAH_WD_MM[1], face="NORTH"))
PDU_LIST = []
for tag, row, addr, xsw, face in PDUS:
    front = ROWS[row]["cl"] + (ROWS[row]["depth"] / 2 if face == "NORTH" else -ROWS[row]["depth"] / 2)
    y0 = front - PDU_D_MM if face == "NORTH" else front
    c, rr = parse_tile(addr)
    assert int(xsw // TILE_MM) == c and int(y0 // TILE_MM) == rr, (tag, xsw, y0)
    PDU_LIST.append(dict(tag=tag, row=row, x0=xsw, x1=xsw + PDU_W_MM, y0=y0, y1=y0 + PDU_D_MM, face=face))

# ---- routes (centreline polylines, mm). All in the under-floor plenum. -------------
Z_TOP_TRAY = -FLOOR_PANEL_MM - UNDERPANEL_CLEAR_MM - 10.0        # -65 (10 mm margin)
Z_TRAY = Z_TOP_TRAY - TRAY_H / 2                                 # centreline
Z_BUS = Z_TOP_TRAY - BUS_H / 2
Z_CHW = -495.0                                                   # insulated -579 .. -411
ROW_CL = {r: d["cl"] for r, d in ROWS.items()}
COVER_FRAC = 0.88                                                # >= 80 % rule + margin
X_ROW0 = 1800.0
X_COVER_END = X_ROW0 + COVER_FRAC * max(ROW_EXT[r][2] - X_ROW0 for r in ROWS)  # 19752
X_TRAY_E = 19800.0
X_BUS_E = X_TRAY_E + 800.0
Y_TRAY_CD, Y_BUS_CD = 9500.0, 10300.0       # serves rows C (8400) and D (11335)
Y_TRAY_AB, Y_BUS_AB = 4900.0, 4100.0        # serves rows A (3000) and B (5935)
X_TRAY_SP, X_BUS_SP = 500.0, 1300.0         # west service strip trunks (A-101 keyed note 2)
Y_TRAY_IN, Y_BUS_IN = ENTRY_MM[1] - 380.0, ENTRY_MM[1] + 380.0
X_BUS_AB_W = X_BUS_E - COVER_FRAC * (ROW_EXT["B"][2] - X_ROW0)
X_BUS_AB_W = float(int(X_BUS_AB_W / 50.0) * 50)
X_CHW_SP = 1050.0
Y_CHW_CD, Y_CHW_AB = 9867.0, 4300.0
Y_CHW_DROP = 450.0 + 1750.0                  # CRAH centre + 1750 (3D centre distance < 2375 even at mid-height)
X_CHW_E04 = 24560.0
Y_CHW_E04 = 1690.0

ROUTES = {
    "TRAY": [[(0.0, Y_TRAY_IN), (X_TRAY_SP, Y_TRAY_IN), (X_TRAY_SP, Y_TRAY_CD), (X_TRAY_E, Y_TRAY_CD),
              (X_TRAY_E, Y_TRAY_AB), (X_ROW0, Y_TRAY_AB)]],
    "BUSWAY": [[(0.0, Y_BUS_IN), (X_BUS_SP, Y_BUS_IN), (X_BUS_SP, Y_BUS_CD), (X_BUS_E, Y_BUS_CD),
                (X_BUS_E, Y_BUS_AB), (X_BUS_AB_W, Y_BUS_AB)]],
    "CHW": [[ENTRY_MM, (X_CHW_SP, ENTRY_MM[1]), (X_CHW_SP, Y_CHW_CD)],
            [(X_CHW_SP, Y_CHW_CD), (X_CHW_SP, Y_CHW_AB)],
            [(X_CHW_SP, Y_CHW_AB), (X_CHW_SP, Y_CHW_DROP)],
            [(X_CHW_SP, Y_CHW_CD), (X_TRAY_E, Y_CHW_CD)],
            [(X_CHW_SP, Y_CHW_AB), (9600.0, Y_CHW_AB)],
            [(9600.0, Y_CHW_AB), (17400.0, Y_CHW_AB)],
            [(17400.0, Y_CHW_AB), (X_CHW_E04, Y_CHW_AB)],
            [(9600.0, Y_CHW_AB), (9600.0, Y_CHW_DROP)],
            [(17400.0, Y_CHW_AB), (17400.0, Y_CHW_DROP)],
            [(X_CHW_E04, Y_CHW_AB), (X_CHW_E04, Y_CHW_E04)]],
}
DROP_NAMES = {(X_CHW_SP, Y_CHW_DROP): "CRAH-01", (9600.0, Y_CHW_DROP): "CRAH-02",
              (17400.0, Y_CHW_DROP): "CRAH-03", (X_CHW_E04, Y_CHW_E04): "CRAH-04"}
SVC_Z = {"TRAY": Z_TRAY, "BUSWAY": Z_BUS, "CHW": Z_CHW}
SVC_SEC = {"TRAY": (TRAY_W, TRAY_H), "BUSWAY": (BUS_W, BUS_H), "CHW": (PIPE_OD, PIPE_OD)}


def segments(svc):
    segs = []
    for pl in ROUTES[svc]:
        for a, b in zip(pl[:-1], pl[1:]):
            if a != b:
                segs.append((a, b))
    return segs


def seg_box(svc, a, b):
    w, h = SVC_SEC[svc]
    if svc == "CHW":
        w = h = PIPE_OD_INS
    z = SVC_Z[svc]
    if a[1] == b[1]:
        return (min(a[0], b[0]), max(a[0], b[0]), a[1] - w / 2, a[1] + w / 2, z - h / 2, z + h / 2)
    return (a[0] - w / 2, a[0] + w / 2, min(a[1], b[1]), max(a[1], b[1]), z - h / 2, z + h / 2)


def support_points():
    """Busway supports at <= BUS_SUPPORT_PITCH_MM; a support that would land on a CHW
    crossing is pulled back to just before the crossing (span stays <= pitch)."""
    pts = []
    chw_boxes = [seg_box("CHW", a, b) for a, b in segments("CHW")]
    for a, b in segments("BUSWAY"):
        L = abs(b[0] - a[0]) + abs(b[1] - a[1])
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        blocks = []
        for bx in chw_boxes:
            m = 100.0   # 40 support half-width + 60 clear
            if ux != 0:
                if bx[2] - m < a[1] < bx[3] + m:
                    lo, hi = sorted(((bx[0] - m - a[0]) / ux, (bx[1] + m - a[0]) / ux))
                    blocks.append((lo, hi))
            else:
                if bx[0] - m < a[0] < bx[1] + m:
                    lo, hi = sorted(((bx[2] - m - a[1]) / uy, (bx[3] + m - a[1]) / uy))
                    blocks.append((lo, hi))
        def fix(t):
            for lo, hi in blocks:
                if lo < t < hi:
                    return lo - 1.0
            return t
        t, prev = fix(150.0), None
        out = []
        while True:
            out.append(t)
            nt = t + BUS_SUPPORT_PITCH_MM
            if nt >= L - 150.0:
                break
            nt = fix(nt)
            assert nt > t + 1
            t = nt
        last = fix(L - 150.0)
        if last - out[-1] > 300.0:
            out.append(last)
        for t in out:
            p = (a[0] + ux * t, a[1] + uy * t)
            if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 200 for q in pts):
                pts.append(p)
    return pts


SUPPORTS = support_points()

# ----------------------------------------------------------------------------
# 3. IFC WRITER
# ----------------------------------------------------------------------------
f = ifcopenshell.file(schema="IFC4")


def gid(key):
    return ifcopenshell.guid.compress(hashlib.md5(key.encode()).hexdigest())


def P3(x, y, z):
    return f.createIfcCartesianPoint((float(x), float(y), float(z)))


def D3(x, y, z):
    return f.createIfcDirection((float(x), float(y), float(z)))


def ax3(o, zdir=(0, 0, 1), xdir=(1, 0, 0)):
    return f.createIfcAxis2Placement3D(P3(*o), D3(*zdir), D3(*xdir))


project = f.createIfcProject(gid("project"), None, "MDC-2026-014 Data Hall 1", "Coordinated MEP model")
units = [f.createIfcSIUnit(None, "LENGTHUNIT", "MILLI", "METRE"),
         f.createIfcSIUnit(None, "AREAUNIT", None, "SQUARE_METRE"),
         f.createIfcSIUnit(None, "VOLUMEUNIT", None, "CUBIC_METRE"),
         f.createIfcSIUnit(None, "PLANEANGLEUNIT", None, "RADIAN")]
project.UnitsInContext = f.createIfcUnitAssignment(units)
ctx = f.createIfcGeometricRepresentationContext(None, "Model", 3, 1.0e-5, ax3((0, 0, 0)), None)
body = f.createIfcGeometricRepresentationSubContext("Body", "Model", None, None, None, None, ctx,
                                                     None, "MODEL_VIEW", None)
project.RepresentationContexts = [ctx]

site_pl = f.createIfcLocalPlacement(None, ax3((0, 0, 0)))
site = f.createIfcSite(gid("site"), None, "Meridian Data Center Site", None, None, site_pl, None, None, "ELEMENT")
bldg_pl = f.createIfcLocalPlacement(site_pl, ax3((0, 0, 0)))
bldg = f.createIfcBuilding(gid("building"), None, "Meridian Data Center Phase 1", None, None, bldg_pl, None, None, "ELEMENT")
st_pl = f.createIfcLocalPlacement(bldg_pl, ax3((0, 0, 0)))
storey = f.createIfcBuildingStorey(gid("storey"), None, "DATA HALL 1", None, None, st_pl, None, None, "ELEMENT", 0.0)
f.createIfcRelAggregates(gid("agg1"), None, None, None, project, [site])
f.createIfcRelAggregates(gid("agg2"), None, None, None, site, [bldg])
f.createIfcRelAggregates(gid("agg3"), None, None, None, bldg, [storey])

ELEMENTS = []


def shape(items, rtype="SweptSolid"):
    return f.createIfcProductDefinitionShape(None, None, [
        f.createIfcShapeRepresentation(body, "Body", rtype, items)])


def rect_solid(dx, dy, h):
    prof = f.createIfcRectangleProfileDef("AREA", None, f.createIfcAxis2Placement2D(
        f.createIfcCartesianPoint((0.0, 0.0)), None), float(dx), float(dy))
    return f.createIfcExtrudedAreaSolid(prof, ax3((0, 0, 0)), D3(0, 0, 1), float(h))


def circ_solid(r, h):
    prof = f.createIfcCircleProfileDef("AREA", None, f.createIfcAxis2Placement2D(
        f.createIfcCartesianPoint((0.0, 0.0)), None), float(r))
    return f.createIfcExtrudedAreaSolid(prof, ax3((0, 0, 0)), D3(0, 0, 1), float(h))


def pval(v):
    if isinstance(v, bool):
        return f.createIfcBoolean(v)
    if isinstance(v, int):
        return f.createIfcInteger(v)
    if isinstance(v, float):
        return f.createIfcReal(round(v, 3))
    return f.createIfcLabel(str(v))


def pset(el, name, props):
    ps = f.createIfcPropertySet(gid(el.GlobalId + name), None, name, None,
                                [f.createIfcPropertySingleValue(k, None, pval(v), None) for k, v in props.items()])
    f.createIfcRelDefinesByProperties(gid(el.GlobalId + name + "rel"), None, None, None, [el], ps)


FACE_ANGLE = {"NORTH": 0.0, "SOUTH": 180.0, "EAST": -90.0, "WEST": 90.0}   # front = local +Y


def place_box(cls, key, name, x0, x1, y0, y1, z0, h, face="NORTH", **kw):
    """Box element whose local origin is the footprint centre; rotation about that centre."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = x1 - x0, y1 - y0
    ang = FACE_ANGLE[face]
    xdir = {0.0: (1, 0, 0), 180.0: (-1, 0, 0), -90.0: (0, -1, 0), 90.0: (0, 1, 0)}[ang]
    if ang in (90.0, -90.0):
        w, d = d, w
    pl = f.createIfcLocalPlacement(st_pl, ax3((cx, cy, z0), (0, 0, 1), xdir))
    el = f.create_entity(cls, GlobalId=gid(key), Name=name, ObjectPlacement=pl,
                         Representation=shape([rect_solid(w, d, h)]), **kw)
    ELEMENTS.append(el)
    return el


# ---- access floor --------------------------------------------------------------
pts = [f.createIfcCartesianPoint((float(x), float(y))) for x, y in ROOM_OUTLINE_MM + [ROOM_OUTLINE_MM[0]]]
fl_prof = f.createIfcArbitraryClosedProfileDef("AREA", "ROOM OUTLINE", f.createIfcPolyline(pts))
floor = f.createIfcCovering(gid("accessfloor"), None, "ACCESS FLOOR", "35 mm access-floor panel, 600 grid", "AccessFloor",
                            f.createIfcLocalPlacement(st_pl, ax3((0, 0, -FLOOR_PANEL_MM))),
                            shape([f.createIfcExtrudedAreaSolid(fl_prof, ax3((0, 0, 0)), D3(0, 0, 1), FLOOR_PANEL_MM)]),
                            None, "FLOORING")
ELEMENTS.append(floor)
pset(floor, "Pset_DCM_AccessFloor", {"PanelThickness_mm": FLOOR_PANEL_MM, "TopElevation_mm": FF_MM,
                                     "TileGrid_mm": TILE_MM, "SlabTopElevation_mm": SLAB_TOP_MM,
                                     "PlenumDepth_mm": 565.0})

# ---- columns -----------------------------------------------------------------
for c in COLUMNS:
    x, y = GRID_X_MM[c[0]], GRID_Y_MM[c[1]]
    s = COLUMN_SIZE_MM / 2
    el = place_box("IfcColumn", "col" + c, "COL-" + c, x - s, x + s, y - s, y + s, 0.0, COLUMN_HEIGHT_MM,
                   ObjectType="Column", PredefinedType="COLUMN")
    pset(el, "Pset_DCM_Column", {"GridRef": c, "Size_mm": COLUMN_SIZE_MM, "BaseElevation_mm": 0.0,
                                 "TopElevation_mm": COLUMN_HEIGHT_MM, "HardObstruction": True})

# ---- racks -----------------------------------------------------------------------
for rk in RACKS:
    el = place_box("IfcFurniture", rk["tag"], rk["tag"], rk["x0"], rk["x1"], rk["y0"], rk["y1"], 0.0,
                   CAB_HEIGHT_MM, rk["face"], ObjectType="Rack", PredefinedType="USERDEFINED")
    tc, tr = int(rk["x0"] // TILE_MM), int(rk["y0"] // TILE_MM)
    pset(el, "Pset_DCM_Rack", {"Tag": rk["tag"], "Row": rk["row"], "CabinetType": rk["type"],
                               "Width_mm": rk["x1"] - rk["x0"], "Depth_mm": rk["y1"] - rk["y0"],
                               "Height_mm": CAB_HEIGHT_MM, "RU": CAB_RU, "FrontFaces": rk["face"],
                               "RotationDeg": FACE_ANGLE[rk["face"]], "TileCol": tc, "TileRow": tr + 1,
                               "DesignLoad_kW": 8.0, "Load_kg": 1363.0})

# ---- CRAHs -------------------------------------------------------------------------
for u in PERIM + INROW:
    perim = "row" not in u
    el = place_box("IfcUnitaryEquipment", u["tag"], u["tag"], u["x0"], u["x1"], u["y0"], u["y1"], 0.0,
                   CRAH_HEIGHT_MM, u["face"], ObjectType="CRAH", PredefinedType="USERDEFINED")
    pset(el, "Pset_DCM_CRAH", {"Tag": u["tag"], "Placement": "PERIMETER" if perim else "IN ROW " + u["row"],
                               "Width_mm": u["x1"] - u["x0"], "Depth_mm": u["y1"] - u["y0"],
                               "Height_mm": CRAH_HEIGHT_MM, "FrontFaces": u["face"],
                               "RotationDeg": FACE_ANGLE[u["face"]],
                               "Capacity_kW": 100.0 if perim else 50.0,
                               "Airflow_m3h": 20000.0 if perim else 9000.0,
                               "Service": "CHILLED WATER, DN100" if perim else "CHILLED WATER, DN50"})

# ---- PDUs ------------------------------------------------------------------------
for p in PDU_LIST:
    el = place_box("IfcElectricDistributionBoard", p["tag"], p["tag"], p["x0"], p["x1"], p["y0"], p["y1"], 0.0,
                   PDU_H_MM, p["face"], ObjectType="PDU", PredefinedType="USERDEFINED")
    pset(el, "Pset_DCM_PDU", {"Tag": p["tag"], "ServesRow": p["row"], "Rating_kVA": 225.0,
                              "FrontFaces": p["face"], "RotationDeg": FACE_ANGLE[p["face"]],
                              "WorkingSpace_mm": 900.0, "DedicatedSpaceAbove_mm": PDU_DEDICATED_MM,
                              "ClearanceTopToNearestCHW_mm": round(PDU_H_MM - (Z_CHW + PIPE_OD_INS / 2), 1),
                              "CHWWithinDedicatedSpace": False})

# ---- containment -------------------------------------------------------------------------
yc = sum(CAC_AISLE_Y) / 2
for i, (x0, x1) in enumerate(CAC_ROOF_SEGS):
    el = place_box("IfcBuildingElementProxy", "cacroof%d" % i, "%s ROOF %d" % (CAC["tag"], i + 1), x0, x1,
                   yc - CAC["roof_w"] / 2, yc + CAC["roof_w"] / 2, CAC["roof_under"], CAC["roof_t"],
                   ObjectType="ContainmentRoof", PredefinedType="USERDEFINED")
    pset(el, "Pset_DCM_Containment", {"Tag": CAC["tag"], "Contains": "ROWS B / C", "Part": "ROOF",
                                      "RoofWidth_mm": CAC["roof_w"], "RoofThickness_mm": CAC["roof_t"],
                                      "RoofUnderside_mm": CAC["roof_under"]})
for i, (x0, x1) in enumerate(CAC_DOORS_X):
    el = place_box("IfcBuildingElementProxy", "cacdoor%d" % i, "%s END DOOR %d" % (CAC["tag"], i + 1), x0, x1,
                   CAC_AISLE_Y[0], CAC_AISLE_Y[1], 0.0, CAC["door_h"],
                   ObjectType="ContainmentDoor", PredefinedType="USERDEFINED")
    pset(el, "Pset_DCM_Containment", {"Tag": CAC["tag"], "Contains": "ROWS B / C", "Part": "END DOOR",
                                      "DoorThickness_mm": CAC["door_t"], "DoorHeight_mm": CAC["door_h"]})

# ---- service segments ----------------------------------------------------------------
SVC_META = {
    "TRAY": dict(cls="IfcCableCarrierSegment", pt="CABLETRAYSEGMENT", ot="CableTray", tag="CT-1",
                 service="TELECOM", name="CT-1 TELECOM TRAY"),
    "BUSWAY": dict(cls="IfcCableSegment", pt="BUSBARSEGMENT", ot="Busway", tag="BW-1",
                   service="POWER", name="BW-1 BUSWAY"),
    "CHW": dict(cls="IfcPipeSegment", pt="RIGIDSEGMENT", ot="ChilledWaterPipe", tag="CHW-1",
                service="CHILLED WATER", name="CHW-1 PIPE"),
}


def head_clearances(svc, box):
    out = []
    for hx, hy in HEADS_CEIL:
        if box[0] - 450 <= hx <= box[1] + 450 and box[2] - 450 <= hy <= box[3] + 450:
            out.append(DEFLECTOR_MM - box[5])
    for hx, hy in HEADS_AISLE:
        if box[0] - 450 <= hx <= box[1] + 450 and box[2] - 450 <= hy <= box[3] + 450:
            out.append(INAISLE_DEFLECTOR_MM - box[5])
    return out


def min_axis_sep(b1, b2):
    gaps = [max(b2[0] - b1[1], b1[0] - b2[1]), max(b2[2] - b1[3], b1[2] - b2[3]), max(b2[4] - b1[5], b1[4] - b2[5])]
    return max(gaps)


SVC_ELEMS = {k: [] for k in ROUTES}
SUMMARY = {}
for svc, meta in SVC_META.items():
    w, h = SVC_SEC[svc]
    z = SVC_Z[svc]
    other = "BUSWAY" if svc == "TRAY" else ("TRAY" if svc == "BUSWAY" else None)
    tot = 0.0
    for i, (a, b) in enumerate(segments(svc)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = abs(dx) + abs(dy)
        d = (dx / L, dy / L, 0.0)
        # local Z = run direction, local X = world up => profile XDim = height, YDim = width
        pl = f.createIfcLocalPlacement(st_pl, ax3((a[0], a[1], z), d, (0, 0, 1)))
        solid = circ_solid(PIPE_OD / 2, L) if svc == "CHW" else rect_solid(h, w, L)
        nm = "%s SEG %02d" % (meta["name"], i + 1)
        if svc == "CHW" and tuple(b) in DROP_NAMES:
            nm = "%s DROP TO %s" % (meta["name"], DROP_NAMES[tuple(b)])
        el = f.create_entity(meta["cls"], GlobalId=gid(svc + str(i)), Name=nm, ObjectType=meta["ot"],
                             ObjectPlacement=pl, Representation=shape([solid]), PredefinedType=meta["pt"])
        ELEMENTS.append(el)
        SVC_ELEMS[svc].append(el)
        box = seg_box(svc, a, b)
        props = {"Service": meta["service"], "Tag": meta["tag"], "SegmentIndex": i + 1,
                 "StartX_mm": a[0], "StartY_mm": a[1], "EndX_mm": b[0], "EndY_mm": b[1],
                 "CentrelineElevation_mm": z, "TopElevation_mm": box[5], "BottomElevation_mm": box[4],
                 "Length_mm": L, "Zone": "UNDERFLOOR PLENUM", "UnderfloorLength_mm": L,
                 "OverheadLength_mm": 0.0, "Width_mm": w, "Height_mm": h}
        if svc == "CHW":
            props.update({"NominalSize": "DN100", "OutsideDiameter_mm": PIPE_OD,
                          "InsulationThickness_mm": INSUL_MM, "InsulatedOD_mm": PIPE_OD_INS})
        hc = head_clearances(svc, box)
        props["MinClearanceBelowDeflector_mm"] = round(min(hc), 1) if hc else -1.0
        if other:
            props["MinTrayBuswaySeparation_mm"] = round(min(min_axis_sep(box, seg_box(other, c2, d2))
                                                            for c2, d2 in segments(other)), 1)
        pset(el, "Pset_DCM_Service", props)
        tot += L
    SUMMARY[svc] = tot

for i, (x, y) in enumerate(SUPPORTS):
    top = Z_BUS - BUS_H / 2
    el = place_box("IfcBuildingElementProxy", "bussup%d" % i, "BW-1 SUPPORT %02d" % (i + 1), x - 40, x + 40,
                   y - 40, y + 40, SLAB_TOP_MM, top - SLAB_TOP_MM, ObjectType="BuswaySupport",
                   PredefinedType="USERDEFINED")
    pset(el, "Pset_DCM_Support", {"Service": "POWER", "Tag": "BW-1", "MaxSpacing_mm": BUS_SUPPORT_MAX_MM,
                                  "DesignPitch_mm": BUS_SUPPORT_PITCH_MM})

# ---- sprinklers --------------------------------------------------------------------------
for i, (x, y) in enumerate(HEADS_CEIL + HEADS_AISLE):
    aisle = i >= len(HEADS_CEIL)
    zdef = INAISLE_DEFLECTOR_MM if aisle else DEFLECTOR_MM
    ztop = CAC["roof_under"] if aisle else SOFFIT_MM
    pl = f.createIfcLocalPlacement(st_pl, ax3((x, y, zdef)))
    tag = ("SPK-IA-%02d" % (i - len(HEADS_CEIL) + 1)) if aisle else ("SPK-C-%03d" % (i + 1))
    el = f.createIfcFireSuppressionTerminal(gid("spk" + tag), None, tag, None, "PendentSprinkler", pl,
                                            shape([circ_solid(HEAD_R_MM, ztop - zdef)]), None, "SPRINKLER")
    ELEMENTS.append(el)
    clear = {}
    for svc in ROUTES:
        best = None
        for a, b in segments(svc):
            bx = seg_box(svc, a, b)
            if bx[0] - 450 <= x <= bx[1] + 450 and bx[2] - 450 <= y <= bx[3] + 450:
                c = zdef - bx[5]
                best = c if best is None else min(best, c)
        clear[svc] = best
    pset(el, "Pset_DCM_Sprinkler", {
        "Tag": tag, "Location": "IN-AISLE (UNDER CAC-BC ROOF)" if aisle else "CEILING",
        "DeflectorElevation_mm": zdef, "StandoffClear_mm": STANDOFF_MM,
        "TrayClearanceBelowDeflector_mm": clear["TRAY"] if clear["TRAY"] is not None else -1.0,
        "BuswayClearanceBelowDeflector_mm": clear["BUSWAY"] if clear["BUSWAY"] is not None else -1.0,
        "CHWClearanceBelowDeflector_mm": clear["CHW"] if clear["CHW"] is not None else -1.0})

# ---- systems + containment in storey -------------------------------------------------------
SYS_T = {"TRAY": "COMMUNICATION", "BUSWAY": "ELECTRICAL", "CHW": "CHILLEDWATER"}
for svc, els in SVC_ELEMS.items():
    sysm = f.createIfcDistributionSystem(gid("sys" + svc), None, SVC_META[svc]["tag"] + " " + SVC_META[svc]["service"],
                                         None, None, None, SYS_T[svc])
    f.createIfcRelAssignsToGroup(gid("sysrel" + svc), None, None, None, els, None, sysm)
    f.createIfcRelServicesBuildings(gid("syssb" + svc), None, None, None, sysm, [bldg])
f.createIfcRelContainedInSpatialStructure(gid("contain"), None, None, None, ELEMENTS, storey)
pset(storey, "Pset_DCM_Hall", {"FinishedFloor_mm": FF_MM, "SlabTop_mm": SLAB_TOP_MM, "Soffit_mm": SOFFIT_MM,
                               "MinClearHeight_mm": MIN_CLEAR_MM, "SprinklerDeflector_mm": DEFLECTOR_MM,
                               "SprinklerStandoff_mm": STANDOFF_MM,
                               "TrayLength_mm": SUMMARY["TRAY"], "BuswayLength_mm": SUMMARY["BUSWAY"],
                               "CHWLength_mm": SUMMARY["CHW"]})

f.write(OUT_PATH)

# ---- reconciliation side file (diagnostic) -------------------------------------------------
REC = [
    ["A-301/A-602", "Minimum clear height 2600 mm (ANSI/TIA-942, nothing below)", "Enforced: no service in the occupied volume 0..2600; all services below FF."],
    ["A-602/F-101", "Sprinkler deflector +3025, 460 mm standoff -> no-pathway zone below 2565", "Standoff (2565) is below the clear height (2600): no overhead zone exists; routes placed under floor (clearance below every deflector >= 3090 mm)."],
    ["A-301 note 3", "Under-floor tray top >= 20 mm below underside of 35 mm panel", "Tray/busway tops at %.0f mm (panel underside -35)." % Z_TOP_TRAY],
    ["A-602", "Top of slab -600, plenum 565", "All service bottoms >= -600 (CHW insulated bottom %.1f)." % (Z_CHW - PIPE_OD_INS / 2)],
    ["A-602/E-101 note 6", "300 mm tray-busway separation on at least one axis", "Plan separation >= 394.5 mm everywhere; tray and busway never cross (nested serpentines)."],
    ["A-602/E-101 note 4", "Busway support 1500 max", "%d supports at <= %.0f mm centres, skipped where CHW passes." % (len(SUPPORTS), BUS_SUPPORT_PITCH_MM)],
    ["A-602/M-101 note 4", "DN100 OD 114.3, insulation 25 min; insulated OD 168.3", "Pipe modelled OD 114.3; clash clearances computed with 168.3 OD."],
    ["A-602", "Tray 683x127, busway 128x147", "Modelled at scheduled sections."],
    ["A-602", "Containment roof 1530 wide, 55.5 thk, underside 2000, 4 panels, 4 doors 60x2055.5", "4 roof panels split at columns A1/B1 and the cross aisle; 4 end doors."],
    ["A-301 detail 3/F-101 note 8", "In-aisle heads +1890 beneath containment roof", "10 in-aisle heads modelled at deflector 1890 under the roof."],
    ["F-101", "94 ceiling heads, grid 1250 + 2500 typ, relocations", "94 ceiling heads at plan positions scaled from F-101, deflector 3025."],
    ["A-101 note 3", "Tile grid 600, SW-corner tile address", "Rows set out from A-601 first-tile; last tile and PDU tiles asserted in script."],
    ["A-101 note 4", "Cold 1200 clear / hot 1800 clear", "Achieved: cold B/C 1330, hot A/B 1800, hot C/D 1800."],
    ["A-101 note 5", "Cross aisle east edge common (12600); 16 m max run", "CA term advances each row to x=12600."],
    ["E-101 note 8 / A-601", "PDU 900 mm front working space, 1800 dedicated above", "No service above floor; CHW not within PDU dedicated space."],
    ["A-301 note 4", "Columns FF to soffit 3050, 600 square", "Modelled 0..3050; all routes keep clear of column footprints in plan too."],
    ["M-101/E-101", "Entries at west wall y=12470", "CHW leaves wall at y=12470; tray y=%.0f, busway y=%.0f (+/-380 to keep 300 separation)." % (Y_TRAY_IN, Y_BUS_IN)],
    ["Task", "Row coverage >= 80 % within 2500 mm", "Shared headers between paired rows at <= 2135 mm lateral; coverage >= 88 %."],
    ["Task diag 3", "Prefer clear-height band FF..2600", "Not applied: any service there breaks the 2600 headroom rule; all length is below FF."],
]
summary = {"lengths_mm": {k: {"total": v, "underfloor": v, "overhead": 0.0} for k, v in SUMMARY.items()},
           "busway_supports": len(SUPPORTS), "notes": [{"sheet": a, "note": b, "applied": c} for a, b, c in REC]}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(OUT_PATH)), "reconciliation.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
except OSError:
    pass
