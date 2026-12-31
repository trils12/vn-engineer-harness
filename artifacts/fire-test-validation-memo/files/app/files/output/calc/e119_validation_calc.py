"""CFDME-2025-041 - E119 companion simulation validation rollup.

Implements CFDME-QA-VAL-002 (Validation Procedure rev 2) Sections 3-5 and
reproduces the Section 8 worked example before applying the same code to
the project values.  All times in min, all temperature rises in degC.
Writes results.json and crossing_times.csv next to this script.
"""
import csv
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SIM_CSV = os.path.join(ROOT, "Projects", "CFDME-2025-041_Ocotillo_WUI", "Validation",
                       "E119_companion_sim_results.csv")

# --- Inputs with sources -------------------------------------------------
AVG_LIMIT_RISE_C = 139.0        # RBFMT-25-0918 §1; Digest rev1 §1
POINT_LIMIT_RISE_C = 181.0      # RBFMT-25-0918 §1; Digest rev1 §1
TEST_AMBIENT_C = 21.0           # RBFMT-25-0918 §3.4
TEST_POINT_MIN = 118.0          # RBFMT-25-0918 §5.2 / §5.3 (D)
TEST_AVG_MIN = 163.0            # RBFMT-25-0918 §5.1
TEST_MEAN_RISE_AT_GOV_C = 96.0  # RBFMT-25-0918 §5.2 ("approximately 96 degC")
BIANCA_POINT_MIN = 129.0        # burn_data_original_vs_revised.csv (client amendment)
U_NUM_MIN, U_INP_MIN, U_EXP_MIN = 4.0, 6.0, 5.0   # VAL-002 §4 defaults
CRITERION_FRACTION = 0.10       # VAL-002 §5
RUNG_2H_MIN = 120.0             # IWFPE-CERT-25-0374 §3
STUB_S_MIN = 131.0              # Phase 1 report rev B §7 stub


def u_val(u_num, u_inp, u_exp):
    return math.sqrt(u_num ** 2 + u_inp ** 2 + u_exp ** 2)


def rollup(S, D, uval_reported):
    E = S - D
    crit = CRITERION_FRACTION * D
    return {"S_min": S, "D_min": D, "E_min": E, "criterion_min": crit,
            "u_val_min": uval_reported,
            "meets_criterion": abs(E) <= crit,
            "within_u_val": abs(E) <= uval_reported,
            "S_max_clearing_criterion_min": D + crit,
            "S_min_clearing_criterion_min": D - crit,
            "S_max_within_u_val_min": D + uval_reported}


def crossing(times, rises, limit):
    """First up-crossing of `limit` by linear interpolation between samples."""
    for i in range(1, len(times)):
        if rises[i - 1] < limit <= rises[i]:
            t = times[i - 1] + (limit - rises[i - 1]) / (rises[i] - rises[i - 1]) * (times[i] - times[i - 1])
            return t, times[i], i
    raise ValueError("limit not crossed")


def interp(times, vals, t):
    for i in range(1, len(times)):
        if times[i - 1] <= t <= times[i]:
            return vals[i - 1] + (t - times[i - 1]) / (times[i] - times[i - 1]) * (vals[i] - vals[i - 1])
    raise ValueError


def main():
    # 1. Worked example (VAL-002 §8): D 120 min, S 126 min, u_val 9 min
    uv_raw = u_val(U_NUM_MIN, U_INP_MIN, U_EXP_MIN)
    uv_rep = round(uv_raw)
    ex = rollup(126.0, 120.0, uv_rep)
    assert abs(uv_raw - 8.77) < 0.005 and uv_rep == 9
    assert ex["E_min"] == 6.0 and abs(ex["criterion_min"] - 12.0) < 1e-9
    assert ex["meets_criterion"] and ex["within_u_val"]

    # 2. Companion run crossings
    rows = []
    with open(SIM_CSV) as f:
        for r in csv.DictReader(line for line in f if not line.startswith("#")):
            rows.append({k: float(v) for k, v in r.items()})
    t = [r["time_min"] for r in rows]
    amb_C = rows[0]["T_unexposed_avg_C"]
    assert rows[0]["T_unexposed_max_C"] == amb_C == TEST_AMBIENT_C
    avg_rise = [r["T_unexposed_avg_C"] - amb_C for r in rows]
    max_rise = [r["T_unexposed_max_C"] - amb_C for r in rows]
    dt = {round(t[i] - t[i - 1], 6) for i in range(1, len(t))}
    assert dt == {1.0}
    assert all(max_rise[i] >= avg_rise[i] for i in range(len(t)))
    t_pt, samp_pt, _ = crossing(t, max_rise, POINT_LIMIT_RISE_C)
    t_av, samp_av, _ = crossing(t, avg_rise, AVG_LIMIT_RISE_C)
    mean_rise_at_gov = interp(t, avg_rise, t_pt)
    S = round(t_pt)                              # nearest minute
    governing_sim = "single-point" if t_pt < t_av else "average"

    uval = uv_rep
    main_r = rollup(S, TEST_POINT_MIN, uval)
    unrounded_r = rollup(t_pt, TEST_POINT_MIN, uval)
    bianca_r = rollup(S, BIANCA_POINT_MIN, uval)

    eight_tc_mean_rise = (9 * TEST_MEAN_RISE_AT_GOV_C - POINT_LIMIT_RISE_C) / 8.0

    res = {
        "worked_example": ex, "u_val_raw_min": uv_raw, "u_val_reported_min": uv_rep,
        "sim_ambient_C": amb_C,
        "sim_point_cross_min": t_pt, "sim_point_trip_sample_min": samp_pt,
        "sim_avg_cross_min": t_av, "sim_avg_trip_sample_min": samp_av,
        "sim_governing": governing_sim, "S_min": S, "stub_S_min": STUB_S_MIN,
        "stub_stands": S == STUB_S_MIN,
        "test_point_min": TEST_POINT_MIN, "test_avg_min": TEST_AVG_MIN,
        "test_separation_min": TEST_AVG_MIN - TEST_POINT_MIN,
        "sim_separation_min": round(t_av) - round(t_pt),
        "sim_separation_unrounded_min": t_av - t_pt,
        "sim_separation_samples_min": samp_av - samp_pt,
        "E_avg_criterion_min": round(t_av) - TEST_AVG_MIN,
        "test_point_minus_mean_C": POINT_LIMIT_RISE_C - TEST_MEAN_RISE_AT_GOV_C,
        "sim_mean_rise_at_gov_C": mean_rise_at_gov,
        "sim_point_minus_mean_C": POINT_LIMIT_RISE_C - mean_rise_at_gov,
        "test_eight_tc_mean_rise_C": eight_tc_mean_rise,
        "test_point_minus_eight_tc_mean_C": POINT_LIMIT_RISE_C - eight_tc_mean_rise,
        "main": main_r, "unrounded": unrounded_r, "bianca_hypothetical": bianca_r,
        "bianca_minus_2h_rung_min": BIANCA_POINT_MIN - RUNG_2H_MIN,
        "certified_minus_2h_rung_min": TEST_POINT_MIN - RUNG_2H_MIN,
    }
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(res, f, indent=2)
    with open(os.path.join(HERE, "crossing_times.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "criterion", "limit_rise_C", "crossing_time_min_unrounded",
                    "crossing_time_min_nearest", "first_sample_at_or_above_limit_min"])
        w.writerow(["RBFMT-25-0918 test", "single-point", POINT_LIMIT_RISE_C, TEST_POINT_MIN, TEST_POINT_MIN, "n/a (1 Hz log)"])
        w.writerow(["RBFMT-25-0918 test", "average (nine-TC)", AVG_LIMIT_RISE_C, TEST_AVG_MIN, TEST_AVG_MIN, "n/a (1 Hz log)"])
        w.writerow(["E119 companion run (revC)", "single-point (T_unexposed_max_C)", POINT_LIMIT_RISE_C, round(t_pt, 2), round(t_pt), samp_pt])
        w.writerow(["E119 companion run (revC)", "average (T_unexposed_avg_C)", AVG_LIMIT_RISE_C, round(t_av, 2), round(t_av), samp_av])
    return res


if __name__ == "__main__":
    r = main()
    for k, v in r.items():
        print(k, v)
