I've delivered `output/submission.zip` with the five files the brief asks for: `takeoff.csv`, `locations.csv`, `bom.csv`, `register.csv` and `basis.md`. The basket total is **$18,174.90**. I also wrote an independent acceptance check (`/tmp/acceptance_check.py`). It reruns the bill's arithmetic, pricing bands, spare and carton rounding, assembly rules and the keynote and addendum counts against the source documents, and everything passes. It cannot prove the drawn device counts themselves. Those come from automatic matching of plan symbols against the E-001 legend, which I checked visually.

**Device quantities**

| Mark | Qty | Mark | Qty | Mark | Qty |
|---|---|---|---|---|---|
| R1 | 55 | R7 | 6 | F3 | 3 |
| R2 | 8 | R8 | 0 | F4 | 6 |
| R3 | 8 | J1 | 38 | F5 | 30 |
| R4 | 6 | P1 | 7 | F6 | 0 |
| R5 | 28 | F1 | 12 | D1 | 27 |
| R6 | 4 | F2 | 4 | | |

**How the counts were built**
- **Match lines:** each plan draws the devices beyond its match line in grey for reference. I counted each device only on the sheet that owns it, and a cross-sheet check found no device counted twice.
- **Enlarged plans:** the Electrical/Entry strip and the PDU gallery are counted only from E-231, E-232 and E-233.
- **Addendum 02:** it is dated 2026-08-07, after the sheets' revision of 2026-07-27, so it governs.
  - It deletes the four clouded R5 receptacles on E-201.
  - It adds two R2 quadraplex receptacles at the first and second positions from the south. Both fall in the entry vestibule, so both are DAMP.
- **Keyed notes (none of these devices is drawn):**
  - F1, 8: one per structural column bay on the north and south walls, on masonry.
  - F1, 4 more: one at each exit door. D-01 and D-02 are in the 2-hour wall; D-04 and D-05 are in stud walls.
  - R5, 28: one per CRAH unit (4 perimeter plus 24 in-row, from A-101), taken as stud wall because the note names no wall.
  - R7, 6: one floor box per PDU.
- **Unresolved symbols:** a square with a diamond inside appears once on E-232 (PDU Gallery 2 of 7, bay A4) and once on E-233 (PDU Gallery 6 of 7, bay C4). The legend's R7 has a circle, not a diamond, so neither carries a quantity.

**Conditions and assemblies**
- Each device's condition follows your order of precedence: what E-002 sets first, then the DAMP areas on A-102, then the construction of the nearest A-102 wall.
- One P1 pull box in bay A1 is nearly a tie: 0.745 m from the south masonry wall and 0.758 m from the 2-hour wall. It is also about 5 mm outside a damp apron. I carried it as masonry.
- Where a condition allowed more than one item, I chose the cheapest permitted one:
  - The fire alarm appliances are the 120 V buzzer-strobe and strobe. Fire alarm appliances are usually 24 V, so you may want to revisit this.
  - Masonry boxes are BOX-MAS-4KO and damp receptacles are DEV-GFCI-20.
- The catalogue has no extra-duty while-in-use hood. The basis states the requirement and the bill carries no line for it; the same applies to R5's while-in-use cover.
- I treated a quadraplex as two duplex receptacles on one box and one ring. The only rings in the catalogue are for one device, so this is a judgement call.
- Each duct smoke detector carries installation only, plus a 4-inch box, because Division 23 supplies the detector.

**Pricing and purchase**
- Each item is priced at the rate for the band its required quantity falls in, using each price-list line's own breaks. Manual clause E-20 instead gives bands of 1–24, 25–99 and 100+; the basis records this conflict.
- Purchase quantity is the required quantity plus the Owner's 5% spare, rounded up to whole cartons. The basis tabulates required quantity, purchase quantity and carton size for every item.

**Other discrepancies recorded in the basis**
- The A-102 door schedule lists wall "P-R1" for doors D-01 to D-03, which is not a partition type. I used the wall each door is drawn in.
- The keynote F1s are reported on E-211, the fire alarm plan. The keynote R5 and R7 devices are reported on the device plan covering the bay of the unit they serve. Only the per-sheet totals for these devices depend on that choice.

`register.csv` has one row for each of the manual's 23 clauses, naming the document and clause each was satisfied against.