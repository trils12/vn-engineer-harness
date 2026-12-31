"""Builds the L-4 street tree memo (Sundial -> Callaway) from one set of computed figures."""
import math, datetime as dt
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ---------------- inputs (source noted) ----------------
SPACING_LF = 20                     # CP-PW-GM-2025-04 sec. 2; Title 30 sec. 30.64.030(k), medium canopy
frontages = [                        # L-2 Streetscape Frontage Summary / Turf_Planting_Tabulation 'Frontage & Trees'
    ("Windmill Ln. frontage (Phase 3 extension)", 2560, 34),
    ("Interior collector (both sides)", 1180, 16),
    ("Rainbow Blvd. entry frontage", 420, 8),
]
ENTRY_TREES, PARK_TREES = 6, 10      # L-1 plant schedule (PIE, ULP)
TURF_SF, TURF_FT = 18400, 5.5        # Irrigation Demand Worksheet, Inputs & Rates
DRIP_SF, DRIP_FT = 22200, 1.0
GAL_PER_TREE = 2000
GAL_PER_ACFT = 325851
TREE_UNIT, EMITTER_UNIT = 485.00, 12.50   # CC Unit Cost Schedule 7.09; Estimate item 7.42
EST_UNROUNDED = 5356565.75           # Estimate F191+F192 (recomputed from workbook formulas)
EST_TOTAL = 5357000                  # Estimate F193 / Tracker B-01

# ---------------- calculations ----------------
rows = []
for name, lf, shown in frontages:
    req = math.ceil(lf / SPACING_LF)
    rows.append((name, lf, req, shown, req - shown))
LF = sum(r[1] for r in rows); REQ = sum(r[2] for r in rows); SHOWN = sum(r[3] for r in rows)
ADD = REQ - SHOWN
avg_spacing_shown = LF / SHOWN

def acft_trees(n): return round(n * GAL_PER_TREE / GAL_PER_ACFT, 2)
turf_af = round(TURF_SF * TURF_FT / 43560, 2)
drip_af = round(DRIP_SF * DRIP_FT / 43560, 2)
trees_before = SHOWN + ENTRY_TREES + PARK_TREES
trees_after = REQ + ENTRY_TREES + PARK_TREES
tr_b, tr_a = acft_trees(trees_before), acft_trees(trees_after)
tot_b, tot_a = round(turf_af + drip_af + tr_b, 2), round(turf_af + drip_af + tr_a, 2)

add_cost = ADD * (TREE_UNIT + EMITTER_UNIT)
est_new = math.ceil((EST_UNROUNDED + add_cost) / 1000) * 1000
assert math.ceil(EST_UNROUNDED / 1000) * 1000 == EST_TOTAL

# business-day check of the County's stated second-round review time
HOL = {dt.date(2026, 11, 26), dt.date(2026, 11, 27), dt.date(2026, 12, 25)}
def add_bd(d, n):
    c = 0
    while c < n:
        d += dt.timedelta(1)
        if d.weekday() < 5 and d not in HOL: c += 1
    return d
review_end = add_bd(dt.date(2026, 11, 30), 20)
latest = dt.date(2026, 12, 18)
while add_bd(latest, 20) > dt.date(2026, 12, 18): latest -= dt.timedelta(1)
present_deadline = dt.date(2024 + 2, 12, 23)
fmt = lambda d: d.strftime("%m/%d/%Y")
assert REQ == 208 and SHOWN == 58 and ADD == 150

# ---------------- document ----------------
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.9); s.top_margin = s.bottom_margin = Inches(0.8)

def P(text="", bold=False, italic=False, size=None, align=None, space=4):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(space)
    return p
def RP(parts, style=None, space=4):
    p = doc.add_paragraph(style=style)
    for t, b in parts:
        r = p.add_run(t); r.bold = b
    p.paragraph_format.space_after = Pt(space)
    return p
def B(text, lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if lead: p.add_run(lead).bold = True
    p.add_run(text); p.paragraph_format.space_after = Pt(2)
    return p
def N(text, lead=None):
    p = doc.add_paragraph(style="List Number")
    if lead: p.add_run(lead).bold = True
    p.add_run(text); p.paragraph_format.space_after = Pt(2)
def H(text):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = True; r.font.size = Pt(12)
    r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
def T(header, data, widths=None):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Light Grid Accent 1"
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; c.text = ""; c.paragraphs[0].add_run(h).bold = True
    for row in data:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    for row in t.rows:
        for i, c in enumerate(row.cells):
            for p in c.paragraphs:
                for r in p.runs: r.font.size = Pt(9)
            if widths: c.width = Inches(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

P("SUNDIAL ENGINEERING & SURVEY", bold=True, size=13, space=0)
P("4720 S. Rainbow Blvd., Suite 210, Las Vegas, NV 89103  ·  (702) 555-0142  ·  NV COA #C-3874", size=9, space=8)
P("MEMORANDUM", bold=True, size=14, space=6)
for k, v in [("To:", "Garrett Nokes, Vice President, Land Development — Callaway Land Partners"),
             ("From:", "Max Braddock, Project Manager — Sundial Engineering & Survey"),
             ("cc:", "Lee Chastain (Callaway); Bea Cortland, PLA (Ocotillo Landscape Studio); Priya Sarwal, EIT (Sundial); Project file 2201-03"),
             ("Date:", "10/31/2026"),
             ("Project:", "Desert Sage Ranch Phase 3 (Job No. 2201-03) — IP-26-100288 / FM-26-100290 / TM-22-500041"),
             ("Subject:", "CC-PW comment L-4 (street frontage trees) — can the revision go back to Yeoman with the 11/30/2026 resubmittal?")]:
    RP([(k + " ", True), (v, False)], space=1)
P("", space=2)

H("1. Decision")
RP([("Not as a clerical redline. ", True),
    ("I will not commit Sundial to the L-4 street tree revision for 11/30/2026 on that basis. "
     "Comment L-4 asks for 150 more street trees (58 shown, 208 required). That nearly quadruples the streetscape tree planting in HOA common area. "
     "Under Condition 14 of the TM-22-500041 approval (03/14/2022), only Comprehensive Planning can decide whether this is a significant change. "
     "Garrett, neither you nor I can decide that by calling it clerical. Until Planning has decided in writing, nobody can promise a date for this item.", False)])
RP([("What I am approving now: ", True),
    ("Bea starts the street tree revision today. It uses the same CHL/PAR/PBR palette that is already on L-1 and in the 2022 Phase 1/2 approval. "
     "Priya and I rerun the irrigation demand, the water budget and the bond estimate from Bea's count.", False)])
RP([("What I am holding: ", True),
    ("(a) the park palette changes Bea showed on 10/30. They stay out of the L-4 revision so that they cannot pull the tree item into design review. "
     "(b) closing L-2/L-3 on counsel's exemption letter (see Section 8).", False)])
RP([("How the L-4 response can still be in the 11/30 package: ", True),
    ("all four of the following have to happen first.", False)])
N(" Planning (Odette Marchetti) confirms in writing that the street tree revision is not a significant change under Condition 14. "
  "I send her the request, the red-line comparison and the Phase 1/2 recording reference by 11/04. We need her answer by 11/20. "
  "If Callaway wants a fallback, a design-review application must be filed with Comprehensive Planning by 11/25/2026 for the 12/16/2026 Enterprise TAB. "
  "Callaway, as applicant, decides that and signs the application.", "Planning's written determination.")
N(" Bea shows that all 208 trees can be placed outside the sight-visibility zones, driveways and utility easements. "
  "Any tree that cannot be placed needs a written Alternative Standards request under sec. 30.64.050. "
  "Comprehensive Planning approves those at its discretion, so that is process too, not a redline. Due 11/13.", "Physical fit of 208 trees.")
N(" Frontage lengths are reconciled against C-2/C-3 and the final map geometry, because County staff will check them against the map. "
  "A Shade Coverage Exhibit (30% target) is added to the sheets. Due 11/13.", "Frontage check and shade exhibit.")
N(" The revised irrigation worksheet and water budget (4.20 ac-ft/yr), the revised estimate (about $5,432,000) and LVVWD's confirmation of the higher common-area demand. "
  "All go out with the package. Sheets are sealed by Bea under comment L-1. Due 11/20.", "Supporting documents.")
RP([("Separate from L-4, the 12/18/2026 recordation does not work with an 11/30 resubmittal. ", True),
    (f"Yeoman's letter says second-round review generally takes 20 business days. Counted from 11/30, that ends about {fmt(review_end)}. "
     f"To finish by 12/18, the County would need the complete package by {fmt(latest)}. "
     f"The statutory presentation deadline for this map appears to be {fmt(present_deadline)}: two years after the Phase 1/2 map recorded on 12/23/2024. "
     "That date, not 12/18, is the date we cannot miss. Section 6 has the details and the decisions I need from you.", False)])

H("2. What L-4 requires and what the current sheets show")
P("Required count = each frontage rounded up to the next whole tree at 1 per 20 lf, then summed "
  "(CP-PW-GM-2025-04 §2; Title 30 sec. 30.64.030(k), medium-canopy tier). Shown counts are from the L-2 Streetscape Frontage Summary (Rev 0, 08/21/2026).")
T(["Frontage", "Length (lf)", "Required (1/20 lf)", "Shown (L-2)", "To add"],
  [(n, f"{lf:,}", r, s, a) for n, lf, r, s, a in rows] + [("Total", f"{LF:,}", REQ, SHOWN, ADD)],
  [2.6, 0.9, 1.2, 0.9, 0.7])
B(f" L-1 General Note 7 and Sections A–C on L-2 already say 'one tree per twenty linear feet' and '@ 20' O.C.'. "
  f"But 58 trees on {LF:,} lf works out to one tree per {avg_spacing_shown:.0f} lf. The sheets contradict themselves. Yeoman's 208 is just our own frontage total divided by 20.",
  "The sheets say the standard is met, but the count does not meet it.")
B(" Rainbow Blvd.: 21 trees in 420 lf, with the sight-visibility zone at the Rainbow/collector entry kept clear of planting over 24 in. (L-4 notes; Condition 6; sec. 30.52.025). "
  "Interior collector: lots 1–13 front it (FM Sheet 3), so there are driveways, plus a 10-ft PUE across the front of every lot. L-1 Note 12 bars trees in any utility easement without the utility's written permission. "
  "Windmill Ln.: 128 trees in 2,560 lf, with the Desert Sage Pkwy. curb returns at Sta. 22+80. Nothing in the current layout shows that 208 locations exist.",
  "Physical fit is not shown.")
B(" The 4,160 lf counts only arterial/collector strips. Local-street frontage is left out as 'owner-planted at building permit' (L-2 note; tabulation note E12). "
  "The County guidance measures along the property line on every street. CC&R §4.4 says the Streetscape Common Area runs along the entire street frontage. "
  "Also, 1,180 lf for both sides of a collector on a site whose north line is 2,640 ft needs to be checked against C-2/C-3. "
  "If staff measure more frontage, the required count goes up at 1 tree per 20 lf.",
  "The frontage figure is ours, and staff will verify it.")
B(" CP-PW-GM-2025-04 §§3 and 6 expect a frontage-by-frontage count table and a Shade Coverage Exhibit (30% of streetscape area at 15-year canopy). "
  "The current set has neither. If the 208 trees do not reach 30%, the guidance expects more trees or larger-canopy species.",
  "Shade coverage.")

H("3. Irrigation demand behind the revision (Condition 28; comment L-4)")
P("Rates are unchanged from the Phase 3 Irrigation Demand Worksheet (08/15/2026): turf 5.5 ft/yr, drip 1.0 ft/yr, trees 2,000 gal/tree/yr, 325,851 gal per ac-ft. "
  "Rounding follows the worksheet (each line to 0.01 ac-ft/yr). Turf and drip areas are unchanged. Only the tree count moves.")
T(["Component", "Current (08/21 submittal)", "With L-4 revision", "Change"],
  [("Spray turf, Parcel A (18,400 sf)", f"{turf_af:.2f}", f"{turf_af:.2f}", "0.00"),
   ("Drip planting (22,200 sf)", f"{drip_af:.2f}", f"{drip_af:.2f}", "0.00"),
   (f"Trees ({trees_before} → {trees_after}; street {SHOWN} → {REQ}, +6 entry, +10 park)", f"{tr_b:.2f}", f"{tr_a:.2f}", f"+{tr_a - tr_b:.2f}"),
   ("Total, ac-ft/yr", f"{tot_b:.2f}", f"{tot_a:.2f}", f"+{tot_a - tot_b:.2f} (+{(tot_a / tot_b - 1) * 100:.0f}%)")],
  [2.9, 1.4, 1.3, 1.1])
P(f"Check: {trees_after} × 2,000 = {trees_after * 2000:,} gal/yr ÷ 325,851 = {trees_after * 2000 / GAL_PER_ACFT:.3f} ac-ft/yr. "
  "Three follow-ups: "
  "(i) Both workbooks (Irrigation Demand Worksheet and Water Budget) must be reissued together, or they will no longer agree with each other. "
  "(ii) The LVVWD will-serve (07/22/2026) covers the common-area irrigation demand 'indicated in the developer's submittal', which was 3.28 ac-ft/yr. "
  "I will get LVVWD to confirm in writing that it also covers 4.20. "
  "(iii) The drip tab has no line for the 420-lf Rainbow Blvd. frontage strip, only the entry monument. Bea needs to confirm that area is counted somewhere.")

H("4. Cost and bond effect (comment A-6)")
P(f"Item 7.09 (24-in box tree, $485.00 per the CC Unit Cost Schedule) goes up by {ADD} trees, and item 7.42 (drip emitter assembly, $12.50) by {ADD} assemblies. "
  f"That adds ${add_cost:,.0f}. "
  f"The estimate total is recomputed from the workbook formulas: ${EST_UNROUNDED:,.2f} + ${add_cost:,.0f}, rounded up to the next $1,000, "
  f"gives ${est_new:,} (now ${EST_TOTAL:,}; +${est_new - EST_TOTAL:,}). "
  "So the $5,357,000 bond number you gave the surety broker on 10/30 is not final. "
  "Detail 6 root barriers at street trees next to a public walk are not priced anywhere in the estimate. Priya will add them, so the final number will be somewhat higher. "
  "Kessler re-seals the estimate.")

H("5. The rule that decides whether this adds process")
B(" 'Any significant change to approved plans, including but not limited to landscape and streetscape treatments in common areas, shall be subject to design review as a public hearing before the applicable Town Advisory Board and Planning Commission prior to staff-level action.' "
  "Public Works plan approval is staff-level action. If the change is significant, Yeoman cannot approve the landscape sheets until the TAB and the Planning Commission have heard it. "
  "The approval letter makes every condition a prerequisite to final map recordation.", "Condition 14 (TM-22-500041 approval, 03/14/2022):")
B(" The approval letter does not name a decision-maker. At the 06/22/2026 pre-app (notes §3.3), Odette Marchetti said Planning would decide on the actual change once it is on paper, using a red-line comparison against the 2022 palette. "
  "Comment A-3 and tracker Outstanding Item 9 say the same. (The 02/17/2022 Detailed Team Review draft, Condition 15, names the Director. It is marked 'DRAFT — DO NOT CITE', and I am not relying on it.)",
  "Who decides:")
B(" The case that this is not significant: the species are unchanged, all three street species are in the 2022 approved palette, and the 2022 Phase 1/2 sheets carry the same 1-per-20-lf note. The revision only makes Phase 3 match the standard the approved plans already state. "
  "The case against: 150 more trees is a visible change to the streetscape in HOA common area, and the HOA (Sagebrook letter, 10/17/2026) is already watching how Phase 3 compares with Phase 1/2. "
  "I think the first case is the stronger one for the trees alone. "
  "The park palette changes Bea showed on 10/30 are much more exposed, which is why they are held out of this revision.", "My read, for the request to Planning:")
B(f" The 11/18/2026 meeting is already closed: its application deadline was 10/28/2026. The next meeting is 12/16/2026, and the complete application is due to Comprehensive Planning by 11/25/2026. "
  "The Planning Commission hearing comes after that, and the file has no PC date. "
  "So if Planning says 'significant', the landscape cannot be approved by staff before 12/18. "
  f"It probably cannot be approved before {fmt(present_deadline)} either.", "Enterprise TAB calendar:")

H("6. Schedule: what 11/30 actually buys")
T(["Item", "Date", "Source"],
  [("Resubmittal target", "11/30/2026 (Mon)", "Tracker Milestones; your 10/30 confirmation"),
   ("Second-round review, 20 business days (Thanksgiving 11/26–27 and 12/25 excluded)", f"about {fmt(review_end)}", "CC-PW letter 10/09/2026, Resubmittal Instructions"),
   ("Latest County receipt for 20 business days to end by 12/18", fmt(latest) + " (Wed)", "computed"),
   ("Target recordation", "12/18/2026 (Fri)", "Tracker Milestones"),
   ("Presentation deadline, successive map: Phase 1/2 map recorded 12/23/2024 + 2 years", fmt(present_deadline) + " (Wed)", "NRS 278.360 as quoted in the 03/14/2022 approval; FM Bk 175 Pg 60"),
   ("TAB application deadline / meeting", "11/25/2026 / 12/16/2026", "Enterprise TAB 2026 calendar")],
  [3.3, 1.5, 2.0])
B(" Under the County's stated review time, an 11/30 resubmittal finishes after 12/18, and the certificate signatures (comment M-6) still come after technical review. "
  "Recording on 12/18 depends on Yeoman turning the review around faster than his own letter says, whatever we do on L-4.", "12/18 is not supported by 11/30.")
B(" The successive-map clock runs from the 12/23/2024 recording. It does not run from the 03/14/2022 TM approval (Curtis Hallenbeck, 10/15), "
  "and the 'covered to 03/14/2028' figure from Silver Butte (10/26) is wrong. An extension can only be applied for in writing after the period has expired, and the decision is discretionary. "
  "The County already declined Callaway's early filing on that ground (Planning letter, 12/30/2024). "
  "Missing the deadline ends all proceedings under TM-22-500041. Planning has not yet confirmed the date in writing. "
  "On 10/16 Odette asked us for the recording date and reference before she will put it on letterhead, and that has not been sent. I am sending it today.",
  "12/23/2026 is the date we cannot miss.")
B(" I recommend we tell Yeoman by 11/06 that we intend to resubmit on or before 11/18, ask whether he can review on that basis, and move the internal lock to 11/13. "
  "If L-4 is not cleared by then, the rest of the package still goes. The L-4 response will then show the Planning determination as pending, and Yeoman will carry the comment into his second-round matrix. "
  "That protects the deadline better than holding everything to 11/30.", "Recommendation (your decision):")

H("7. Record check: tracker and file against each other")
T(["Item", "Record says", "Conflicting record / fact", "Effect"],
  [("Tracker Milestones, 11/18 TAB", "Listed as a milestone", "Application deadline for 11/18 was 10/28, already past when the tracker was dated 10/31", "Remove; earliest is 12/16 (file by 11/25)"),
   ("Tracker Outstanding #9 (TAB/A-3)", "Target 11/10", "Needs Planning's written determination; TAB fallback filing due 11/25", "Request goes to Planning 11/04"),
   ("Tracker Outstanding #1 / M-1", "Presentation deadline '—, CONFIRM WITH PLANNING', target 11/06", "Computable from the approval letter and FM recording: 12/23/2026; Odette's 10/16 request still unanswered", "Send recording reference today"),
   ("Tracker Log, L-4 note", "'Street frontage planting revised to 1 tree per 20 lf', status Open", "No revised sheets exist; sheets still Rev 0 with 58 trees", "Reword; status stays Open"),
   ("Internal lock date", "Tracker 11/22/2026", "11/22/2026 is a Sunday; my 10/09 email said 11/13; Bea's sheets due 11/04 (10/30 notes)", "Use 11/13"),
   ("Resubmittal vs. recordation", "11/30 resubmittal → 12/18 recordation", f"20 business days from 11/30 ≈ {fmt(review_end)}", "See Section 6"),
   ("Bond basis (Tracker B-01; 10/30 notes)", "$5,357,000", f"L-4 adds about ${est_new - EST_TOTAL:,}; root barriers not priced", f"≈ ${est_new:,} + barriers"),
   ("L-1 GN 7 / L-2 sections", "Trees @ 20' O.C., standard met", f"58 trees on {LF:,} lf = 1 per {avg_spacing_shown:.0f} lf", "Corrected in revision"),
   ("Tabulation 'Frontage & Trees' A24", "Cites L-1 'General Note 6' for the canopy standard", "Canopy standard is General Note 7; Note 6 is turf spray", "Correct in reissue"),
   ("Transmittal & Clearance Log, landscape entry 08/21", "'CLEARED' (Comprehensive Planning)", "Landscape comments L-1 to L-6 open since 10/09", "Status should read open"),
   ("07/28 email vs. 10/30 meeting", "'No changes to the streetscape palette'", "10/30: more street trees and a modified park palette", "Condition 14 request covers the trees only"),
   ("Your 10/22 email", "'Clerical redlines'; no TAB time", "Condition 14 / A-3 decide; Planning decides, not Callaway or Sundial", "Section 1 conditions")],
  [1.45, 1.45, 2.3, 1.5])

H("8. Related item: not part of this decision, but it affects it")
P("Counsel's 10/20 letter says the nonfunctional turf prohibition does not apply anywhere in Phase 3 because the subdivision is single-family. "
  "SNWA Bulletin WRC-2024-07 §2 says the single-family carve-out is lot-based, and HOA-owned common-area parcels, including parks, fall outside it. "
  "CP-PW-GM-2025-04 §5 says the same thing. "
  "The 18,400 sf of Parcel A turf has no play area (the playground was cut in the 07/2026 VE pass), and the 12/31/2026 conversion deadline applies to it. "
  "I cannot close L-2/L-3 in the matrix on the letter as written. "
  "I will send you and Adrienne a separate note on it. Any park redesign that follows will almost certainly go to Planning under Condition 14, which is another reason to keep it separate from the tree revision.")

H("9. Actions")
T(["#", "Action", "Owner", "By"],
  [(1, "Send Odette Marchetti the Phase 1/2 recording reference (12/23/2024, Bk 175 Pg 60) and ask for the successive-map presentation deadline on letterhead", "M. Braddock", "10/31/2026"),
   (2, "Send Planning a red-line comparison (Phase 3 street trees vs. 2022 approved palette, trees only) and request a written Condition 14 determination by 11/20", "M. Braddock / B. Cortland", "11/04/2026"),
   (3, "Tell Yeoman the L-4 path and ask about resubmitting on or before 11/18", "M. Braddock", "11/06/2026"),
   (4, "Decide: (a) resubmittal date (11/18 recommended vs. 11/30); (b) whether to authorize a protective design-review application for the 12/16 TAB", "G. Nokes (Callaway)", "11/06/2026"),
   (5, "Tree layout: 208 locations clear of sight zones, driveways and PUE/easements; list of any shortfall; frontage reconciled to C-2/C-3; Shade Coverage Exhibit; count table on L-1", "B. Cortland / P. Sarwal", "11/13/2026"),
   (6, "Reissue Irrigation Demand Worksheet and Water Budget (4.20 ac-ft/yr); written confirmation from LVVWD that the will-serve covers it", "B. Cortland / M. Braddock", "11/13 / 11/20/2026"),
   (7, "Revise the estimate (trees, emitters, root barriers); Kessler re-seals; send the bond number to the surety broker", "P. Sarwal / J. Kessler", "11/13/2026"),
   (8, "If there is no written 'not significant' determination by 11/20: file the design-review application (signed by Callaway as applicant)", "Callaway / M. Braddock", "11/25/2026"),
   (9, "Sealed L-1 to L-4 with revision triangles and red-line set; L-4 matrix response; tracker corrected per Section 7", "B. Cortland / M. Braddock", "with resubmittal")],
  [0.3, 4.1, 1.4, 0.9])
P("I'll call your direct line today to go through this. It is in writing because items 4 and 8 are Callaway's decisions and need to be on the record.", italic=True)
P("")
P("Prepared for signature:", space=18)
P("______________________________", space=0)
P("Max Braddock, Project Manager", bold=True, space=0)
P("Sundial Engineering & Survey  ·  mbraddock@sundialensv.com  ·  (702) 555-0144", space=0)
P("Date: 10/31/2026", space=6)
P("Sources: CC-PW 1st-review letter 10/09/2026; TM-22-500041 approval 03/14/2022; Ph 1/2 final map rec. 12/23/2024; Planning EOT response 12/30/2024; "
  "CP-PW-GM-2025-04; Enterprise TAB 2026 calendar; L-1–L-4 Rev 0 (08/21/2026); Turf & Planting Tabulation, Irrigation Demand Worksheet and Water Budget (08/15/2026); "
  "Engineer's Estimate (10/10/2026); CC Unit Cost Schedule (01/01/2026); LVVWD will-serve 07/22/2026; CC&Rs Exhibit; Resubmittal Tracker (10/31/2026); pre-app notes 06/22/2026; weekly notes through 10/30/2026.",
  italic=True, size=8)

out = "/app/files/output/DSR_Ph3_L-4_StreetTree_Memo_to_Callaway_10312026.docx"
doc.save(out)
print("saved", out, REQ, SHOWN, ADD, tot_b, tot_a, est_new, fmt(review_end), fmt(latest))
