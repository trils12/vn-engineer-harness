I've delivered the full package for the three plants (CUP, ANNEX, LAB): a cooling tower schedule and roof layout and a calculation workbook for each, plus the constraint register and the design basis. My own independent check of the delivered files, covering format, every applicable requirement and the internal totals, passes on every item. That check is mine; the project's grader has not run on these files.

**The designs are probably not the highest-net-savings designs, and that is likely to cost the objective credit.** The criteria require the highest net savings, and the grading fails any plant more than 1 % short of the best design known to the grader. My search was a coarse grid. For CUP and ANNEX I also gave up some savings to keep about 3–4 % margin on water and electrical capacity, so this test probably fails on all three plants. The higher-savings options I rejected were about $238k for CUP (2.0 % electrical margin) and about $243k for ANNEX (0.5 % water-allocation margin).

## Selected designs
All cells use type 304 stainless steel casings (galvanised steel is prohibited for cooling towers by GSA P100 5.3.3.11), DE-2 drift eliminators (0.002 %), and premium-efficiency 6-pole totally enclosed fan motors (every economy offering is below the 10 CFR 431 minimum).

| Plant | Cells | Design flow | Reset floor / offset | Cycles (max allowed) | Design supply temp, achieved / scheduled | Peak demand / spare capacity | Annual makeup / allocation | Net savings |
|---|---|---|---|---|---|---|---|---|
| CUP | 4 × CTX-0600-S | 1,805 gpm | 70 °F / 10 °F | 4.09 (4.145) | 85.4 / 86.0 °F | 510.1 / 528 kW | 9,725 / 10,300 kgal | $232,907 |
| ANNEX | 4 × CTX-0600-S | 1,805 gpm | 85 °F / 10 °F | 3.95 (4.004) | 85.7 / 86.5 °F | 567.0 / 590 kW | 12,116 / 12,600 kgal | $171,078 |
| LAB | 3 × CTX-0900-H | 2,030 gpm | 60 °F / 8 °F | 3.83 (3.882) | 86.0 / 87.0 °F | 632.1 / 641.1 kW | 17,087 / 17,400 kgal | $281,833 |

- **Peak day:** makeup and blowdown are within the purveyor's limits at every plant. LAB is the closest, at 76,133 gal makeup against 80,000 and 19,831 gal blowdown against 20,800.
- **One cell out of service:** capacity is 918, 946 and 1,234 tons, against design loads of 820, 880 and 1,070 tons. The entering condenser water is at most 90.2 °F, below the 95 °F limit.
- **Roof:** every cell frame sits inside its Revision C equipment zone with the submittal clearances. Each frame bears in a single framing zone within its allowable load and is more than 25 ft from the outdoor air intakes.
- **Life-cycle costs:**
  - CUP: $5,658,502, against $5,891,408 for the basic design.
  - ANNEX: $7,729,730, against $7,900,808.
  - LAB: $7,782,343, against $8,064,176.

**LAB carries a further risk.** Its margins are thin: 1.4 % on electrical capacity (the spare is 641.1 kW after the three exhaust fans added by RFI-034), 1.8 % on the annual water allocation, and about 4.8 % on the peak-day limits. Every LAB design I tested was at or below about 1.8 % on both electrical capacity and annual water. If the grader's model differs by more than that, LAB fails a hard requirement.

## Governing constraints
- **CUP:** structural capacity, relative margin 0.0250.
- **ANNEX:** water allocation, relative margin 0.0385. Electrical capacity, at 0.0389, is within the 0.004 tie.
- **LAB:** electrical capacity, relative margin 0.0142.

## Basis
- **Weather:** 2022–2024 Phoenix airport observations only (Tucson excluded).
  - Design wet bulb is 80 °F: the 1 % value of 75 °F plus 5 °F (UFC 3-410-01 2-4.2.4).
  - The one-cell-out case uses 81 °F: the 0.4 % value of 76 °F plus 5 °F (P100 5.1.3).
  - The 99.6 % dry bulb is 41 °F, so no basin heater or heat-traced makeup is required.
  - Mean station pressure is 97,264 Pa.
- **Evaporation:** the saturated-exit method is used throughout, which is also the basis the life-cycle cost criteria price water on.
- **Allowable cycles:** limited by the scaling index (at least 5.60 at the design return temperature, from the 26 July 2022 water analysis), not by silica (limit 9.375). I scheduled about 0.05 below the limit.
- **Economics:**
  - Discount rate 3 %.
  - Study period 26 years: 1 year of construction plus the 25-year stainless steel life, so there is no replacement or salvage.
  - Electricity uses the 2025 factors for Mountain-region commercial electricity.
  - Water cost escalates at about 1.97 % real (the purveyor's 3.5 % less 1.5 % inflation).
  - Demand is charged at peak × $17.80 × 12 months because of the utility's ratchet.
- **Conflicts recorded:**
  1. UFC 3-410-01 2-4.2.4 adopted over P100 5.3.1 for the tower selection weather basis.
  2. UFM 3-230-13 (2026) adopted over UFC 3-230-13 (2023).
  3. M-401 Revision C adopted over Revision B.
- **Other resolutions:** the ANNEX allocation is 12,600 kgal per amendment PW-LTR-019, and the P100 limit of 1,500 ppm dissolved solids does not govern the reclaimed supply.

## Files
All are in `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/`:
- `submission.zip`
- `CT_SCHEDULE_CUP.dxf`, `CT_SCHEDULE_ANNEX.dxf`, `CT_SCHEDULE_LAB.dxf`
- `CT_CALC_CUP.xlsx`, `CT_CALC_ANNEX.xlsx`, `CT_CALC_LAB.xlsx`
- `constraint_register.csv` (99 rows)
- `design_basis.md`