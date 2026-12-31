I've delivered `output/submission.zip` with the six requested files. The cheapest programme that meets every requirement in my analysis costs about **$436,529** at the project unit prices. Four pads (CR-P1, CR-P2, CR-P4, CR-P6) go on spread footings over rammed aggregate piers, served by two rigs. CR-P3 and CR-P5 stay on plain spread footings.

I checked the delivered files against the source documents with a separate script, written apart from the design code. Every item passes: bearing, settlement and movement between neighbouring units, footing shear and steel, shear-wall stability, concrete limits, pier limits, the rig count, the costs and the file formats.

**Programme and decisions**

| Pad | Decision | Bearing depth | Spread only | Improved | Governing constraint |
|---|---|---|---|---|---|
| CR-P1 | Improved | 48 in | $236,178 | $82,502 | Bearing |
| CR-P2 | Improved | 45 in | $265,013 | $89,285 | Bearing |
| CR-P3 | Spread | 45 in | $33,042 | $56,433 | Bearing |
| CR-P4 | Improved | 42 in | $59,229 | $47,545 | Bearing |
| CR-P5 | Spread | 42 in | $18,117 | $36,607 | Bearing |
| CR-P6 | Improved | 48 in | $209,410 | $86,038 | Bearing |

Pad costs leave out rig mobilisation.

- **Two rigs at $40,000 each:** RIG-1 serves CR-P1 and CR-P2; RIG-2 serves CR-P4 and CR-P6. Each improved pad gets one production modulus test.
- **Why two rigs:** a rig can serve at most two pads. CR-P1, CR-P2 and CR-P6 each save about $125,000–175,000 by being improved, so they need two rigs. CR-P4 saves only about $11,700, too little to pay for a rig of its own, but it uses the free slot on the second rig.
- **CR-P3 and CR-P5** are cheaper on plain spread footings whether or not a rig is on site.
- **Mixed pads:** CR-P1-F1 and CR-P4-F1 are plain spread footings; the rest of those two pads is improved.

**Design basis**
- **Frost:** the current NOAA 1981–2010 data give a 100-year air-freezing index of 556 °F-days at the county station. That is over the county's 500 threshold, so foundations bear at least 42 in down. The superseded 1951–1980 value of 416 was set aside.
- **Bearing capacity:** no presumptive values were used. Each allowable pressure is the lowest of the Terzaghi, Meyerhof and Brinch Hansen methods in the governing foundations manual, corrected for groundwater. The factor of safety is 3.5 for CR-P1, P2, P3 and P6, 3.0 for CR-P4 and 2.5 for CR-P5.
- **Settlement:** layered elastic method from RFI-019. The limits are 1 in total and 1/500 between neighbouring units; I designed to 95% of both.
- **Aggregate piers:**
  - stress ratio 10 and 30-in piers;
  - share of footing area covered by piers between 0.33 and 0.40;
  - top-of-pier stress no more than 18,000 psf;
  - treatment 8–9 ft below the footing, using each pad's tested pier stiffness.
- **Concrete:**

  | Pads | Sulfate class | Strength | Max water–cement ratio |
  |---|---|---|---|
  | CR-P1, CR-P4 | S1 | 4,000 psi | 0.50 |
  | CR-P2, CR-P6 | S2 | 4,500 psi | 0.45 |
  | CR-P3 | S0 | 4,000 psi | 0.50 |
  | CR-P5 (de-icing exposure, class F3) | S0 | 5,000 psi | 0.40 |

- **Shear-wall footings:**
  - factor of safety against sliding about 2.5–2.7, against a required 2.0;
  - the wind resultant stays within the middle third of the footing;
  - factor of safety against uplift about 3.0–3.2.
- **Documents set aside:** the cancelled and superseded documents, the adjacent-parcel report and the bridge settlement criteria. The design basis gives the reason for each and the values involved.

**Points to confirm**
- **CR-P5 safety factor:** I used the 2.5 Warehouse value from the criteria table. A note on that table asks for more than 3 where floors need extreme movement limits, and nothing in the documents says that applies here. If a reviewer reads it the other way, CR-P5's allowable bearing would be about 20% too high. Designing it at 3.0 would add about $3,600.
- **Reinforcement:** the steel ratio I report is slightly above the strict requirement, so it holds whichever way the ratio is defined. This adds a small amount of steel cost.
- **Shear-wall footing length:** I held each footing to 24–28 ft and checked the overhangs past the wall ends. Longer footings priced a little cheaper, but I did not want to rely on overhangs that long.
- **Footing overlap:** several neighbouring footings are closer than 1.5 times their width, and some physically overlap. For example, CR-P1-F5 reaches station 77.1 ft, inside the wall footing at 77 ft. As RFI-017 directs, each unit is designed on its own with no reduction for overlap. These need to be detailed as combined footings in the construction documents.

**Files** (archive root of `/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`)
- `foundation_geometry.json`
- `ground_improvement_plan.json`
- `foundation_schedule.xlsx`
- `foundation_feasibility_matrix.md`
- `constraint_register.xlsx` — 107 rows; the substantive requirements come first, and the seven rows for set-aside documents are at the end, each marked as set aside.
- `design_basis.md`