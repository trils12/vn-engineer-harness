The frame extension method package is ready to issue at `output/submission.zip`. The programme finishes on day 198, 52 days inside the day-250 completion date, and every stage meets the TWP-09 rev C limits. A separate check of the packaged files against the source documents passes every item (201 of 201).

**Which documents govern**
- **TWP-09 revision C governs, not revision B.** None of revision B's values are used. Where they differ, revision C's are:

| Item | Rev B (superseded) | Rev C (applied) |
|---|---|---|
| Completion | day 310 | day 250 |
| Yard shoring / scaffold face | 4,500 sf / 160 ft | 3,600 sf / 120 ft |
| Gangs | 10 | 8 |
| Crane hours per shift | 12 | 10 |
| Reshore centres | 10 ft | 8 ft |
| Full-strength age | 21 days | 28 days |
| Striking without reshoring | allowed | not allowed |

- **The issued activity list governs, not revision A of the baseline programme.** Revision A has shoring at 4 days instead of 2, and lacks the 28 links where a scaffold starts only after the scaffold of the lift below is struck. All 308 issued links are programmed, and the precedence index holds the same 308.
- **The facade replacement method statement (MS-14)** is a different scope and is not used.
- **Two places where TWP-09 paraphrases a federal rule** are recorded, and the stricter reading is applied in both:
  - Rest platforms every 35 ft are provided on every scaffold over 35 ft. The federal rule only requires them for hook-on and attachable ladders.
  - Material is stored at least 6 ft from floor openings and 10 ft from slab edges. TWP-09 mentions only the 6 ft.

**Striking and reshoring**
- Slabs are struck at the mix's early-strike age, counted one day late from the end of the pour: 7 days for the pumped mix (bands A–D) and 4 days for the high-early mix (bands E–G).
- RS-16 reshores at 8 ft centres go in as the shores come out and stay until 28 days after the pour.
- Holding the original shoring for 28 days was rejected because the yard stock could not then meet the completion date.

**Programme**
- Each zone builds its three lifts in turn, one lift at a time.
- On the busiest days:

| Resource | Peak | Limit |
|---|---|---|
| Crane | 9.47 h | 10 h |
| Gangs | 7 | 8 |
| Yard shoring | 3,595 sf | 3,600 sf |
| Scaffold face | 105 ft | 120 ft |
| Laydown | 16 units | 16 units |
| Stair-core zones shored at once | 1 | 1 |

- Yard shoring, laydown and the stair-core limit run at or very near capacity; the yard shoring stock is what sets when each lift can start.

**Temporary works**
- **Shoring:** SP-16 posts on a 3.5 ft grid, carrying 4,564–4,871 lb per post against a 6,000 lb rating (at least 19% spare). The posts reach the required 13.83 ft with 16 ft available.
- **Scaffold duty:**
  - Heavy (1,750 lb per bay) in bands E–G, on SF-5 frames with 5 planks per bay.
  - Medium (1,000 lb per bay) over the occupied ground floor at L2, bands A–C.
  - Light (750 lb per bay) elsewhere, on SF-3 frames with 3 planks per bay.
- **Scaffold details:**
  - A working platform at the slab edge, plus a rest platform on every scaffold over 35 ft (L3 and L4).
  - Guardrails 42 in high; platforms 12 in from the face of the work; stair-tower access.
  - Ties per the federal 4:1 rule; mud sills keep bearing below 50% of the 2,000 psf limit.
- **Lateral stability:** XB-1 cross-bracing in every zone-lift. The 2%-of-vertical-load case governs everywhere, and capacity is at least 1.05 times demand.
- **Crane:** each zone works from its nearest standing position, with at least 17% spare capacity on the heaviest pick.
- **Overhead line:** the 34.5 kV line is covered by the federal rule's Option 3. The minimum approach distance is 10 ft, and each zone is fenced off at its working radius plus 5 ft, never beyond 145 ft.

**Price and margins**
- Average price is about 992 units per zone-lift: about 616 for temporary works, the rest the daily programme cost to its finish day.
- Two choices could be read differently by the reviewer:
  - **Rest platforms:** fitting them on every scaffold over 35 ft costs about 25 units per L3/L4 zone-lift, kept as insurance against the stricter reading.
  - **Shore post count:** posts are the zone area divided by the grid square, rounded up. A count of grid lines across each zone would need more posts.
- Other margins are kept at about 5% or more: posts at no more than 95% of rating, bracing and crane at least 1.05 times demand, and crane loading planned to 9.5 of the 10 shift hours.

**Constraint register:** 119 rows covering TWP-09 rev C, the five federal rules it adopts and every catalogue, site, model and programme file used. Nothing superseded or out of scope is cited.

**Attribution:** the building geometry is derived from the LivingBIM Dataset, DOI 10.5281/zenodo.17934615, licensed CC BY 4.0. This is stated in the method note and in `temporary_works.json`.

Files are in `output/`, all six packaged in `submission.zip`:
- `construction_sequence.csv`
- `stability_check.csv`
- `occupancy_report.csv`
- `temporary_works.json`
- `constraint_register.csv`
- `method_note.md`