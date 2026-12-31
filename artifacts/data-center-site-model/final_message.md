I've delivered the IFC4 model of the campus at `submission/model.ifc`. In my own checks, every one of the 17 binding requirements is met, both with Phase 1 standing alone and at full build-out. There was no grader in this run, so this rests on my checks only. One judgement call on the power-cable rule is explained at the end.

## Layout (metres, local coordinates; parcel 320 × 280, entrance on the south side)

| Item | Phase | Footprint (x by y) | Area | Height |
|---|---|---|---|---|
| Phase 1 data hall (DH_P1) | 1 | 109–192 by 205–260 | 4,565 m² | 8 m, 2 storeys, 9,130 m² floor area |
| Phase 2 data hall (DH_P2), northern area | 2 | 20.5–103.5 by 205–260 | 4,565 m² | 8 m, 2 storeys, 9,130 m² floor area |
| Substation (SUB) | 1 | 216–258 by 170–194 | 1,008 m² | 5 m |
| Cooling plant (CTP) | 1 | 212–244 by 228–254 | 832 m² | 4 m |
| Generator yard (GEN) | 1 | 274–300 by 230–250 | 520 m² | 3 m |
| Landscape berm (BRM) | 1 | 205–302 by 210–217 | 679 m² | 6 m |
| Stormwater retention (RET) | 1 | 30–90 by 4–40 | 2,160 m² | just below grade |

- **Data halls:** each is 83 × 55 m, a length-to-width ratio of 1.5 (2.5 allowed). The floor area is 9,130 m² against 7,200 required. Floor-to-floor height is 4.0 m (3.2–5.5 m allowed). Building height is 8 m (13.8 m allowed).
- **Generator yard:** it sits in the north-east, the part of the site farthest from both neighbouring homes.
- **Screening and noise:**
  - The berm blocks sound and sight lines from the generator yard and cooling plant to the southern receptor (R2).
  - DH_P1 blocks them from the western receptor (R1), and the berm also blocks R1's line to the generator yard. Neither screen depends on any Phase 2 building.
  - From both receptors, the generator yard cannot be seen at 1.7 m eye height.
- **Roads (6 m wide):**
  - **Phase 1:** a single entrance at (182, 0) on the south frontage. The road runs north through the upland corridor between the wetlands to y = 198, then east to the cooling plant and generator yard, with a short stub to the substation.
  - **Phase 2:** adds one branch west to DH_P2.
- **Medium-voltage cable:**
  - **Phase 1:** one line from the utility connection at (320, 195) into the substation, and one from the substation to DH_P1.
  - **Phase 2:** adds one line from the substation to DH_P2. It stays clear of all Phase 1 buildings.
  - Every line ends within 2 m of what it serves (5 m allowed).

## Results against the brief

| Requirement | Limit | Phase 1 alone | Full build-out |
|---|---|---|---|
| Setback from lot lines (2.3) | at least 18 m | 20 m minimum | 20 m minimum |
| Distance from wetlands (4.1, 4.4) | at least 8 m | 10.9 m minimum | 10.9 m minimum |
| Generator yard to occupied buildings (3.2, Schedule B) | at least 28 m | 30 m minimum | 30 m minimum |
| Building within 18 m of the road (3.1, Schedule C) | 18 m | 10 m worst | 10 m worst |
| Site coverage (2.5) | 13,530 m² | 6,925 m² | 11,490 m² |
| Retention area (4.2: 11.8% of roofs and roads) | 1,128 / 1,722 m² required | 2,160 m² | 2,160 m² |
| Noise at R1 / R2 (5.1) | 42.35 dB(A) | 36.5 / 36.8 | 37.1 / 37.0 |
| Cable + 0.3 × road length (7.1, 6.4) | 314 / 473 | 226.5 | 375.1 |
| Total cable vs longest distance it serves (6.2) | at least equal | 128.7 m vs 100.2 m | 253.9 m vs 182.1 m |

The design objective (cable length plus 0.3 × road length) is 375.1, against the reference cost of 454.7.

## Model contents

The model follows the delivery contract (`docs/ifc_contract.md`):
- Each program building is an extruded solid with real storeys and its identity data: layout ID, type, phase and gross floor area.
- The roads, cables and the connection diagram are stored on the site record. Every road and cable carries its phase tag.

## The one interpretation you should know about

I read clause 6.2 literally: the total cable length must be at least the single longest straight-line distance the system serves. The model meets that by a wide margin. A stricter reading would require each cable line to be at least as long as the distance between the centres of the two things it connects. Under that reading the DH_P2 line fails: it is 125 m against 182 m. Meeting it for every line would push the total to about 503, over the 473 cap, with this layout.

**Files:**
- `submission/model.ifc` (the deliverable)
- `/tmp/requirements.csv` (list of binding requirements)
- `/tmp/w/design.py` and `/tmp/w/build_ifc.py` (the layout and the script that writes the model)