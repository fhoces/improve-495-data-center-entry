"""End-to-end test of dc_treatment.py, dc_outcomes.py and table3.py on made-up files in the real layouts.

Called by run_tests.py, which writes the verdicts. Every made-up file starts with the line
"# MADE UP, FOR EXECUTION ONLY". Nothing estimated here is printed or kept.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "code"))
import dc_outcomes  # noqa: E402
import dc_treatment  # noqa: E402
import table3  # noqa: E402

HEADER = "# MADE UP, FOR EXECUTION ONLY\n"


def _write(df, path, sep=","):
    with open(path, "w") as fh:
        fh.write(HEADER)
        df.to_csv(fh, index=False, sep=sep)


def make_files(d, seed=11, n=300):
    rng = np.random.default_rng(seed)
    fips = [f"{(i // 100) + 10:02d}{(i % 100) * 2 + 1:03d}" for i in range(n)]
    x = rng.normal(size=n)
    wsh_all = rng.uniform(0.4, 0.95, n)  # white share: drives adoption and trend, and is a covariate
    z = (wsh_all - 0.675) / 0.16
    years = range(2010, 2015)
    quarters = [(y, q) for y in years for q in range(1, 5)]
    qc = {yq: yq[0] * 4 + yq[1] - 1 for yq in quarters}
    treated = rng.random(n) < 1 / (1 + np.exp(-(0.7 * z - 0.4)))
    first = {}
    fac = []
    plan = {}
    for i, f in enumerate(fips):
        if not treated[i]:
            if rng.random() < 0.1:  # a cancelled project in a control county: not counted
                fac.append((f"F{i}c", f, "2012-05-01", "Canceled", "Equinix", "5"))
            continue
        y, q = int(rng.integers(2011, 2014)), int(rng.integers(1, 5))
        date = f"{y}-{3 * q - 1:02d}-15"
        op = ["Vadata Inc (Amazon)", "Google LLC", "Equinix", "Digital Realty", "QTS"][int(rng.integers(0, 5))]
        fac.append((f"F{i}a", f, date, "Active", op, str(int(rng.integers(2, 60)))))
        clustered = rng.random() < 0.4
        if clustered:
            fac.append((f"F{i}b", f, f"{y + 2}-06-01", "Active", "CyrusOne", "20"))
        first[f] = qc[(y, q)]
        plan[f] = {"G": qc[(y, q)], "big_tech": int(op.startswith(("Vadata", "Google"))),
                   "clustered": int(clustered)}
    fac_df = pd.DataFrame(fac, columns=["facility_id", "county_fips", "activation_date", "status", "operator",
                                        "capacity_mw"])
    _write(fac_df, os.path.join(d, "facilities.csv"))
    planted = 0.05
    fe = rng.normal(8, 1, n) + 1.5 * (x > 0)
    nd_county = fips[3]
    for (y, q) in quarters:
        rows = []
        t = qc[(y, q)]
        for i, f in enumerate(fips):
            eff = planted if (f in first and t >= first[f]) else 0.0
            le = fe[i] + 0.01 * (t - qc[(2010, 1)]) * (1 + 0.5 * z[i]) + eff + rng.normal(scale=0.01)
            emp = np.exp(le)
            disc = "N" if (f == nd_county and (y, q) == (2012, 3)) else ""
            base = dict(area_fips=f, industry_code="10", size_code="0", year=y, qtr=q, disclosure_code=disc,
                        qtrly_estabs=int(emp / 12) + 1, month1_emplvl=emp, month2_emplvl=emp,
                        month3_emplvl=emp, total_qtrly_wages=emp * 12000 * np.exp(eff))
            rows.append({**base, "own_code": "5", "agglvl_code": "71"})
            rows.append({**base, "own_code": "1", "agglvl_code": "71", "month1_emplvl": 7})
            rows.append({**base, "own_code": "0", "agglvl_code": "70"})
        rows.append({**base, "area_fips": "10999", "own_code": "5", "agglvl_code": "71"})
        _write(pd.DataFrame(rows), os.path.join(d, f"qcew-{y}q{q}.csv"))
    saipe = pd.DataFrame([(f, y, 50000 * np.exp(0.1 * x[i]) * (1.01 ** (y - 2010)))
                          for i, f in enumerate(fips) for y in years], columns=["county_fips", "year", "value"])
    _write(saipe, os.path.join(d, "saipe.csv"))
    laus = pd.DataFrame([(f, y, m, 5 + rng.normal(scale=0.5)) for f in fips for y in years for m in range(1, 13)],
                        columns=["county_fips", "year", "month", "value"])
    _write(laus, os.path.join(d, "laus.csv"))
    permits = pd.DataFrame([(f, y, int(rng.integers(0, 400))) for f in fips for y in years],
                           columns=["county_fips", "year", "value"])
    _write(permits, os.path.join(d, "permits.csv"))
    cc = []
    for i, f in enumerate(fips):
        pops = rng.integers(500, 5000, 18)
        tot = int(pops.sum())
        male = int(tot * rng.uniform(0.47, 0.52))
        wsh = wsh_all[i]
        cc.append(dict(SUMLEV="050", STATE=f[:2], COUNTY=f[2:], YEAR=1, AGEGRP=0, TOT_POP=tot, TOT_MALE=male,
                       WA_MALE=int(male * wsh), WA_FEMALE=int((tot - male) * wsh)))
        for a, p in enumerate(pops, start=1):
            cc.append(dict(SUMLEV="050", STATE=f[:2], COUNTY=f[2:], YEAR=1, AGEGRP=a, TOT_POP=int(p), TOT_MALE=0,
                           WA_MALE=0, WA_FEMALE=0))
    _write(pd.DataFrame(cc), os.path.join(d, "ccest.csv"))
    gaz = pd.DataFrame({"USPS": "XX", "GEOID": fips, "ALAND": rng.integers(5e8, 5e9, n)})
    _write(gaz, os.path.join(d, "gaz.txt"), sep="\t")
    metro = pd.DataFrame({"county_fips": fips, "metro": (x > 0).astype(int)})
    _write(metro, os.path.join(d, "metro.csv"))
    return plan, planted, nd_county, fips


def run(scratch):
    d = os.path.join(scratch, "pipeline")
    os.makedirs(d)
    plan, planted, nd_county, fips = make_files(d)
    v = {}
    dc_treatment.main([os.path.join(d, "facilities.csv"), os.path.join(d, "treatment.csv"),
                       "--statuses", "active"])
    t = pd.read_csv(os.path.join(d, "treatment.csv"), dtype={"county_fips": str}).set_index("county_fips")
    v["treatment: one row per planted treated county, cancelled projects not counted"] = set(t.index) == set(plan)
    v["treatment: first activation quarter as planted"] = all(t.loc[f, "G"] == p["G"] for f, p in plan.items())
    v["treatment: Big Tech flag as planted (subsidiary names matched)"] = all(
        t.loc[f, "big_tech"] == p["big_tech"] for f, p in plan.items())
    v["treatment: clustered-entry flag as planted"] = all(
        t.loc[f, "clustered"] == p["clustered"] for f, p in plan.items())
    dc_outcomes.main(["--qcew", os.path.join(d, "qcew-*.csv"), "--saipe", os.path.join(d, "saipe.csv"),
                      "--laus", os.path.join(d, "laus.csv"), "--permits", os.path.join(d, "permits.csv"),
                      "--ccest", os.path.join(d, "ccest.csv"), "--gazetteer", os.path.join(d, "gaz.txt"),
                      "--year-code", "1", "--first", "2010Q1", "--last", "2014Q4",
                      "--out-panel", os.path.join(d, "panel.csv"),
                      "--out-covariates", os.path.join(d, "cov.csv")])
    panel = pd.read_csv(os.path.join(d, "panel.csv"), dtype={"county_fips": str})
    v["outcomes: only county private rows kept, unknown-county code dropped"] = (
        set(panel["county_fips"]) == set(fips) and len(panel) == len(fips) * 20)
    v["outcomes: not-disclosed cell becomes missing"] = int(
        panel.loc[panel["county_fips"] == nd_county, "log_employment"].isna().sum()) == 1
    v["outcomes: all six outcome columns built"] = all(c in panel.columns for _, c in table3.OUTCOMES)
    cov = pd.read_csv(os.path.join(d, "cov.csv"), dtype={"county_fips": str})
    v["covariates: six columns, no missing"] = (all(c in cov.columns for c in table3.COVARIATES)
                                                 and cov[list(table3.COVARIATES)].notna().all().all())
    out = os.path.join(d, "table3.csv")
    table3.main(["--panel", os.path.join(d, "panel.csv"), "--treatment", os.path.join(d, "treatment.csv"),
                 "--covariates", os.path.join(d, "cov.csv"), "--metro", os.path.join(d, "metro.csv"),
                 "--se", "analytic", "--splits", "--out", out])
    tab = pd.read_csv(out)
    v["table 3: six rows with finite estimates"] = len(tab) == 6 and bool(np.isfinite(tab["ATT"]).all())
    emp = tab[tab["Outcome"] == "Log Employment"].iloc[0]
    v["table 3: planted employment effect inside the 95 percent interval"] = bool(
        emp["CI lower"] <= planted <= emp["CI upper"])
    v["table 3: county with a not-disclosed quarter dropped by the balanced-panel rule"] = (
        "dropped, not in every period (balanced panel): 1" in emp["sample log"])
    sp = pd.read_csv(os.path.splitext(out)[0] + "-splits.csv")
    v["splits: Big Tech, metro, cohort and clustering run"] = set(sp["Split"]) == {
        "Big Tech", "Metro", "Entry Cohort", "Entry Clustering"}
    v["splits: treated counts of each pair add up to the baseline"] = all(
        sp[(sp["Split"] == s) & (sp["Outcome"] == "Log Employment")]["N treated"].sum() == emp["N treated"]
        for s in ["Big Tech", "Metro", "Entry Clustering"])
    table3.main(["--panel", os.path.join(d, "panel.csv"), "--treatment", os.path.join(d, "treatment.csv"),
                 "--covariates", os.path.join(d, "cov.csv"), "--se", "bootstrap",
                 "--out", os.path.join(d, "table3b.csv")])
    tb = pd.read_csv(os.path.join(d, "table3b.csv"))
    v["table 3 with bootstrap standard errors runs"] = len(tb) == 6 and bool(np.isfinite(tb["SE"]).all())
    # every other switch, once each: the scripts finish and the employment row is finite
    base3 = ["--panel", os.path.join(d, "panel.csv"), "--treatment", os.path.join(d, "treatment.csv"),
             "--covariates", os.path.join(d, "cov.csv"), "--metro", os.path.join(d, "metro.csv"), "--se", "analytic"]
    for name, extra in [("--common-sample", ["--common-sample"]), ("--no-covariates", ["--no-covariates"]),
                        ("--control notyet", ["--control", "notyet"]), ("--method reg", ["--method", "reg"]),
                        ("--method ipw", ["--method", "ipw"]),
                        ("--metro-controls same with --splits", ["--metro-controls", "same", "--splits"])]:
        o = os.path.join(d, "sw.csv")
        try:
            table3.main(base3 + extra + ["--out", o])
            r = pd.read_csv(o)
            ok = bool(np.isfinite(r.loc[r["Outcome"] == "Log Employment", "ATT"]).all())
            if "--splits" in extra:
                sp2 = pd.read_csv(os.path.splitext(o)[0] + "-splits.csv")
                ok = ok and "Metro" in set(sp2["Split"])
        except Exception:
            ok = False
        v[f"switch table3.py {name} runs"] = ok
    try:
        dc_treatment.main([os.path.join(d, "facilities.csv"), os.path.join(d, "t2.csv"), "--tie-rule", "largest"])
        ok = len(pd.read_csv(os.path.join(d, "t2.csv"))) == len(plan)
    except Exception:
        ok = False
    v["switch dc_treatment.py --tie-rule largest runs"] = ok
    for name, extra, col in [("--employment month3", ["--employment", "month3"], "log_employment"),
                             ("--permits-transform log", ["--permits-transform", "log"], "log_building_permits"),
                             ("--annual-rule interpolate", ["--annual-rule", "interpolate"], "log_median_hh_income")]:
        try:
            dc_outcomes.main(["--qcew", os.path.join(d, "qcew-*.csv"), "--saipe", os.path.join(d, "saipe.csv"),
                              "--permits", os.path.join(d, "permits.csv"), "--first", "2010Q1", "--last", "2014Q4",
                              "--out-panel", os.path.join(d, "p2.csv")] + extra)
            p2 = pd.read_csv(os.path.join(d, "p2.csv"), dtype={"county_fips": str})
            ok = len(p2) == len(fips) * 20 and p2[col].notna().mean() > 0.5
            if name.startswith("--annual-rule"):
                ok = ok and bool(p2[col].notna().all())
                t3 = table3.main(["--panel", os.path.join(d, "p2.csv"), "--treatment",
                                  os.path.join(d, "treatment.csv"), "--covariates", os.path.join(d, "cov.csv"),
                                  "--se", "analytic", "--out", os.path.join(d, "t3i.csv")])
                r = pd.read_csv(os.path.join(d, "t3i.csv"))
                ok = ok and bool(np.isfinite(r.loc[r["Outcome"] == "Log Median HH Income", "ATT"]).all())
        except Exception:
            ok = False
        v[f"switch dc_outcomes.py {name} runs"] = ok
    return v
