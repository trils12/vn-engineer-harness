Gordon, I've written the validation memo, and the answer for Bianca is no: the E119 companion simulation did not validate. It misses both the firm's acceptance criterion and the uncertainty test. I recommend that section 7 goes into the Phase 1 report with this documented finding and makes no validation claim; under our procedure that decision is the reviewing engineer's.

**Is it the certified assembly?** Yes. This rests on matching every parameter in Ironwood's certified-geometry table, not on the names, because the documents use different identifiers. The certification (IWFPE-CERT-25-0374), the Red Butte test report (RBFMT-25-0918), the drawing (OAS-WA-305mm-DW rev A) and the run geometry (OAS-WUI-01_revC) agree on:
- leaves of 50 mm each, an open-air cavity of 205 mm, and 305 mm overall;
- siliceous aggregate, which comes from the drawing because the revC file doesn't record it;
- 9-gauge (3.8 mm) truss ties at 600 mm on centre, embedded 25 mm in each leaf.

There are three caveats:
- The run panel is 1830 × 2745 mm, while the test specimen was 3.05 m × 3.05 m. Panel size isn't a certified parameter, but the nine-thermocouple layout isn't reproduced in the run.
- revD (the parapet) was created after the mesh was built, so it is in no run.
- The geometry hash in the mesh log doesn't match the revC file on the server, so that is still unreconciled.

**Governing criterion and the stub prediction:**

| | Single-point (181 °C rise) | Average (139 °C rise) |
|---|---|---|
| Test | 118 min (thermocouple 6, over a tie) — governs | 163 min |
| Run (crossing times) | 131 min — governs | 176 min |

The 131 min prediction in the section 7 stub stands.

**Experimental value and Bianca's figure:** I adopted the certified 118 min. Her 129 min is refused. Our procedure accepts a revised value only with a reissued Red Butte report (RBFMT-25-0918-R1), a calibration certificate for the correction, and a statement that the new value supersedes the original. None of these exists.

**Error against criterion and uncertainty:**
- S = 131 min, D = 118 min, E = +13 min, u_val = ±9 min (√77 = 8.77 min before rounding).
- The criterion is 10 % of D, which is 11.8 min. The 13 min error exceeds it and also exceeds the uncertainty, so it is a model error to act on rather than measurement scatter.
- The positive sign means the model over-predicts endurance, which is the non-conservative direction.
- The largest prediction that would have cleared the criterion is 129.8 min.

**What the two comparisons say about the model:**
- **Time between the two criteria:** 45 min in the test and 45 min in the run, with both criteria reached 13 min late.
- **Governing point above the nine-point mean when the criterion is reached:** 85 °C in the test against 91 °C in the run.
- **Caveat on that second figure:** the run reports a whole-surface mean, not a nine-point mean. If thermocouple 6 is left out of the test mean, the run sits about 5 °C under the test instead of about 6 °C over.
- **Conclusion:** the model gets the hot spot over the tie right, but the whole wall warms too slowly. The rework belongs in the heat path through the bulk of the wall: the furnace-side boundary condition, temperature-dependent leaf properties, and radiation and convection across the cavity. Finer mesh at the ties won't fix it.
- **Rework status:** not started. The only mesh change order (CO-002) is wildfire mesh refinement, and no E119 rerun or revised case setup is on file.

**What it means for the rest of Phase 1:**
- The wildfire-matrix through-wall temperatures come from the same through-wall model. They should be read as likely too low and carry no validation claim.
- Report §4.2 calls the 10/27/2025 Red Butte window a wildfire test, but the SOW defines it as a confirmatory E119 test. That should be corrected in the next revision.
- A validation claim can appear in Phase 1 only if a reworked run clears both tests before the 11/07/2025 validation review.

**Wildfire claim:** E119 data can only show how well the model handles the E119 furnace exposure, and here even that fails. Closing the gap would need:
- a certified physical test of this wall under a wildfire-representative exposure;
- a wood-frame wall tested under the same exposure, for the "more fire-resistant" claim;
- a companion simulation of each test, reported as one line of S, D, E and u_val in that order, with D taken from the certified lab report.

**Certified rating:** if 129 min were ever substantiated, it would clear the 120 min two-hour threshold by 9 min. Only Ironwood (Marla Kettering, PE) can act on that, and only after Red Butte reissues its report. Until then the 1-hour rating stands.

**Stamp language:** "CFD thermal analysis only. Fire-resistance rating certified separately by others."

**Checklist:** the memo lets you close item 6. Items 2, 3, 4, 5, 7 and 9 stay open, and item 10 stays open until they close. Item 7 stays open because of the hash mismatch.

The memo also contains ready-to-insert section 7 text, a table of 13 discrepancies found in the project records with both values and their sources, a unit conversion table, and the paragraph to send Bianca today. That paragraph says no plainly, gives the numbers, and explains what a valid amendment to the test result would take.

Files are in `output/`:
- `CFDME-2025-041_E119_validation_memo_revA.docx` — the memo
- `calc/` — supporting files:
  - `e119_validation_calc.py` — the calculation
  - `build_memo.py` — builds the memo from the calculation results
  - `results.json`, `crossing_times.csv` — the calculation results
  - `requirements.csv` — the list of requirements drawn from the documents
  - `acceptance_check.py` — an independent check of the memo against the source files