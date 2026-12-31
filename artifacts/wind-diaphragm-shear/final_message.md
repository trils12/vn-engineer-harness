# Building A2 – Lateral Package (Wind): Roof Diaphragm, Chords, Collectors and Shear Wall Loads

The package is complete and has been checked against the criteria and the design limits; every check passes. It is delivered as `output/submission.zip`. All loads, unit shears, reactions, chord forces and deflections in it are allowable-stress values (0.6 × wind), and the drawing and the calculations say so on their face.

## Cost and limits

**The installed cost is $224,296.74, under the owner's $310,000 cap.**

| Item | Cost |
|---|---|
| Roof deck | $149,662 |
| Chords and collectors | $18,405 |
| 198 deck-to-panel embeds | $36,630 |
| 8 panel base tie-downs | $19,600 |

| Limit | Result | Allowed |
|---|---|---|
| Diaphragm deflection, worst wind case | 0.518 in | 0.55 in |
| Wall panel drift | 0.039 in | 0.84 in (h/400) |
| Change in the west wall reaction between the two finest meshes | 0.15 % | 5 % |
| Deck shear, every zone | at least 5 % reserve | — |
| Chord and collector forces, every line | at least 5 % reserve | — |
| Panel base shear, every panel | at least 5 % reserve | — |
| Distinct deck types | 4 | 4 |

The diaphragm analysis uses the semi-rigid method the design criteria require. It reproduces the criteria's published verification example exactly, and the reported quantities are taken at the 5 ft mesh.

## Wind loads
- Basic wind speed 115 mph, Risk Category III, Exposure C, directionality factor Kd 0.85.
- Topographic factor Kzt 1.19 and ground elevation factor Ke 0.8671, based on the finished floor at 3940.0 ft.
- Velocity pressure is 28.75 psf at the 28.00 ft roof deck, 29.37 psf at the 31 ft parapets and 30.31 psf at the 36 ft screen wall.
- The extra force the parapets and screen wall deliver to the roof deck, because they cantilever above it, is included.

## Design
- **Deck:** 
  - Zones Z12 and Z42 use D18-36/9-4.
  - Zone Z33 uses D20-36/9-4.
  - Zones Z21, Z23 and Z41 use D22-36/7-2.
  - All other zones use D22-36/4-2.
  - In zone Z22 the deck spans 4 ft, so its stiffness is increased by 1.15; its strength is not.
- **Chords and collectors:** the generator-yard chord C-E2 is PL12x1; every other line is PL3x3/8.
- **Panel connections:**
  - Embeds are the greater of the 8 ft spacing count (taken as ceil(L/8)+1) and the shear count.
  - Tie-downs are provided on S01–S03, N101, N112, W01–W03, W05, W13, W15, N201, N202, N204 and E201–E204.

## Points for your attention
- **Generator-yard corner panel:** panel E201 initially attracted 18.1 kips. Its base connection is rated at 14.0 kips and cannot be adjusted in the field. Enlarging chord C-E2 and stiffening selected deck zones brought it to 92 % of capacity.
- **Embed count:** I used the conservative reading of the spacing rule (embeds at both panel ends). The looser reading, a minimum of two per panel, would save about $11,000.
- **How the loads and shears were applied and reported:**
  - Each wall line carries one uniform roof-level load, its total roof reaction divided by its length.
  - Every quarter-point station is equally distant from two mesh elements. The value of the element with the smaller coordinate is reported. In three cases the two elements differ by more than the review tolerance, for example 44 vs 101 plf on line S at 0.75 in W02.
  - A positive torsional eccentricity is taken as a counter-clockwise moment. If you use the opposite sign, W09 with W10 and W11 with W12 swap.
- **As-built conditions that govern:**
  - The screen wall on panels N108–N111 tops out at 36.00 ft, against 31.00 ft on the 2024 schedule.
  - Panel S14 has a field-cut opening that is not on the shop drawings. Its 1.5 ft leg is neglected because it is narrower than the 2 ft minimum.
- **Documents not used:** criteria Rev 0, roof plan Rev A, panel elevations Rev 1, the 2024 panel schedule (except for comparison) and the Hall B study of Building A1. The design basis lists all 14 conflicts between issued documents, with both values and how each was resolved.
- **Governing wind case per wall line (largest reaction):** S W07, E W10, N1 W06, W W01, N2 W04, E2 W01.

## Files
All five are inside `output/submission.zip`:
- `lateral_schedule.xlsx` – the nine schedule sheets
- `diaphragm_plan.dxf` – plan views of the unit shears and wall reactions, transverse and longitudinal
- `constraint_register.xlsx` – 95 requirement rows
- `calculations.pdf` – 7 letter-size portrait pages
- `design_basis.md` – the design-value and governing-scenario tables, plus the document conflicts