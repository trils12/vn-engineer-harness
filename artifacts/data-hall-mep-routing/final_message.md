I've built the coordinated model of Data Hall 1. The three overhead services have no hard clashes, every rack row is served, chilled water reaches all 22 CRAHs, and the file passes IFC4 schema validation with express rules. An independent acceptance check on the delivered files passes all 94 of its items. It is my own check, not the scoring grader, and three points it cannot settle are listed at the end.

**The room and its fit-out**
- **Racks:** 128 cabinets (rows A–F: 22, 23, 18, 23, 22 and 20), each placed on its tiles and turned about its centre to face north or south as scheduled.
- **Row positions:** the schedules only line up one way: every row starts at x = 1800 and the cross aisle's east edge is at x = 11400 for all rows. That reproduces every last-tile address in the cabinet schedule. The row ends are A 19200, B 19800, C 19400, D 19800, E 19200 and F 20200.
- **Cooling and power:** 22 CRAHs (4 perimeter units along the south wall, 18 in-row) and 6 PDUs. Each PDU sits 1800 east of its row's end, front flush with the row; this agrees with the 4238 dimension on A-101 and with every PDU tile address.
- **Structure and floor:** 6 columns, 600 × 600, running from floor (±0) to soffit (+3600), and the 35 mm access floor.
- **Containment:** two contained cold aisles, each with roofs 1400 wide by 55.5 thick at +2000 and 4 end doors.
- **Sprinklers:** 79 heads. 63 are on the ceiling at deflector +3574.6, including the two moved clear of the columns, and 16 are under the containment roofs at +1890.

**Service routing**

| Service | Height (to centre) | Length | Share of each row served | Distance from marked entry |
|---|---|---|---|---|
| Cable tray 683 × 127 | +2688.5 | 65.8 m | 90–100 % | 390 mm |
| Busway 128 × 147 | +2698.5 | 73.0 m | 91–100 % | 390 mm |
| Chilled water, DN100 insulated (outer diameter 168.3) | +2900 | 93.8 m | 91–100 % | 0 |

- **Layout:** each service runs at a single height, and one run between each pair of rows (A/B, C/D, E/F) serves both rows. Each row is between 1100 and 1890 mm from every service, within the 2500 allowed.
- **Chilled water:** runs at y = 1900 (row A plus the four perimeter CRAHs, about 1450 mm from each), 7200 (B/C), 12600 (D/E) and 15800 (F). No pipe passes over a PDU; the closest is 417 mm from PDU-01.
- **Clearances:**
  - Lowest service bottom: 2625, against the 2600 minimum.
  - Highest service top: 2984, against the 3114.6 limit under the sprinkler heads.
  - Tray to busway: 374.5 mm at the closest point, against 300 required.
- **Pipe size:** I modelled the pipe at the 168.3 outer diameter from M-101 rather than 114.3 + 2 × 25.4 = 165.1. It still clears the tray and busway if a reviewer adds the 25.4 insulation again.

The script runs in about 2 seconds and produces an identical file every time.

**Risks to know about**
1. **Entry point:** the tray and busway meet the west wall 390 mm either side of the entry marked at y = 9900. They cannot both meet it exactly: stacking them there would break either the 300 mm separation or the clear zone below the sprinkler heads. If the scoring allows less than 390 mm, the connectivity check fails and the score is 0.
2. **Element types and property sets:** the required typing table and `Pset_DCM_*` names were not among the inputs. Only the rack type is stated in the brief; the rest follow standard IFC usage and are my best guess.
3. **Positions measured off the drawings:** the two moved sprinkler heads (16440, 16500) and (25500, 16460), the containment extents (x 1800–10200 and 11400–19800) and the in-aisle head positions were read from the drawings to about ±40 mm. No supports or hangers are modelled; they were optional.

**Files**
- `output/solution.py` (build script)
- `output/model.ifc`
- `output/reconciliation.json` (drawing notes and how each was applied)
- `/tmp/requirements.csv` (61 requirements, each with its source)
- `/tmp/acceptance_check.py`