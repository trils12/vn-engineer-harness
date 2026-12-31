I've written `output/submission.zip` with the five files at the top level. It specifies every one of the 32 circuits, and the conductor package costs **$156,912.60 installed** at the project's unit prices: $104,505.48 material and $52,407.12 labour. I rechecked the delivered files against the source documents with a separate script and nothing failed. The checks covered ampacity, voltage drop, terminal limits, conduit and tray fill, the duct-bank heating, lengths, grounding conductors, the cost total and agreement between the files.

**Files**
- `wire_schedule.csv`: 32 circuits, with the 27 columns exactly as specified.
- `E-621_wire_schedule.dxf`: the contract sheet. The title block names P-4210 and E-621, there is one text line per circuit in the same column order, and an abbreviation list is included.
- `calc_book.xlsx`:
  - `front_sheet`: 38 parameters, each with its source document and clause.
  - `duct_assignment`: the duct for each parallel set.
  - `cost_ledger`: material and labour on every line, the 6% campus discount as its own line, and a Total row.
- `design_basis.md`: the JSON block, then the narrative. It ends with a table of every discrepancy in the record, showing both values and their sources.
- `constraint_register.xlsx`: 117 requirements, one per row. The rows that cite superseded or non-governing documents say so.

**Design basis**
- **Codes of record:** NFPA 70 (2023) and the IBC (2024), adopted through UFC 1-200-01 (Change 4). The design also follows UFC 3-501-01, UFC 3-520-01 and the installation standard EDS-26 Rev 4. Where two documents set different limits, the most restrictive governs.
- **Documents not used:**
  - EDS-26 Rev 2 is superseded.
  - One-line Rev A is superseded; its device ratings and loads differ from Rev C, for example SE-1 at 1200 A versus 1600 A.
  - The Meridian datasheet is not the basis of design.
- **Environment, all derived from the station climate record and the site reports:**
  - Outdoor design dry-bulb is 42 °C and the roof is 46 °C, which agrees with the mechanical memo.
  - Earth ambient is 27.45 °C (annual mean 24.45 °C plus 3 K).
  - Ground resistivity is 0.60 K·m/W for the thermal backfill. I rejected the native soil value of 0.95 because both duct banks are surrounded by backfill. The concrete is 0.55.
- **Voltage drop:** the count starts at the T-1 secondary lugs. Feeders are held to 3% cumulative, each branch circuit to 3%, and 5% total at the load. The count carries through the 208 V transformers without restarting, so all 18 branch circuits inherit the drop spent upstream of their panel. Each limit is met with 0.05 percentage points to spare.
- **15% spare capacity:** added to the four distribution feeders. EDS-26 requires it and is stricter than the UFC 3-520-01 note against it.

**Key results**
- **Service entrance (SE-1):** sized for the 2000 A main bus rather than the 1600 A breaker. It is 6 sets of 500 kcmil copper in ducts D2–D4 and D6–D8 of the first duct bank, with a 4/0 copper ground in each duct.
  - Each set carries 358 A once heating from the neighbouring ducts is included, against 333 A needed.
  - Aluminium cannot carry the load once that heating is counted.
  - Its voltage drop is 1.04%, calculated at the 1600 A breaker rating; EDS-26 accepts either the breaker rating or the bus rating.
- **Duct banks:**
  - Ten of the twelve ducts in the service duct bank were available; D11 and D12 are reserved. The ATS feeder (F-10) is 2 sets of 350 kcmil copper in D1 and D9.
  - The worst temperature rise from neighbouring ducts is 29.3 K.
  - The DP-3 feeder (F-05) is 3 sets of 600 kcmil aluminium in E1–E3. Voltage drop over its 716 ft run sets its size, so its ground is increased in proportion to 250 kcmil.
- **Voltage drop at each panel:** 2.73% at LP-1, 2.31% at MCC-1, 2.58% at DP-3 and 2.55% at the transfer switch. The fire pump sees 1.34% running and 2.71% at locked rotor, against limits of 5% and 15%.
- **Size standardisation:** five sizes larger than #1 are used: 4/0, 350, 400, 500 and 600 kcmil. I chose this set as the cheapest compliant combination after testing every possible five-size set.
- **Roof cable tray:** 18 current-carrying conductors, and the cables total 12.2 in of width against a 16.2 in limit.
- **Cost:** 41,136 ft of conductor is installed, above the 38,000 ft threshold, so the 6% campus discount applies.

**Judgement calls a reviewer could read differently**
- **Spare capacity:** if a reviewer does not apply the 15%, their design currents for F-01, F-02, F-05 and F-10 will be lower than the ones I declared. The conductors still carry the lower currents.
- **SE-1 design current:** I used 2000 A under the main-bus rule (EDS-26 2.2). If 125% of the 1732 A connected load (2165 A) were required instead, SE-1 would be about 1% short.
- **Ground conductor diameters:** none are published for THHN, so I used the XHHW-2 diameters in the fill checks. This slightly overstates fill.
- **Tight ampacity margins:** these rest on exact published table values but have little or no spare. B-15 has none (65 A needed, 65 A available) and F-07 has 1.1%.