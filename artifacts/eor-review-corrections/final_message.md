I've prepared the correction issue for both bid packages. BP-2 goes out as Amendment 0003 at a cost of $54,439.67. BP-3 is corrected before it is advertised, at $46,053.17. Neither package needs the solicitation period extended. All seven files are in `output/submission.zip`. A separate check script confirms that the costs, sheet sets, file sizes, index order, schedule, title-block defects and revision-block rows all agree with the drawings and rate schedule, and that no standard text is quoted and every cited clause exists.

**Decisions**

| | BP-2 Central Utility Plant | BP-3 Data Hall 210 |
|---|---|---|
| How issued | Amendment 0003 to N40085-26-R-2041. It is already advertised, so this is the only lawful option; two amendments have been issued already. | Corrections made before advertisement: no change number and no continuation sheet. Advertisement stays on 9 Nov 2026. |
| Deadline | 13 Sep 2026: bid opening (28 Sep) less the 15-day backcheck allowance in ER 415-1-11 | 10 Oct 2026: advertisement (9 Nov) less the 30-day backcheck lead in ER 415-1-11 |
| Production | 16 sheets, 14 days from 31 Aug, finishing 13 Sep; no delay | 17 sheets, 12 days, finishing 11 Sep; no delay |
| Delivered files | `74213Amend0003dwg1of3.pdf` to `3of3` (35.2, 38.3 and 46.0 MB) | `74213dwg1of2.pdf` and `2of2` (47.4 and 43.8 MB) |
| Added sheets | S-201A and M-502A (letter suffix, because the set is already out for bid) | A-402 and M-502 (normal numbers, assigned before advertisement) |

For BP-3, the date in the earlier schedule export (12 Oct 2026) conflicts with the Contracting Officer's memo (9 Nov 2026); the memo controls.

Holding BP-3 for correction beats issuing it as an amendment. An amendment would add revision marks on 15 sheets ($3,600), overflow work on full revision blocks and a continuation sheet, with no schedule benefit. It would also risk moving the 12 November bid opening.

**Cost breakdown (USD)**

| Item | BP-2 | BP-3 |
|---|---|---|
| File setup | 14,400 (3 files) | 9,600 (2 files) |
| Sheet re-issue and markup incorporation | 19,719.67 | 21,253.17 |
| Added sheets | 12,800 | 12,800 |
| Revision marks | 3,360 | 0 |
| Full revision blocks | 1,760 | 0 |
| Non-concurrence | 2,400 | 2,400 |
| Extension | 0 | 0 |
| **Total** | **54,439.67** | **46,053.17** |

**Review comments**
- **Cannot direct a change (10 comments):**
  - author not on the reviewer roster: EOR-2-017 and EOR-3-022;
  - markup has no timestamp: EOR-2-019 and EOR-3-020;
  - markup drawn on a superseded print: EOR-2-021 and EOR-3-012;
  - author not registered in the discipline of the marked sheet: EOR-2-015, EOR-3-016, EOR-3-018 and EOR-2-027.
- **Already closed:** EOR-2-033 and EOR-3-036 were closed as elevated in the 60% review and stay closed.
- **Incorporated:** every comment based on criteria.
- **Preference comments:** six are incorporated because that is cheaper than the $2,400 non-concurrence. Two (EOR-2-011, EOR-3-030) are answered with a documented non-concurrence, because incorporating them would add sheets and another file.
- **Knock-on re-issues:** sheets that refer to a changed view are re-issued, following each reference through to the end. The drawing index sheet (GI-001) is re-issued in both packages because sheets are added.

**Revision graphics and title blocks**
- **Layers:** revision clouds go on G-ANNO-REVC and revision marks on G-ANNO-REVS. FC 1-300-09N paragraph 12-3.3.4 sets the order of precedence. The Z-ANNO layers in that criteria document apply only to record drawings, so the A/E/C CAD Standard 6.2 governs this issue.
- **Full revision blocks:** six BP-2 sheets already have all eight rows filled (C-101, S-101, S-102, S-502, M-101, M-501). Option 2, continuing above row 8, is applied across the whole set. It costs $1,760 against $3,120 for Option 1, because only S-502 and M-501 have three or more drawing blocks.
- **Title-block defects on re-issued sheets (to fix before signing):**
  - BP-2 S-301: the checker is also the drafter.
  - BP-2 E-501: mechanical seal on an electrical sheet.
  - BP-3 A-501: the checker is also the designer.
  - BP-3 M-101: electrical seal on a mechanical sheet.

**Points to confirm**
- **BP-2 finish date:** BP-2 finishes exactly on its 13 Sep deadline, counting 31 Aug as production day 1. If the finish is counted as start plus 14 days instead, BP-2 is one day late and costs $2,740 more. No cheaper plan shortens it: three files is the minimum for 119.5 MB, and 16 sheets already fit in four production days.
- **Review window source:** I took the 30- and 15-day windows from ER 415-1-11 because its backcheck rule answers the Contracting Officer's question directly. However, the memo formally adopts only ER 1165-2-217 and ERDC/ITL SR-21-6 for the review process.
- **Registration as a ground:** the four registration-based void calls assume FAR 52.236-25 and the FC registration rule apply to reviewers. If they don't, those four comments need a decision on their merits.
- **Added-sheet numbers:** S-201A and M-502A follow the added-sheet rule for sheets added after advertisement (A/E/C CAD Standard, section 2.4.4.1). If plain next numbers are wanted instead (S-202, M-503), they would need to change.

Files are in `/filesystem/dc_structural__eor_revision__blind/output/submission.zip`:
- `disposition_register.csv`
- `sheet_index.csv`
- `revision_log.csv`
- `issue_plan.csv`
- `continuation_sheet.md`
- `constraint_register.xlsx` (66 rows)
- `design_basis.md`