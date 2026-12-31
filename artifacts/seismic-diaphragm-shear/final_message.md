I've delivered the lateral design package for Building B in `output/submission.zip`, with all five files filled from the templates. The design meets every requirement I could check in all 12 design cases, with at least 5 % margin on the capacity checks. The installed cost is $331,699, which is 84 % of the $395,000 cap. My own independent check of the delivered files passes all 425 items. No project verifier was available, so this hasn't been confirmed against the grading protocol.

**Seismic basis**
- **Code and site:** ASCE/SEI 7-22, Risk Category III (the 911 tenant), importance factor 1.25, Site Class D. The ground motion values are 0.44 g (short period) and 0.24 g (1 second), which puts the building in Seismic Design Category D.
- **Shear wall system:** intermediate precast shear walls, with R = 4, Cd = 4 and overstrength 2.0. The tabulated 2.5 is reduced by 0.5 because the roof is a flexible diaphragm, as SDC-02 §4 allows. This system is permitted up to 40 ft in this category and the building is 28 ft. It is the cheapest permitted choice:
  - Special precast walls would add $183,870 in detailing premium and need the dearer ductile connectors.
  - Ordinary precast walls are not permitted in this category.
- **Base shear:** the seismic coefficient is 0.1375, the effective weight is 2,270 kips and the base shear is 312 kips (LRFD).
- **Wall weight at the roof:** 1,716 plf, which allows for the parapet levering on the roof (FEMA P-2192 form). The parapet above the deck accounts for 316 plf of it.
- **Diaphragm force:** 198.9 kips E-W (1,105 plf) and 227.3 kips N-S (947 plf).
- **Wall anchor force:** 755 plf, using the flexible-diaphragm amplification factor of 2.0 on all four walls.

**As-built geometry.** I aligned the interior scan with the four survey targets. It confirms the erection log and RFI-041:
- D-3 is 15.5 ft wide.
- The pier between D-4 and D-5 is 14.5 ft.
- Louver L-2 is 16 ft wide, at 154–170 ft.
- The electrical yard opening EY-1 is 44 ft wide.

**Analysis.** I followed the project's analysis protocol, DAP-2, stage by stage. The wall model reproduces its published example exactly (stiffness 1,279.4 kip/in). Design forces are the envelope of the flexible, rigid and semi-rigid results for every case, including the 100/30 combinations, the phase-2 roof units and the two erection cases at half load.

**Design**

| Item | Choice | Governing check |
|---|---|---|
| Deck zones | Z1 P5; Z2, Z3, Z6 P3; Z7 P2; Z4, Z5, Z8–Z12 P4 | Highest zone at 0.92 of capacity |
| Roof deflection (incl. wall drift) | — | 3.07 in in the final cases, 3.76 in during erection, against the 4.0 in limit |
| All 20 chord, collector and drag strut lines | L4x4x3/8 (C1) | 33.9 kip highest demand vs 57.4 kip capacity |
| Panel joints | No connectors (isolated panel piers) | — |
| Base tie-downs | 4-#8 dowel (BA2) on every panel | 53.7 kip highest demand vs 66 kip |
| Wall anchors | Joist seat anchors (WA1) at 6 ft | 0.90 of capacity; this governs on every wall line |
| Erection bracing | 12 kip braces at 20 ft | Meets the erection criteria (ERC-07) |

**Cost breakdown**

| Scope | Cost |
|---|---|
| Deck attachment | $70,987 |
| Chords, collectors and drag struts | $23,712 |
| Joint connectors | $0 |
| Base tie-downs | $73,710 |
| Wall anchors | $13,440 |
| Shear wall detailing premium | $149,850 |
| **Total** | **$331,699** |

**Assumptions you should confirm**
- **Anchor 1.4 factor:** I applied the 1.4 increase for steel anchorage parts (ASCE 7-22 12.11.2.2.2). This is what sets the 6 ft anchor spacing; without it, 8 ft would work and save about $3,400.
- **Wall weight:** I used the full wall length, with no deduction for openings.
- **Louvers:** I treated louvers 12 ft or wider as openings that need drag struts.
- **Member capacities:** the documents give none, so I used steel compression strength over a 6 ft unbraced length.
- **Overstrength:** I used 2.0. If a reviewer uses 2.5, the collector members still pass.

**Conflicts between documents and how I resolved them** (all recorded in the design basis):
- **Risk Category:** III governs over the II on the old architectural code block.
- **Site and ground motion:** the 2026 Building B data governs. The 2019 Parcel 4B report, the ASCE 7-16 file and the Risk Category II file are for other conditions and were not used.
- **Opening positions:** the RFI, erection log and scan govern over PC-101 Rev 2 for D-3, D-4, L-2 and EY-1.
- **L-2 panel mark:** the shop tickets put L-2 in panel N-12, but the erection plan puts N-12 at 92–102 ft. I used the scan position.
- **S-10 width:** S-10 is listed as 6 ft, but the as-built pier is only 14.5 ft.
- **Roof plan revision:** A-101 Rev 3 governs over the archived Rev 1.
- **Wind:** the memo shows wind is lower than seismic, so it was not used.

**Files** (in `output/submission.zip`):
- `design_record.json`
- `diaphragm_plan.dxf`
- `seismic_calculations.xlsx`
- `constraint_register.xlsx` – 86 requirements, none from superseded or other-building documents
- `design_basis.md`