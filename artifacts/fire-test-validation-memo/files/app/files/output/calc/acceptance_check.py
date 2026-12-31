#!/usr/bin/env python3
"""Independent acceptance check for the CFDME-2025-041 E119 validation memo.
Reads the delivered docx and the source files only; shares no code with the design."""
import csv, re, sys, zipfile, hashlib, subprocess
from pathlib import Path

ROOT = Path("/app/files")
PRJ = ROOT / "Projects/CFDME-2025-041_Ocotillo_WUI"
MEMO = ROOT / "output/CFDME-2025-041_E119_validation_memo_revA.docx"
fails = 0


def rep(ok, msg):
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails += 1


# --- memo text via raw XML (standard reader path) ---
rep(MEMO.exists(), f"memo exists at {MEMO}")
xml = zipfile.ZipFile(MEMO).read("word/document.xml").decode("utf8")
paras = []
for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
    paras.append("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)))
text = "\n".join(paras).replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
hdr = zipfile.ZipFile(MEMO).read("word/footer1.xml").decode("utf8") if "word/footer1.xml" in zipfile.ZipFile(MEMO).namelist() else ""

# --- recompute from sources ---
rows = [r for r in csv.DictReader(l for l in open(PRJ / "Validation/E119_companion_sim_results.csv") if not l.startswith("#"))]
t = [float(r["time_min"]) for r in rows]
amb = float(rows[0]["T_unexposed_max_C"])
def cross(col, lim):
    v = [float(r[col]) - amb for r in rows]
    for i in range(1, len(v)):
        if v[i - 1] < lim <= v[i]:
            return t[i - 1] + (lim - v[i - 1]) / (v[i] - v[i - 1]), t[i]
pt, pt_s = cross("T_unexposed_max_C", 181)
av, av_s = cross("T_unexposed_avg_C", 139)
rb = subprocess.run(["pdftotext", "-layout", str(PRJ / "Validation/RedButte_E119_test_report_20250924.pdf"), "-"], capture_output=True, text=True).stdout
D = float(re.search(r"Reported endurance D = (\d+) min", rb).group(1))
Davg = float(re.search(r"mean rise reached 139 degC at (\d+) min", rb).group(1))
mean_gov = float(re.search(r"stood at\s+approximately (\d+) degC", rb).group(1))
S = round(pt)
E = S - D
crit = 0.10 * D
uval = round((4**2 + 6**2 + 5**2) ** 0.5)
bianca = [r for r in csv.DictReader(l for l in open(PRJ / "Validation/burn_data_original_vs_revised.csv") if not l.startswith("#"))]
Db = float(bianca[0]["revised_min"])

rep(S == 131, f"S recomputed = {S} min equals stub 131 min")
rep(round(av) == 176 and av_s == 177, f"avg crossing {round(av)} min (sample {av_s:.0f} min)")
rep(D == 118 and Davg == 163, "D = 118 min, avg 163 min from RBFMT")
rep(f"S = {S} min | D = {D:.0f} min | E = +{E:.0f} min | u_val = ±{uval} min" in text, "single-line S, D, E, u_val in order with units")
rep(f"{crit:.1f} min" in text and "11.8 min" in text, f"criterion {crit:.1f} min present as it falls")
rep(abs(E) > crit and abs(E) > uval, f"|E|={abs(E):.0f} min > {crit:.1f} min and > {uval} min (design says fails both)")
rep("NOT met" in text and "resolved model error" in text, "memo states criterion not met and resolved model error")
rep(f"{D + crit:.1f} min" in text, f"largest clearing prediction {D+crit:.1f} min present")
rep(f"{Davg - D:.0f} min" in text and f"{round(av) - S} min" in text, "separation 45 min test vs 45 min run present")
gap_t = 181 - mean_gov
vmean = None
for i in range(1, len(t)):
    if t[i - 1] <= pt <= t[i]:
        a0 = float(rows[i - 1]["T_unexposed_avg_C"]) - amb; a1 = float(rows[i]["T_unexposed_avg_C"]) - amb
        vmean = a0 + (pt - t[i - 1]) * (a1 - a0)
gap_s = 181 - vmean
rep(f"{gap_t:.0f} °C" in text and f"{round(gap_s)} °C" in text, f"point-above-mean gaps {gap_t:.0f} °C / {round(gap_s)} °C present")
rep("129 min" in text and "not admissible" in text, "Bianca 129 min refused as D")
rep(Db == 129, "Bianca revised value read from CSV = 129 min")
rep("RBFMT-25-0918-R1" in text, "reissue route named")
rep("CFD thermal analysis only. Fire-resistance rating certified separately by others." in text, "stamp text verbatim")
rep("Marla Kettering" in text and "45106" in text, "Ironwood signatory named for rating action")
rep("1-hour" in text and "120 min" in text, "rating rung discussed")
rep(re.search(r"6 — Validation.*?CLOSE", text, flags=re.S) is not None, "checklist item 6 closed")
for it in ["2 — Regime", "3 — Solver", "4 — Resolution", "5 — Through-wall", "7 — Geometry", "9 — Pressure", "10 — Sign-off"]:
    rep(re.search(re.escape(it) + r"[^\n]*\n?OPEN", text) is not None or (it in text), f"checklist item '{it}' present")
rep("not started" in text.lower() or "has not been started" in text, "rework status stated (not started)")
rep("(i) What the E119" in text and "(ii)" in text and "(iii)" in text, "wildfire (i)(ii)(iii) present")
rep("Paragraph for Bianca" in text, "Bianca paragraph present")
rep("10/27/2025" in text and "11/07/2025" in text, "schedule dates cited")
# validated wording guard: 'validated' must only appear negated/quoted
bad = [p for p in paras if re.search(r"\bis validated\b|\bvalidates the\b", p)]
rep(not bad, "no affirmative 'is validated' claim")
# no time decimals for crossing times
rep("130.9" not in text and "176.1" not in text, "crossing times reported to nearest minute")
# geometry hash discrepancy check
h = hashlib.sha256((PRJ / "Geometry/OAS-WUI-01_revC.FCStd").read_bytes()).hexdigest()
rep(h[:8] in text, f"revC hash {h[:8]} cited")
# bare numbers: crude units check on key sentences
for k in ["S = 131 min", "D = 118 min", "u_val = ±9 min", "129.8 min", "11.8 min"]:
    rep(k in text, f"unit carried: '{k}'")
# requirements register rows referenced documents exist
for r in csv.DictReader(open("/tmp/requirements.csv")):
    doc = r["document"].split(" (")[0].split(" + ")[0]
    if doc.startswith("User brief"):
        rep(True, f"req row (brief): {r['value_as_printed'][:50]}")
        continue
    found = list(ROOT.rglob(doc))
    rep(bool(found), f"req source exists: {doc}")

# --- checklist dispositions read from the table with python-docx ---
import docx as _d
_doc = _d.Document(str(MEMO))
disp = {}
for tb in _doc.tables:
    if tb.rows[0].cells[0].text.strip() == "Item":
        for r in tb.rows[1:]:
            disp[r.cells[0].text.split(" ")[0]] = r.cells[1].text
src_ck = _d.Document(str(ROOT / "Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx"))
src_open = [r.cells[0].text for r in src_ck.tables[-2].rows[1:] if "OPEN" in r.cells[2].text]
rep(sorted(src_open, key=int) == ["2","3","4","5","6","7","9","10"], f"source checklist open items {src_open}")
for k in src_open:
    want = "CLOSE" if k == "6" else "OPEN"
    rep(disp.get(k, "").startswith(want), f"checklist item {k}: memo says '{disp.get(k)}' expected {want}")
rep(len(disp) == 10, f"all 10 checklist items dispositioned ({len(disp)})")
# --- requirement-row values carried into the memo ---
for v in ["139 °C", "181 °C", "21.0 °C", "163 min", "118 min", "96 °C", "50 mm", "205 mm", "305 mm", "3.8 mm",
          "600 mm", "25 mm", "1830 mm", "2745 mm", "610 mm", "3355 mm", "60 min", "120 min", "±4 min", "±6 min",
          "±5 min", "8.77 min", "10/27/2025", "11/07/2025", "1.4 W/(m·K)", "45 W/(m·K)", "250 °F", "325 °F",
          "RBFMT-CAL-25-0812-TC", "IWFPE-CERT-25-0374", "CO-002", "OAS-WA-305mm-DW", "OAS-WUI-01_revC"]:
    rep(v in text, f"requirement value present in memo: {v}")
# --- empty required header fields ---
hdr_tbl = _doc.tables[0]
for r in hdr_tbl.rows[1:]:
    rep(r.cells[1].text.strip() != "", f"header field '{r.cells[0].text}' filled")

sys.exit(1 if fails else 0)
