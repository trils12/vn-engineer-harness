I've delivered the turnover package at `output/submission.zip`. It contains `flush_plan.csv`, `chemistry_plan.csv`, `acceptance_matrix.csv`, `schedule.csv`, `resources.json`, `constraint_register.csv` (101 rows) and `MOP.md`. Before packaging, I checked the files against the project documents with a separate set of 298 checks, built independently of the design calculations, and all passed. No outside verifier was available.

**Circuit scope and hydrostatic tests**
- Circuits are taken from the Rev C P&IDs. The superseded M-PID-103 Rev A shows line 4033 in C4; Rev C, which governs, puts it in C5.
- The test record CX-02 lists all eight circuits as passed, but only four pressure charts are on file. Section 01 91 13 cl.1.3 does not accept a result without its evidence.
- C3, C5, C6 and C7 are therefore tested at 127.5 psig for 120 minutes, all finished by hour 8. C1, C2, C4 and C8 are not retested.

**Flush skids**

| Circuit | Skid | Head margin |
|---|---|---|
| C1 (flushed at 1,217 gpm) | FS-1200-A | 19 % |
| C2, C3, C5 | FS-1200-A | 57–73 % |
| C6, C7, C8 | FS-600-A | 31–60 % |
| C4 | FS-600-B | 33 % |

- The FS-1200 is used only from hour 48, when it is delivered.
- The roof panel's 45 kW allows only one FS-600 on C7.
- A single FS-600 on C5 would leave only 3.7 % head margin, so C5 uses the FS-1200.
- Flushing flows are 3 % above the flow that gives the minimum velocity in the slowest leg: 4.0 ft/s on the plate-heat-exchanger and cold-plate circuits C2–C6, 3.28 ft/s elsewhere.

**Treatment programme**
- Polysilicate-azole on every circuit. Nitrite programmes are excluded because chloride plus sulfate in the makeup water is 860 mg/L, over the 800 mg/L limit. C6's aluminium cold plates need this programme anyway.
- **Passivation:** 45 ppm silica, plus 11 ppm tolyltriazole on the copper circuits C4–C7. pH is held at 7.5–7.9 on copper circuits and 7.5–8.5 elsewhere.
- **Film hold:** 14 days (336 h), from the tables the criteria document names for passivation (UFC 3-230-13 Tables 5-14/5-15). Its other table gives 10–12 days but is written for a different duty.
- **Turnover:** the passivation charge is kept and topped up to 85 ppm silica and 12 ppm tolyltriazole.
- **Cleaners:** CL-210 on the galvanized circuit (C8) and the aluminium circuit (C6), CL-100 elsewhere.
- **Softening:** the makeup water's hardness (288 mg/L) is over the 250 mg/L softening limit. The turnover top-ups therefore come from the site softener, which supplies about 5,233 gal a day, and are spread over days 44–46.

**Rinse and cascades**
- 6 displacements on C1–C3 and C8, 8 on C4–C7.
- Five rinses take one displacement from another circuit's final rinse: C8→C6→C7, C4→C2 and C1→C5→C3.

**Water and discharge**
- Water drawn is 619,007 gal (479,029 metered, 139,978 trucked). No day goes above 90 % of its limit, including the reduced supply on days 2, 3 and 6.
- 487,356 gal goes to the sewer at MH-14. That is under the 500,000 gal cap in the Rev B authorisation; the earlier revision and RFI-031 say 540,000.
- 47,142 gal is hauled by tanker:
  - the spent cleaning solution from C4–C8, because its copper or zinc is above the 1.0 mg/L local limit;
  - the initial flush water from C4–C7, which is what keeps the sewer total under the cap.

**Schedule**
- Cleaning is finished by hour 242 (milestone at hour 528).
- Every film hold is at least 336 hours and ends by hour 1056 (milestone day 44).
- Final fills run on days 44–46, and the last activity finishes at hour 1105, before turnover at hour 1128.
- Two crews at most are on the works at any time.

**Cost: $65,103.49**

| Item | Cost |
|---|---|
| Crew (32 shifts) | $26,240 |
| Skids (22 unit-days) | $13,420 |
| Haul | $7,920 |
| Chemicals | $7,201 |
| Water | $5,742 |
| Sewer | $4,581 |

**Governing constraints (as stated in `MOP.md`)**
- The rinse endpoint, measured in conductivity, governs C1–C3 (margin 0.0198) and C4, C5 and C7 (margin 0.0107).
- The authorised discharge volume governs C6 and C8 (margin 0.0253).

`MOP.md` also records the document conflicts with both values, the defects found in the documents, the margins and judgement calls, the work excluded from pricing (test pump, cascade holding tank, fine filtration) and a hazard-communication safety section.

**Judgement calls that could be challenged**
- **Copper-circuit rinse water goes to the sewer.** The spent cleaning solution itself is hauled, but the first one or two rinse discharges from C4–C7 could still be above the 1.0 mg/L copper limit. Each batch is sampled before release and diverted to tanker if it fails. Hauling all four rinses instead would add about $20,000.
- **Softener limit.** I applied it to the turnover top-ups. Without it, all final fills could be done in one day, saving about $2,900.
- **Final fill runs with the components back in service.** The bypass spools come off at final fill, so those steps run at reduced flow (250–600 gpm) to keep each component within its pressure-drop limit. Those velocities are below the flushing minimum, which the specification applies only to flush, cleaning and rinse.
- **Cost could come down further.** I stopped optimising once every check passed; tighter packing of crew shifts would likely reduce the crew line.