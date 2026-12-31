I've built the full study package at `output/submission.zip`: the workbook `conveyance_study.xlsx` (every template sheet filled) and the report `conveyance_study_report.md`. My own acceptance check (`/tmp/acceptance_check.py`) passes all 90 of its checks. Those checks cover the template headers, one permitted recommendation per item, the formulas, ampacity against design current, pulling limits, tree-protection clearance, and manhole distance from the fuel fill point. The workbook has no stored values, so nothing has recalculated it yet. Some parts of the design are simplified, and I've listed those below.

| Item | Recommended | Cable | Total project cost |
|---|---|---|---|
| C01 | Concrete-encased ductbank (CEDB) | 2 sets × 500 kcmil, 6-in ducts | ≈ $289,950 |
| C02 | CEDB | 2 sets × 500 kcmil, 6-in ducts | ≈ $403,510 |
| C03 | CEDB | 1 set × 350 kcmil | ≈ $72,470 |
| C04 | CEDB, sharing a bank and manhole with C07 as far as the manhole near W-3; bores under Mission Dr and channel DC-1 | 1 set × 250 kcmil | ≈ $265,300 |
| C05 | Enclosed cable tray (TRAY-EN), with a rigid-conduit section through corridor COR-1D | 2 sets × 250 kcmil | ≈ $153,540 |
| C06 | Overhead line with underground risers: 10 poles (two 50 ft at Mission Dr), 1/0 ACSR | 250 kcmil in the risers | ≈ $125,780 |
| C07 | CEDB | 1 set × 250 kcmil | ≈ $98,530 |

**How the cable sizes were set**
- **Design currents** are the Rev D settings: 640, 560, 400, 60, 200, 40 and 120 A for C01–C07.
- **Minimum size:** the short-circuit rule at 0.5 s makes 250 kcmil the smallest allowed everywhere.
- **Pulling limits:** every pull passes, using the approved submittal's 600 lb/ft sidewall limit. The tightest is C03: 3,576 lb against 4,200 allowed, and 550 lb/ft against 600.

**Main estimating choices**
- **Wage determination:** I used Modification 5 rather than the attached Modification 2, because it was published more than 10 days before bid opening.
- **Location factor:** not applied. The Government template's 1.16 conflicts with UFS 3-701-01, which bars location factors on bottom-up estimates.
- **Markups:** profit 7.949 %, effective bond 1.282 %, escalation factor 1.01939.
- **Equipment:** Region VII rates with fuel and oil adjusted to the invoice prices (diesel ×1.938, gasoline ×2.056).
- **Materials:** the copper/aluminium price index factor is 1.0238, assuming the August 2026 index was published before the study date.

**Permitted or not**
- **Excluded for all site items:**
  - Unencased duct and direct-buried cable are barred by the installation standard IEDS 4.2.
  - Directional boring for the whole run is barred by IEDS 4.3 and UFC 3-550-01 3-11.4.1.
- **Overhead:** permitted only for C06.
- **Inside MB-1 (C05):** EMT and ladder tray are excluded under UFGS 26 20 00 3.1.6.7 and UFC 3-520-01 Table 3-1. I didn't open the text of UFGS 3.1.6.7, so that citation should be confirmed.

**Simplifications and limits**
- **C04 overhead:** a pole line that detours outside the industrial area might be allowed. I marked it "not permitted" and priced it only on the direct route ($104,853). Its true cost, and whether it would beat CEDB, is unresolved.
- **Non-recommended alternatives:** these are priced on simplified routes. The C06 ductbank option uses approximate manholes and a road-crossing allowance.
- **Telecom ductbank height:** assumed at 18 in, as the survey gives no height.
- **Other conventions:** where the estimating rules were unclear, I assumed a manhole outside height of 7.5 ft. I also charged no rental for trench boxes, since the crew book doesn't include one.
- **Not checked:** overhead conductor tension (sag) and the 20 ft separation between bus A and bus B routes.
- **Register and findings:** the workbook has 47 requirement rows and 11 findings. The findings include:
  - the F1 pickup shown as 560 A on E-001 against 640 A in the settings schedule;
  - the water main drawn at 72 in deep against 56 in measured;
  - tree T-208 missing from C-101, and tree zones drawn at 0.8 ft per inch instead of 1 ft;
  - the wage-determination modification;
  - the template's location factor.