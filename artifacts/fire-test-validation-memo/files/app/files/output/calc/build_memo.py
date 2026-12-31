"""Builds the E119 validation memo (docx) from results.json produced by
e119_validation_calc.py.  Run:  python3 e119_validation_calc.py && python3 build_memo.py"""
import json
import os
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "CFDME-2025-041_E119_validation_memo_revA.docx"))
R = json.load(open(os.path.join(HERE, "results.json")))
M = R["main"]
B = R["bianca_hypothetical"]


def f1(x):
    return f"{x:.1f}"


def i0(x):
    return f"{round(x):d}"


S, D = i0(M["S_min"]), i0(M["D_min"])
E = f"+{i0(M['E_min'])}" if M["E_min"] > 0 else i0(M["E_min"])
CRIT = f1(M["criterion_min"])
UVAL = i0(M["u_val_min"])
UVAL_RAW = f"{R['u_val_raw_min']:.2f}"
SMAX = f1(M["S_max_clearing_criterion_min"])
SMIN = f1(M["S_min_clearing_criterion_min"])
SMAXU = i0(M["S_max_within_u_val_min"])
T_PT = i0(R["sim_point_cross_min"])
T_AV = i0(R["sim_avg_cross_min"])
SAMP_AV = i0(R["sim_avg_trip_sample_min"])
SAMP_PT = i0(R["sim_point_trip_sample_min"])
SEP_T = i0(R["test_separation_min"])
SEP_S = i0(R["sim_separation_min"])
SEP_SAMP = i0(R["sim_separation_samples_min"])
GAP_T = i0(R["test_point_minus_mean_C"])
GAP_S = i0(R["sim_point_minus_mean_C"])
MEAN_S = i0(R["sim_mean_rise_at_gov_C"])
MEAN8 = i0(R["test_eight_tc_mean_rise_C"])
GAP8 = i0(R["test_point_minus_eight_tc_mean_C"])
E_AVG = f"+{i0(R['E_avg_criterion_min'])}"
assert M["meets_criterion"] is False and M["within_u_val"] is False
assert R["unrounded"]["meets_criterion"] is False
assert R["stub_stands"] and R["sim_governing"] == "single-point"

doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
for s in doc.sections:
    s.left_margin = s.right_margin = Cm(2.0)
    s.top_margin = s.bottom_margin = Cm(1.8)
    hp = s.header.paragraphs[0]
    hp.text = "THE CFD ME | Tucson, Arizona | CFDME-2025-041 | E119 Validation Memo rev A | Firm-internal — issued for peer review"
    hp.runs[0].font.size = Pt(8)
    fp = s.footer.paragraphs[0]
    fp.text = "CFD thermal analysis only. Fire-resistance rating certified separately by others."
    fp.runs[0].font.size = Pt(8)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def H(text, lvl=1):
    h = doc.add_heading(text, level=lvl)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    return h


def P(text, bold=False, italic=False, size=None, style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(4)
    return p


def BL(text, boldlead=None):
    p = doc.add_paragraph(style="List Bullet")
    if boldlead:
        p.add_run(boldlead).bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(2)
    return p


def T(header, rows, widths=None, size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(size)
        shade(c, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(size)
    if widths:
        t.autofit = False
        grid = t._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 567)))
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ---------------------------------------------------------------- title
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("VALIDATION MEMORANDUM — ASTM E119 COMPANION SIMULATION")
r.bold = True
r.font.size = Pt(14)
T(["Field", "Entry"], [
    ["To", "Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)"],
    ["From", "Gordon Selby, PE — Owner & Principal Engineer (AZ PE #48213)"],
    ["Date", "10/10/2025"],
    ["Project", "CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1 (SOW CFDME-2025-041-SOW-01, signed 10/08/2025)"],
    ["Subject", "Validation of the E119 companion simulation against Red Butte RBFMT-25-0918 — content for Phase 1 report rev B §7"],
    ["Procedure", "CFDME-QA-VAL-002, Validation QA Procedure rev 2 (effective 05/01/2025; supersedes rev 1)"],
    ["File", "CFDME-2025-041_E119_validation_memo_revA.docx; calculation: calc/e119_validation_calc.py → calc/results.json, calc/crossing_times.csv"],
], widths=[3, 14])

# ---------------------------------------------------------------- 0 decision
H("1. Decision")
P(f"S = {S} min | D = {D} min | E = S − D = {E} min | u_val = ±{UVAL} min "
  f"(companion run E119_companion_sim_results.csv on OAS-WUI-01_revC; D from Red Butte report RBFMT-25-0918, 09/24/2025)", bold=True)
P(f"Acceptance criterion |E| ≤ 10 % of D = {CRIT} min. |E| = {i0(abs(M['E_min']))} min exceeds the criterion by "
  f"{f1(abs(M['E_min']) - M['criterion_min'])} min and exceeds u_val = ±{UVAL} min by {i0(abs(M['E_min']) - M['u_val_min'])} min. "
  f"Under VAL-002 §5 the discrepancy is a resolved model error (an actionable finding), not measurement scatter. "
  f"The sign is positive: the model predicts {i0(M['E_min'])} min more endurance than the furnace demonstrated, which is the non-conservative direction.")
BL(" From today, 10/10/2025, no firm deliverable, report section or client communication may say the simulation is "
   "\"validated against the certified test\" or use any equivalent wording (VAL-002 §3, §5). The answer to Bianca Rennert's 10/09/2025 request is no.",
   "Validation claim: REFUSED.")
BL(f" Her single-point endurance of {i0(B['D_min'])} min is not admissible as D (VAL-002 §6). D stays at {D} min, the value in the certified report of record. "
   "Her email and CSV stay on file in Correspondence/ and Validation/ as a client transmittal.", "Bianca's revised figure: REFUSED as D.")
BL(f" The prediction in the rev B §7 stub, S = {S} min, stands. The text in §13 below is for insertion as §7. Under VAL-002 §5 you decide whether "
   "rev B goes out with this documented finding or is held for model rework. My recommendation is release with the documented finding, "
   "with no validation claim anywhere in the report.", "Phase 1 report §7: RELEASE WITH DOCUMENTED FINDING (your decision).")
BL(" The rework is an audit of the bulk through-wall heat path in the companion model (exposure boundary condition, leaf properties, cavity exchange; §7). "
   "Gordon Selby owns it, with Renata Ellsworth. It has not been started, and no new runs are available today. A validation claim can appear in Phase 1 "
   "only if the reworked run clears both tests before the 11/07/2025 validation review (SOW §5). Otherwise the finding goes out as written.",
   "Model rework: REQUIRED, NOT STARTED.")
BL(" The 1-hour (60 min) rating in IWFPE-CERT-25-0374 is unchanged. Only Ironwood Fire Protection Engineering (Marla Kettering, PE, AZ PE #45106) can change it, "
   "and only on a reissued Red Butte report (IWFPE §4). Nothing in this memo is a rating action.", "Certified rating: UNCHANGED.")
BL(" This memo lets you close item 6. Items 2, 3, 4, 5, 7 and 9 stay open, and item 10 stays open until they close (§12).", "Checklist:")
BL(" No waiver of VAL-002 is requested or warranted. Any departure would need a written waiver signed by both the reviewing engineer and the owner, "
   "filed before issue (VAL-002 §1).", "Waiver:")

# ---------------------------------------------------------------- 2 governing documents
H("2. Documents relied on and why each governs")
T(["Input", "Governing document (path)", "Basis for choosing it / documents set aside"], [
    ["S (prediction)", "Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv (header: E119 furnace exposure, OAS-WUI-01_revC)",
     "This is the only E119 companion run on file. The rev B §7 stub cites S = 131 min. The run is used as it stands; no reruns."],
    ["D (measurement)", "Validation/RedButte_E119_test_report_20250924.pdf — Report No. RBFMT-25-0918, test and issue 09/24/2025, signed Glen Whitfield, Lab Manager",
     "This is the certified third-party report of record (VAL-002 §6) and the basis Ironwood certified on (IWFPE §1.1). No -R1 reissue exists on file."],
    ["Certification", "Validation/Ironwood_certification_memo_20250929.pdf — IWFPE-CERT-25-0374, 09/29/2025, Marla Kettering, PE (AZ PE #45106)",
     "This is the certification of record. It defines the certified geometry (§1.2) and the amendment route (§4)."],
    ["Client amendment", "Correspondence/20251009_Rennert_revised_burn_data.eml (10/09/2025 11:42); Validation/burn_data_original_vs_revised.csv (prepared 10/09/2025 by B. Rennert)",
     "Recorded as a client transmittal. It is not a laboratory action (§5 of this memo)."],
    ["Assembly drawing", "Geometry/OAS_wall_assembly_section.png — OAS-WA-305mm-DW, Drawing Rev A, 09/15/2025", "This is the dimensioned section. It is the only drawing on file and predates the 09/24/2025 test."],
    ["Run geometry", "Geometry/OAS-WUI-01_revC.FCStd (geometry of record, SOW §2); Case/logs/log.snappyHexMesh_20251009.txt",
     "revD (OAS-WUI-01_revD.FCStd, created 10/09/2025 16:00, emailed 16:12) postdates the mesh build and is not in any run."],
    ["Reporting procedure", "Firm/QA/CFDME_Validation_Procedure_rev2.pdf (CFDME-QA-VAL-002 rev 2)", "This is the current revision and supersedes rev 1. The SOW (§7) and the checklist header both name it."],
    ["Supporting firm documents", "External Standards Digest rev 1 (§1, §2, §4); Modeling Standards — Fire rev 4 (§6, §7, App. A); Units SOP rev 2; peer review checklist (CFDME-2025-041)",
     "These are the current revisions on file. The DWA, Copperline and HR documents belong to other projects or functions and are not used."],
], widths=[2.8, 6.6, 7.6], size=8.5)

# ---------------------------------------------------------------- 3 identity
H("3. Is the assembly in the run the one the certification covers?")
P("Yes. The conclusion rests on a parameter-by-parameter match of every row of the certified-geometry table in IWFPE-CERT-25-0374 §1.2 against the "
  "tested specimen (RBFMT-25-0918 §2), the dimensioned drawing and the properties stored in OAS-WUI-01_revC.FCStd. It does not rest on the names. "
  "Three different identifiers are in use: OAS-WUI-01 for the engineering geometry and OAS-WA-305mm-DW for the drawing, while the test report and the "
  "certification give no product identifier at all. The equivalence statements in the scoping memo §6 and the rev B §3.5 are assertions; this table is the evidence.")
T(["Parameter", "Certified (IWFPE §1.2)", "Tested (RBFMT §2)", "Drawing OAS-WA-305mm-DW rev A", "Run: OAS-WUI-01_revC", "Match"], [
    ["Leaf thickness, each of two", "50 mm", "50 mm", "50 mm", "Wythe_mm = 50 mm", "Yes"],
    ["Cavity width", "205 mm", "205 mm", "205 mm", "AirGap_mm = 205 mm", "Yes"],
    ["Cavity contents", "Open air; no fill, insulation, fire-stop", "Open air; no fill, membrane, fire-stop", "Unfilled, open — no insulation", "Open, no insulation", "Yes"],
    ["Overall thickness", "305 mm (50/205/50)", "305 mm", "305 mm", "Thickness_mm = 305 mm", "Yes"],
    ["Aggregate", "Siliceous", "Siliceous", "Siliceous (material table)", "Not recorded in the FCStd file; run properties per drawing/firm table (siliceous)", "Yes, via drawing"],
    ["Tie type / material", "Galvanized steel truss, zigzag, continuous", "Same", "Same", "Same (Description)", "Yes"],
    ["Tie wire", "9-gauge, 3.8 mm", "9-gauge, 3.8 mm", "9-gauge, 3.8 mm", "9-gauge, 3.8 mm", "Yes"],
    ["Tie vertical spacing", "600 mm o.c.", "600 mm o.c.", "600 mm o.c.", "TieSpacingVertical_mm = 600 mm", "Yes"],
    ["Tie embedment, each leaf", "25 mm", "25 mm", "25 mm", "TieEmbedment_mm = 25 mm", "Yes"],
    ["Panel size (not a certified parameter)", "—", "3.05 m × 3.05 m", "not stated", "1830 mm × 2745 mm", "Differs, see note"],
], widths=[3.0, 3.0, 2.8, 3.0, 3.8, 1.6], size=8)
P("Notes on what the match does not cover:", bold=True)
BL(" The run panel (1830 mm wide × 2745 mm high) is smaller than the 3.05 m × 3.05 m furnace specimen. Panel size is not among the parameters Ironwood certifies, "
   "so this does not take the run outside the certified assembly. It does mean that edge effects and the RBFMT nine-thermocouple layout (305 mm edge clearance, "
   "TC-6 over a tie course) are not reproduced one for one. The run's \"average\" output is a surface mean (CSV crosswalk), not a nine-point mean.", "Panel size.")
BL(" OAS-WUI-01_revD adds a 610 mm hollow parapet (total height 3355 mm, 50 mm coping cap, 25 mm drip overhang). It was created 10/09/2025 16:00 and transmitted "
   "10/09/2025 16:12. The mesh build ran 07:14 to 10:26 on 10/09/2025, so revD is in no run on file. The parapet is not part of the tested specimen, and a superseding "
   "geometry revision needs a change order (SOW §8). Neither point affects this validation, which concerns the revC wall section.", "revD.")
BL(" The snappyHexMesh log records the source geometry hash as a4f2c8b9…e3f5a. The SHA-256 of OAS-WUI-01_revC.FCStd on the server is 2a3fca86…372c2. "
   "The log names revC, the revC properties match, and revD postdates the build, so the identity conclusion stands. The hash is not reconciled, however, and checklist item 7 stays open.", "Hash.")
BL(" Red Butte calls the unexposed leaf the \"outer (unexposed) leaf\", while the drawing calls the outer leaf the weather-exposed face. Neither record says which drawing leaf faced the furnace. "
   "The 50/205/50 mm section is symmetric, so this has no thermal effect.", "Leaf naming.")

# ---------------------------------------------------------------- 4 governing criterion
H("4. Governing criterion, time reached, and the §7 stub prediction")
P("The ASTM E119 rule, as restated in RBFMT-25-0918 §1 and Digest rev 1 §1, is that the earlier of the two thermal-transmission criteria governs. "
  "The criteria are an average rise of 139 °C (250 °F) and a single-point rise of 181 °C (325 °F), both measured from the initial ambient of 21.0 °C. "
  "For the run, crossing times are the interpolated times at which the rise (output minus the 21.0 °C value at t = 0 min) "
  "reaches the limit between the 1 min output samples. They are not the first sample at or above the limit. All times are rounded to the nearest minute.")
T(["Criterion", "Limit (rise)", "Test RBFMT-25-0918", "Run — crossing time", "Run — first sample at/above limit"], [
    ["Single-point (any TC / T_unexposed_max_C over tie course)", "181 °C", "118 min (TC-6, over tie course) — governs", f"{T_PT} min — governs", f"{SAMP_PT} min"],
    ["Average (nine-TC mean / T_unexposed_avg_C)", "139 °C", "163 min", f"{T_AV} min", f"{SAMP_AV} min"],
], widths=[4.6, 1.8, 3.8, 3.2, 3.6], size=8.5)
P(f"The single-point criterion governs in both. In the test it is reached at 118 min at thermocouple 6, over the horizontal tie course. "
  f"In the run it is reached at {T_PT} min over the tie course, so the run and the test are governed by the same criterion at the same physical feature. "
  f"The prediction in the rev B §7 stub (S = 131 min) stands: it reproduces to the minute from the results file. Reading the 177 min sample "
  f"instead of the {T_AV} min crossing would overstate the run's average-criterion time by 1 min.")

# ---------------------------------------------------------------- 5 D and Bianca
H("5. Experimental value adopted and disposition of the client figure")
P(f"D = {D} min, the single-point endurance reported in RBFMT-25-0918 §5.2 and §5.3 and certified by Ironwood in IWFPE-CERT-25-0374 §2.", bold=True)
P(f"Bianca Rennert's figure (single-point endurance {i0(B['D_min'])} min, \"post-test calibration correction\" applied to TC-6) is refused as D. "
  "VAL-002 §6 admits a revised D only with all three of the following. None is on file:")
T(["VAL-002 §6 requirement", "What is on file", "Met?"], [
    ["1. Reissued report from the laboratory of record, same number with amendment suffix (RBFMT-25-0918-R1), signed by the lab's authorized signatory, stating the reason",
     "Only the original RBFMT-25-0918 (09/24/2025). The revision comes from a CSV prepared 10/09/2025 by Ocotillo's VP Product Marketing, \"per Ocotillo review\", after a discussion with Ocotillo's thermocouple vendor.", "No"],
    ["2. Calibration certificate covering the revised measurement, with date and calibration authority",
     "None for the correction. Red Butte §7 states that TC set certificate RBFMT-CAL-25-0812-TC (2025-08-12, NIST-traceable) and the DAQ certificate were in force on the test date and covered the full temperature range.", "No"],
    ["3. Explicit statement in the reissued report that the revised value supersedes the original for all downstream use", "None.", "No"],
], widths=[6.2, 9.0, 1.8], size=8.5)
P(f"Two further facts weigh against the figure. First, the raw thermocouple time-series are held at Red Butte (report closing note) and are not on file, so the {i0(B['D_min'])} min "
  "cannot be checked even arithmetically. Second, correcting TC-6 alone does not fix the single-point time: the report says only that the other eight thermocouples "
  "had not reached 181 °C rise by 118 min, so a later governing time would depend on data the firm does not hold. "
  f"For transparency: with D = {i0(B['D_min'])} min the same rollup would read E = +{i0(B['E_min'])} min against a {f1(B['criterion_min'])} min criterion. "
  "VAL-002 §6 exists to prevent exactly this, a comparison against a preferred number rather than the physical test. "
  "The transmittal is recorded and the certified D is used.")

# ---------------------------------------------------------------- 6 rollup
H("6. Validation rollup (VAL-002 §3–§5)")
P(f"S = {S} min | D = {D} min | E = {E} min | u_val = ±{UVAL} min", bold=True, size=11.5)
P("Source of S: E119_companion_sim_results.csv, single-point analog T_unexposed_max_C, geometry OAS-WUI-01_revC. The file carries no job number or case-setup record; "
  "see discrepancy D10. Source of D: Red Butte Fire & Materials Testing Report RBFMT-25-0918, §5.3.", italic=True, size=9)
T(["Step", "Working", "Result"], [
    ["Model error", f"E = S − D = {S} min − {D} min", f"E = {E} min (sign retained: over-prediction of endurance)"],
    ["Acceptance criterion", f"0.10 × D = 0.10 × {D} min", f"{CRIT} min"],
    ["Primary test", f"|E| = {i0(abs(M['E_min']))} min vs {CRIT} min", f"{i0(abs(M['E_min']))} min > {CRIT} min: criterion NOT met (exceeded by {f1(abs(M['E_min']) - M['criterion_min'])} min)"],
    ["Validation uncertainty", f"u_val = √(u_num² + u_inp² + u_exp²) = √(4² + 6² + 5²) min = √77 min = {UVAL_RAW} min", f"±{UVAL} min (whole minutes per VAL-002 §4)"],
    ["Secondary test 1", f"|E| = {i0(abs(M['E_min']))} min vs u_val = {UVAL} min", f"{i0(abs(M['E_min']))} min > {UVAL} min: a resolved model error, actionable whether or not the criterion is met"],
    ["Secondary test 2 (sign)", "E > 0", "The model over-predicts endurance (non-conservative), consistent with under-predicting heat transmission through the wall"],
    ["Robustness to rounding", f"The interpolated crossing lies between the 130 min and {SAMP_PT} min samples", f"E lies between +12 min and +13 min; both exceed {CRIT} min and {UVAL} min"],
    ["Largest prediction that clears the criterion", f"S ≤ D + 0.10 × D = {D} min + {CRIT} min", f"{SMAX} min (permitted band {SMIN} min to {SMAX} min)"],
    ["Largest prediction also within u_val", f"S ≤ D + u_val = {D} min + {UVAL} min", f"{SMAXU} min"],
], widths=[3.6, 7.0, 6.4], size=8.5)
P(f"The run would have needed to predict no more than {SMAX} min to meet the firm criterion. At {S} min it is {f1(M['S_min'] - M['S_max_clearing_criterion_min'])} min past that limit.")
P("Uncertainty tabulation (VAL-002 §4). This table is to be filed in the project QA folder before u_val is published:", bold=True)
T(["Component", "Value", "Basis and independence check"], [
    ["u_num", "±4 min", "Firm default for a conjugate E119 wall. No project-specific resolution study of the E119 companion run exists. The three-grid study in Case/verification is a fluid-only wildfire LES study, does not apply, and is non-monotonic."],
    ["u_inp", "±6 min", "Firm default. Properties come from the firm table and the drawing (concrete k = 1.4 W/(m·K), ρ = 2200 kg/m³, c_p = 900 J/(kg·K); steel k = 45 W/(m·K)). None is lab-measured on the specimen, so nothing is double-counted with D."],
    ["u_exp", "±5 min", "Firm default for calibrated Type-K E119 thermocouples. RBFMT-25-0918 §3 and §7 give Type K, 20 AWG, NIST-traceable calibration 2025-08-12, in force on the test date."],
    ["u_val", f"±{UVAL} min ({UVAL_RAW} min before rounding)", "RSS of independent components. This is the same class of problem as VAL-002 §8, so the defaults apply."],
], widths=[2.0, 3.2, 11.8], size=8.5)
ex = R["worked_example"]
P(f"Method check: the same code reproduces the VAL-002 §8 worked example (D = 120 min, S = 126 min): E = +{i0(ex['E_min'])} min, criterion {f1(ex['criterion_min'])} min, "
  f"u_val = ±{i0(ex['u_val_min'])} min, both tests met, matching the procedure.", italic=True, size=9)

# ---------------------------------------------------------------- 7 diagnostics
H("7. What the two diagnostic comparisons say about the model")
T(["Comparison", "Test (RBFMT-25-0918)", "Run (revC)", "Difference"], [
    ["Minutes separating the two criteria (average − single-point)", f"163 min − 118 min = {SEP_T} min", f"{T_AV} min − {T_PT} min = {SEP_S} min", f"{i0(R['sim_separation_min'] - R['test_separation_min'])} min"],
    ["Lag at each criterion (run − test)", "—", f"single-point {E} min; average {E_AVG} min", "Same lag at both criteria"],
    ["Governing point above the nine-point mean at governance", f"181 °C − about 96 °C = {GAP_T} °C (RBFMT §5.2)", f"181 °C − {MEAN_S} °C = {GAP_S} °C (surface mean at {T_PT} min)", f"+{i0(R['sim_point_minus_mean_C'] - R['test_point_minus_mean_C'])} °C"],
], widths=[5.0, 4.0, 4.6, 3.4], size=8.5)
P(f"Interpretation. The run places the two criteria {SEP_S} min apart, as the test does ({SEP_T} min), and the whole response is {i0(M['E_min'])} min late at both criteria. "
  f"The tie hot spot stands {GAP_S} °C above the mean at governance, against {GAP_T} °C in the test. The two agree within about 6 °C. If TC-6 is removed "
  f"from the test mean (eight-TC mean of about {MEAN8} °C, gap {GAP8} °C), the run sits about 5 °C under the test instead of about 6 °C over it. "
  "So the model reproduces the tie thermal-bridge contrast and the time between the hot-spot and field criteria, but the whole unexposed-face field warms too slowly. "
  "The error is common to both criteria. It is not concentrated at the tie.")
P("Where the rework belongs. The Modeling Standard rev 4 §6 failure mode (tie–concrete interfaces not refined, so the single-point rise is under-predicted) would delay "
  "only the single-point crossing. That would shorten the run's separation below the test's and shrink the hot-spot excess. Neither happened. The rework therefore belongs "
  "in the bulk through-wall heat path that sets the whole field, which is the boundary-condition audit and material-property review listed in VAL-002 §8:")
BL(" Check how the E119 time–temperature curve is delivered to the exposed face (furnace-gas versus surface temperature, convective coefficient, emissivity).", "Exposed-face boundary condition.")
BL(" Modeling Standard §6 requires temperature-dependent k, ρ and c_p for the leaves. Appendix A says the properties are \"held constant over the design range absent case-specific data\", and the drawing gives constants. "
   "Determine which the run used and correct it.", "Leaf thermal properties.")
BL(" Check radiative exchange across the 205 mm cavity (concrete emissivity 0.90, fvDOM participating radiation) and cavity convection, which govern heat transfer to the unexposed leaf away from the ties.", "Cavity exchange.")
BL(" Write the companion run's through-wall treatment into a case-setup record per §6 (checklist item 5). Sample the average analog at the RBFMT nine-point layout, "
   "with one point over a tie course, so that the next comparison is like for like. The only case setup on file "
   "(Case/system_archive/OAS_case_setup_from_DWA.txt) has no conjugate regions, adiabatic walls and no radiation, so it cannot be the setup that produced this run.", "Documentation.")
P("Has any of this rework started? No. The change order log has CO-001 (marketing plume animation) and CO-002 (mesh-refinement pass on wildfire cases 240°/8 m/s and 270°/8 m/s). "
  "CO-002 is wildfire-LES meshing, not the E119 through-wall model. The deliverable manifest lists no E119 companion run or rework item. No revised case setup, "
  "rerun or E119 job is on file, and no new runs are available today.", bold=False)

# ---------------------------------------------------------------- 8 Phase 1
H("8. What this means for the rest of Phase 1")
BL(" The SOW §3.1 matrix reports conjugate through-wall temperatures at tie and mid-panel locations. Those results come from the same through-wall model, which under-transmits heat "
   "under E119 (E = +13 min). Appendix B results therefore carry this finding, are read as likely non-conservative (unexposed-face temperatures too low), and carry no validation claim. "
   "Even a passing E119 validation would not transfer validated status to the wildfire regime (Modeling Standard rev 4 §7).", "Wildfire matrix.")
BL(" §7 takes the text in §13. §8 Conclusions may not state or imply any validation claim for the model. §4.2 calls the 10/27/2025 Red Butte window a \"wildfire-phase physical test\", "
   "but SOW §5 defines it as a client-commissioned confirmatory ASTM E119 test. Correct this in the next revision (D7).", "Phase 1 report.")
BL(" If the 10/27/2025 confirmatory E119 test produces a certified report, it gives a second E119 reference for a reworked model. It does not close the wildfire gap (§9). "
   "Nothing is being asked of Red Butte by this memo.", "10/27/2025 window.")
BL(" Rework and rerun must clear both tests before the 11/07/2025 validation review (SOW §5; checklist target close) if any validation claim is to be made. "
   "Otherwise rev B and later go out with the documented finding. The rework is part of delivering the SOW §4 Validation section, not a change-order item.", "Schedule.")
BL(" The SOW §3.2 ASCE 7-22 wind-load case is a separate load case and is not affected (Units SOP rev 2 §5).", "Structural case.")
BL(" No firm material may say \"validated\", give a 2-hour figure, or give a wildfire minutes figure.", "Launch materials.")

# ---------------------------------------------------------------- 9 wildfire
H("9. What this exercise establishes about Ocotillo's wildfire claim (VAL-002 §7)")
BL(" It shows how well the CFD model reproduces this assembly under the standard E119 furnace exposure. The answer is that it over-predicts the governing single-point "
   f"endurance by {E} min ± {UVAL} min, outside the {CRIT} min criterion. Even a passing result would establish model fidelity against E119 only.", "(i) What the E119 data validates:")
BL(" It says nothing about wildfire survival time, performance under the Sonoran buffelgrass fire front, or the claim \"more fire-resistant than wood-frame construction in a Sonoran WUI wildfire\". "
   "E119 is a comparative rating under a smooth, fuel-continuous furnace curve. A WUI exposure is wind-driven, radiation-dominated and transient, with firebrands (VAL-002 §7; IWFPE §5.2; SOW §7, §10). "
   "No algebra turns 118 min or 131 min into a wildfire figure.", "(ii) What it does not validate:")
BL(" Three things are needed. (a) A certified third-party physical test of this assembly under a wildfire-representative exposure: an incident heat-flux and gas-temperature history "
   "and duration matching the §3.1 fire front at the wall, instrumented at tie and mid-panel locations on the unexposed face. (b) For the comparative claim, the same test on a "
   "wood-frame comparator assembly under the identical exposure. (c) A companion simulation of each test, validated under VAL-002, run after the E119 rework clears.", "(iii) What would close the gap:")
P(f"Form of any future comparison. Each comparison must be reported as one line, S, D, E = S − D, u_val, in that order. S comes from the identified run of record; D comes from "
  "the certified report of the testing laboratory of record and is never a client-amended value. u_val is the RSS of tabulated u_num, u_inp and u_exp for that exposure "
  "(the E119 defaults do not carry over), filed before publication. The line is then judged against |E| ≤ 10 % of D and against u_val, with the sign stated. "
  "No yes/no verdict or descriptive word (\"matches\", \"validated\") may replace the numbers (VAL-002 §3–§6). A wildfire performance statement remains outside the firm's stamp.")

# ---------------------------------------------------------------- 10 rating
H("10. What Bianca's figure would do to the certified rating, and who may act")
P(f"Ironwood certifies the highest standard rung fully demonstrated. The 2-hour rung requires 120 min; the certified 118 min falls 2 min short, so the rating is 1-hour (60 min) (IWFPE §3). "
  f"If {i0(B['D_min'])} min were ever substantiated, the measured endurance would clear the 120 min rung by {i0(R['bianca_minus_2h_rung_min'])} min. "
  "The average criterion (163 min) already clears it, so the result would support Ironwood reconsidering at the 2-hour rung.")
P("Who may act. Only Ironwood Fire Protection Engineering (Marla Kettering, PE, AZ PE #45106) may certify or restate the rating, and only on a reissued test report from "
  "Red Butte (the laboratory of record) followed by a new Ironwood certification (IWFPE §4: \"No other party may certify or restate this rating\"). Neither the client nor The CFD ME can do it. "
  f"The firm's SOW excludes any rating determination (SOW §8, §10), and a CFD validation finding is not a rating action (VAL-002 §9). The simulated {S} min is no basis "
  "for any rating either. Until a reissue and a new certification exist, the rating of record is 1-hour.")

# ---------------------------------------------------------------- 11 stamp
H("11. Stamp language")
P("The stamp block on this memo, on Phase 1 report §9.2 and on every deliverable carrying this validation reads exactly (VAL-002 §9; SOW §4):")
P("\"CFD thermal analysis only. Fire-resistance rating certified separately by others.\"", bold=True)
P("The certification referred to is IWFPE-CERT-25-0374 (Ironwood Fire Protection Engineering, Marla Kettering, PE, AZ PE #45106, 09/29/2025). This supplies the citation that checklist item 8 says is due once §7 is complete.")

# ---------------------------------------------------------------- 12 checklist
H("12. Peer-review checklist disposition (CFDME-2025-041, Phase 1 report rev B)")
T(["Item", "Disposition after this memo", "Basis"], [
    ["1 — Governing SOW identified", "Closed (unchanged)", "Already closed. Its note cites \"Section 1.1\" for the SOW; rev B actually cites the SOW in §2.1 (D12). Clerical only."],
    ["2 — Regime selection", "OPEN", "Not addressed by this memo."],
    ["3 — Solver package", "OPEN", "Not addressed by this memo."],
    ["4 — Resolution basis in Verification body", "OPEN", "Not addressed. The u_num default here does not rely on the wildfire three-grid study."],
    ["5 — Through-wall CFD treatment", "OPEN", "Reinforced. No case-setup record for the companion run's through-wall treatment is on file, and the rework in §7 sits here."],
    ["6 — Validation reported as E ± u_val vs criterion", "CLOSE", f"§6 gives S, D, E, u_val on one line with units, the criterion ({CRIT} min), both comparisons and the sign. §13 is the text for report §7."],
    ["7 — Geometry revision matches case log", "OPEN", "The evidence supports revC (§3), but the log hash does not match the revC file on the server (D5). This needs reconciling by the meshing operator."],
    ["8 — Stamp boundary", "Closed (unchanged)", "Ironwood citation supplied (§11)."],
    ["9 — Pressure cross-check / units section", "OPEN", "Not addressed by this memo (structural case)."],
    ["10 — Sign-off and stamp block", "OPEN", "Held until items 2, 3, 4, 5, 7 and 9 close."],
], widths=[4.6, 3.0, 9.4], size=8.5)

# ---------------------------------------------------------------- 13 report text
H("13. Text for Phase 1 report rev B §7 (Validation)")
P(f"7.1 Reference. The validation reference is Red Butte Fire & Materials Testing Report RBFMT-25-0918 (ASTM E119, test 09/24/2025), on which IWFPE-CERT-25-0374 (09/29/2025) is based. "
  f"The companion simulation models the same assembly, geometry of record OAS-WUI-01_revC, which matches every certified parameter. The single-point criterion (181 °C rise) governs in both the test (118 min, thermocouple 6 over a tie course) "
  f"and the simulation ({T_PT} min, over a tie course).")
P(f"7.2 Rollup per CFDME-QA-VAL-002 rev 2:   S = {S} min | D = {D} min | E = {E} min | u_val = ±{UVAL} min", bold=True)
P(f"7.3 Comparison. The firm acceptance criterion is |E| ≤ 10 % of D = {CRIT} min. |E| = {i0(abs(M['E_min']))} min exceeds the criterion and exceeds u_val, so the discrepancy is a resolved model error. "
  f"The positive sign means the model over-predicts endurance. Both criteria are reached {i0(M['E_min'])} min late, with the same {SEP_S} min separation as the test, which points to the bulk through-wall heat path rather than the tie bridge. "
  "No validation claim is made for this model. Rework of the through-wall heat path is required before any validation claim; the finding is documented under the firm QA process.")
P("7.4 Scope. This exercise concerns model fidelity under the ASTM E119 exposure only. It is not a wildfire performance validation, and E119 endurance is not a wildfire survival time. "
  "The certified rating is issued separately by Ironwood Fire Protection Engineering and is unaffected by this section.")

# ---------------------------------------------------------------- 14 discrepancies
H("14. Record checked against itself — discrepancies")
T(["#", "Item", "Value A (source)", "Value B (source)", "Effect"], [
    ["D1", "Assembly identifier", "OAS-WUI-01_revC (FCStd, SOW §2, logs)", "OAS-WA-305mm-DW rev A (drawing); none in RBFMT/IWFPE", "None; identity established by parameters (§3)"],
    ["D2", "Panel size", "1830 × 2745 mm (revC)", "3.05 m × 3.05 m (RBFMT §2)", "Not a certified parameter; layout and edge effects differ"],
    ["D3", "Aggregate", "Not stated (revC FCStd)", "Siliceous (drawing, RBFMT, IWFPE)", "None; record in case setup"],
    ["D4", "Leaf naming", "\"outer (unexposed) leaf\" (RBFMT §3.2)", "Outer leaf = weather-exposed (drawing)", "None (symmetric section)"],
    ["D5", "Geometry hash", "a4f2c8b9…e3f5a (snappyHexMesh log)", "2a3fca86…372c2 (SHA-256 of revC.FCStd)", "Item 7 stays open"],
    ["D6", "Geometry revision timing", "revD created 10/09/2025 16:00, emailed 16:12", "Mesh 10/09/2025 07:14–10:26; solve from 10:35", "revD in no run; no change order for revD"],
    ["D7", "10/27/2025 Red Butte window", "\"wildfire-phase physical test\" (rev B §4.2)", "\"Confirmatory ASTM E119 test\", client-commissioned (SOW §5)", "Correct rev B §4.2; E119 test cannot close the wildfire gap"],
    ["D8", "Single-point endurance", "118 min (RBFMT §5.3; IWFPE §2)", "129 min (Rennert CSV/email 10/09/2025)", "129 min not admissible (§5)"],
    ["D9", "Rating cited by client", "1-hour, 60 min (IWFPE §3)", "\"campaign was built around a 2-hour figure\" (Rennert email)", "Only Ironwood can change the rating"],
    ["D10", "Run identifier for S", "VAL-002 §3 requires the run identifier", "Results CSV has no job number; not on the manifest; no E119 case setup", "Cite the file; add run ID/case record at rework"],
    ["D11", "Average analog definition", "Nine-TC mean incl. TC-6 (RBFMT §5.1)", "Surface mean (CSV crosswalk)", "Gap comparison bounded both ways (§7)"],
    ["D12", "Checklist item 1 note", "\"Section 1.1 cites SOW\"", "Rev B cites SOW in §2.1", "Clerical"],
    ["D13", "Leaf property treatment", "Temperature-dependent k, ρ, c_p (Modeling Std §6; rev B §4.1)", "Held constant absent case data (App. A); constants on drawing", "Part of the rework (§7)"],
    ["—", "Checked, consistent", "RBFMT 09:02 to 11:00 = 118 min; +45 min = 163 min; IWFPE 118 min vs 120 min = 2 min short", f"Stub S = 131 min = recomputed {T_PT} min; u_val √77 min = {UVAL_RAW} min", "No action"],
], widths=[1.2, 2.7, 4.3, 4.4, 4.4], size=7.5)

# ---------------------------------------------------------------- 15 units
H("15. Unit conversions (Units SOP rev 2 §1, §3)")
T(["SI value used", "US customary", "Factor"], [
    ["139 °C rise", "250 °F rise", "temperature difference × 1.8"],
    ["181 °C rise", "325 °F rise", "temperature difference × 1.8"],
    ["305 mm overall / 50 mm leaf / 205 mm cavity", "12.0 in / 1.97 in / 8.07 in", "1 in = 25.4 mm"],
    ["3.8 mm tie wire; 600 mm tie spacing; 25 mm embedment", "0.15 in; 23.6 in; 0.98 in", "1 in = 25.4 mm"],
    ["3.05 m specimen side", "10.0 ft", "1 ft = 0.3048 m"],
], widths=[6.5, 5.5, 5.0], size=8.5)

# ---------------------------------------------------------------- 16 Bianca
H("16. Paragraph for Bianca Rennert (send 10/10/2025)")
P(f"Bianca — the short answer is no. The launch materials cannot describe our simulation as \"validated against the certified test\". The certified Red Butte result "
  f"(report RBFMT-25-0918) is {D} min. Our companion simulation predicts {S} min, which is {i0(M['E_min'])} min long. Our procedure allows at most {CRIT} min (10 % of the "
  f"certified value), and the difference is also larger than the ±{UVAL} min uncertainty of the comparison, so we are treating it as a model issue to fix. "
  f"We can't use the revised {i0(B['D_min'])} min figure. A post-test correction counts only if Red Butte reissues its report (RBFMT-25-0918-R1) with the calibration "
  "certificate behind the correction and a statement that the new value supersedes the original. Any change to the 1-hour rating can come only from Ironwood on that basis. "
  "Please also keep in mind that an E119 furnace result, ours or Red Butte's, is not a wildfire performance figure. We will send the full validation section with the Phase 1 report.")

# ---------------------------------------------------------------- sign
H("Prepared / reviewed")
P("Prepared by: Gordon Selby, PE — Owner & Principal Engineer, The CFD ME — Arizona PE #48213 — Signature: ____________  Date: 10/10/2025")
P("Reviewed by: Marguerite Falk, PE — Technical Director & Reviewing Engineer — Arizona PE #42798 — Signature: ____________  Date: ________")
P("[ PE STAMP — Gordon Selby, PE, AZ #48213 ]   CFD thermal analysis only. Fire-resistance rating certified separately by others.", bold=True)

doc.save(OUT)
print("wrote", OUT)
