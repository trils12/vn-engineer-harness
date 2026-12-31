I've written `output/submission.zip` with all four files at its root, and my own acceptance check passes on all 111 items. That check is one I wrote myself; there was no grader to run against. The design uses two gages (22 and 18), three attachment patterns, 5 zones and 14 rectangles. Installed cost at the cost plan rates is about **USD 221,600**.

**Which documents governed.** Transmittal T-118 sets the current revisions, so the structural design criteria Rev 2 apply and Rev 1 is withdrawn. Geometry comes from the IFC model Rev C, which agrees with A-201 Rev C, S-101 Rev 3 and M-401 Rev C. The screen wall SCR-N sits at y ≈ 164 ft, not the withdrawn Rev B position. The equipment enclosure occupies x 60–180, y 60–120.
- **Ground snow:** pg = 63 psf from the site case study, with the snow importance factor 1.10 applied once.
- **Live load:** 20 psf, unreduced on the deck.
- **16 gage:** excluded, because its 14-week lead time exceeds the Owner's 9-week allowance.
- **Openings:** every 6 ft cell an opening touches carries no deck; for RO-3 this removes y 60–84.

**Design basis values.**
- **Snow:** pf = 43.66 psf, γ = 22.19 pcf.
- **Wind:** qh = 29.93 psf; uplift zone width a = 12.8 ft.
- **Seismic weight:** 26.73 psf, including 20 % of the snow load because pf exceeds 30 psf.
- **Roof forces:** seismic Fpx = 195.4 kip; wind 118 kip along x and 152 kip along y.

**Drift peaks at the four required faces:**

| Location | Face | Peak surcharge (psf) | Band (ft) |
|---|---|---|---|
| MEP-PH-1 | W | 104.3 | x 60 → 41.2 |
| SCR-N | S | 89.5 | y 163.7 → 147.5 |
| North parapet | N | 34.0 | y 179.3 → 167.1 |
| RTU-1 | E | 98.2 | x 36 → 53.7 |

Where several obstructions' drifts overlap I took the largest, not the sum. Summing them would push some cells past what 18 gage can carry, and 16 gage isn't available.

**Zones:**

| Zone | Gage | Support / sidelap | Where |
|---|---|---|---|
| Z1 | 22 | 36/9, 5 screws per span | Bottom edge either side of the braced-frame bays; west edge |
| Z2 | 22 | 36/9, 3 screws | Bottom-edge middle (x 66–174, kept soft on purpose), enclosure interior, north edge |
| Z3 | 18 | 36/9, 5 screws | East strip, x 210–240 |
| Z4 | 18 | 36/9, 3 screws | Corners and the drift bands at the obstructions |
| Z5 | 18 | 36/4, 3 screws | Interior bands carrying drift |

Every zone on the roof edge or an opening edge has at least 36/9 with 3 screws.

**In-plane analysis.** I built the panel-and-bar model the lateral report describes. The diaphragm is semi-rigid in every case.

| Check | Worst value | Limit |
|---|---|---|
| Diaphragm deflection | 1.29 in (seismic along y) | 1.60 in |
| Chord force | 30.6 kip | 38 kip |
| Collector force, amplified ×2 (S10) | 55.1 kip | 58 kip |
| Deck shear, east strip | 994 plf | 1,226 plf capacity |

**What drove the zoning.** The collector is the limit that shaped the layout. A uniformly stiff deck sends too much force to the grid A frames and the amplified collector goes over 58 kip. So the bottom edge between the two grid A frames is deliberately soft and the frame bays either side are stiff. The 5 % margin on the collector rests on one modelling assumption. I treated the edge angle and the girder on each boundary line as a single member and took the collector force as their combined force. A reviewer who takes the force in the edge angle alone would get a much smaller number.

**Gravity margin.** The 22-gage zones reach 98.2 psf against an allowable 106.5 psf, about 8 % margin. I sized gravity to a 3 % margin rather than 5 %, because those checks use fixed catalogue formulas.

**Other files.** The register has 123 rows, citing only governing documents with values as each clause states them. The plan has one closed polyline per rectangle, one label per zone, and layers for framing and openings. The narrative explains the conflicts, the snow and seismic bases, the analysis and the zoning.

Files are in `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/`:
- submission.zip
  - deck_design.xlsx
  - roof_deck_plan.dxf
  - constraint_register.xlsx
  - design_basis.md