"""Tests of the code of this folder on made-up files. Writes only "passed" or "failed" per check to test/RESULT.txt.

The made-up files carry the header line "MADE UP, FOR EXECUTION ONLY". No estimate from them is printed, logged or
kept: the scratch folder is deleted at the end. Run from the working folder:  python3 test/run_tests.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
import cs_did  # noqa: E402

HEADER = "# MADE UP, FOR EXECUTION ONLY\n"
results = []


def check(name, ok):
    results.append((name, "passed" if ok else "failed"))


def made_up_panel(seed=7, n=600, T=16):
    """Staggered adoption with a planted constant effect; a covariate drives both adoption and trend."""
    rng = np.random.default_rng(seed)
    x1 = rng.normal(size=n)
    x2 = (rng.random(n) < 0.4).astype(float)
    p_treat = 1 / (1 + np.exp(-(0.8 * x1 - 0.2)))
    treated = rng.random(n) < p_treat
    G = np.where(treated, rng.integers(5, 13, n), 0)
    unit_fe = rng.normal(size=n) + x1
    rows = []
    planted = 0.5
    for i in range(n):
        for t in range(1, T + 1):
            y = unit_fe[i] + 0.1 * t + 0.08 * t * x1[i] + 0.05 * t * x2[i] + rng.normal(scale=0.3)
            if G[i] > 0 and t >= G[i]:
                y += planted
            rows.append((i + 1, t, y, G[i], x1[i], x2[i]))
    df = pd.DataFrame(rows, columns=["unit", "period", "y", "G", "x1", "x2"])
    # planted sample-rule cases: 3 units treated in the first period, 1 unit missing one period
    extra = []
    for j in range(3):
        for t in range(1, T + 1):
            extra.append((n + 1 + j, t, rng.normal(), 1, rng.normal(), 0.0))
    df = pd.concat([df, pd.DataFrame(extra, columns=df.columns)], ignore_index=True)
    df = df[~((df["unit"] == 2) & (df["period"] == 7))]
    return df, planted


def main():
    scratch = tempfile.mkdtemp(prefix="t495_", dir=HERE)
    try:
        df, planted = made_up_panel()
        f = os.path.join(scratch, "panel.csv")
        with open(f, "w") as fh:
            fh.write(HEADER)
            df.to_csv(fh, index=False)

        # 1. the estimator runs, with and without covariates
        try:
            r_dr = cs_did.att_gt(df, "unit", "period", "y", "G", ("x1", "x2"), "never", "dr", "universal")
            r_no = cs_did.att_gt(df, "unit", "period", "y", "G", (), "never", "dr", "varying")
            ok = len(r_dr["cells"]) > 0 and len(r_no["cells"]) > 0
        except Exception:
            ok = False
        check("estimator finishes (with and without covariates)", ok)

        # 2. sample rules: one unit with a gap and three treated in the first period are dropped
        log = dict(r_dr["log"])
        check("balanced-panel rule drops the planted unit with a gap",
              log["dropped, not in every period (balanced panel)"] == 1)
        check("units treated in the first period are dropped",
              log["dropped, treated in or before the first period"] == 3)

        # 3. no covariates: ATT(g,t) equals the hand two-by-two difference of mean changes
        wide = df.pivot_table(index="unit", columns="period", values="y")
        wide = wide.dropna()
        Gs = df.groupby("unit")["G"].first().reindex(wide.index)
        wide, Gs = wide[~(Gs == 1)], Gs[~(Gs == 1)]
        c = r_no["cells"]
        row = c[(c["group"] == 8) & (c["period"] == 10)].iloc[0]
        dy = wide[10] - wide[7]
        hand = dy[Gs == 8].mean() - dy[Gs == 0].mean()
        check("no-covariate ATT(g,t) equals the hand difference of mean changes", abs(row["att"] - hand) < 1e-10)

        # 4. planted effect inside the 95 percent interval (doubly robust, simple aggregate)
        s = cs_did.aggte_simple(r_dr)
        lo, hi = cs_did.ci(s["att"], s["se"])
        check("planted effect inside the 95 percent interval (doubly robust)", lo <= planted <= hi)
        # and the bootstrap standard error is close to the analytic one
        bse = cs_did.multiplier_bootstrap_se(s["inf"], n_draws=1999, seed=3)
        check("bootstrap standard error within 15 percent of the analytic one", abs(bse / s["se"] - 1) < 0.15)

        # 4b. switches of cs_did not reached through the scripts
        try:
            ru = cs_did.att_gt(df, "unit", "period", "y", "G", ("x1", "x2"), "never", "dr", "varying", balance=False)
            ok = len(ru["cells"]) > 0 and dict(ru["log"])["units kept"] == dict(r_dr["log"])["units kept"] + 1
        except Exception:
            ok = False
        check("balance=False keeps the unit with a gap and runs", ok)
        try:
            dyn = cs_did.aggte_dynamic(r_dr, -12, 12, balance_e=2)
            ok = len(dyn) > 0 and bool(np.isfinite(dyn["att"]).all())
        except Exception:
            ok = False
        check("event-study aggregation with balance_e runs", ok)
        try:
            ids = np.arange(len(s["inf"])) // 5
            cse = cs_did.multiplier_bootstrap_se(s["inf"], n_draws=999, seed=4, cluster=ids)
            ok = np.isfinite(cse) and cse > 0
        except Exception:
            ok = False
        check("bootstrap clustered by a group id runs", ok)

        # 5. agreement with the R package did on the same file
        rscript = shutil.which("Rscript")
        combos = [("nevertreated", "dr", "universal", "1"), ("nevertreated", "dr", "varying", "1"),
                  ("nevertreated", "reg", "varying", "1"), ("nevertreated", "ipw", "varying", "1"),
                  ("notyettreated", "dr", "varying", "1"), ("nevertreated", "dr", "varying", "0")]
        for control, method, base, usecov in combos:
            name = f"agrees with R did: control {control}, method {method}, base {base}, covariates {usecov}"
            if rscript is None:
                check(name + " (Rscript missing)", False)
                continue
            od = os.path.join(scratch, f"{control}_{method}_{base}_{usecov}")
            os.makedirs(od)
            p = subprocess.run([rscript, os.path.join(HERE, "oracle.R"), f, od, control, method, base, usecov],
                               capture_output=True, text=True)
            if p.returncode != 0:
                check(name + " (R failed)", False)
                continue
            covs = ("x1", "x2") if usecov == "1" else ()
            res = cs_did.att_gt(df, "unit", "period", "y", "G", covs,
                                "never" if control == "nevertreated" else "notyet", method, base)
            rc = pd.read_csv(os.path.join(od, "cells.csv"))
            m = res["cells"].merge(rc, on=["group", "period"], suffixes=("_py", "_r"))
            same_cells = len(m) == len(rc) == len(res["cells"])
            nz = m["se"].fillna(0) > 0
            ok_att = np.allclose(m["att_py"], m["att_r"], atol=1e-7)
            ok_se = np.allclose(m.loc[nz, "se_analytic"], m.loc[nz, "se"], rtol=1e-5, atol=1e-9)
            rs = pd.read_csv(os.path.join(od, "simple.csv")).iloc[0]
            ps = cs_did.aggte_simple(res)
            ok_s = abs(ps["att"] - rs["att"]) < 1e-7 and abs(ps["se"] / rs["se"] - 1) < 1e-5
            rd = pd.read_csv(os.path.join(od, "dynamic.csv"))
            pdyn = cs_did.aggte_dynamic(res, -12, 12)
            md = pdyn.merge(rd, on="e", suffixes=("_py", "_r"))
            nzd = md["se_r"].fillna(0) > 0
            ok_d = (len(md) == len(rd) and np.allclose(md["att_py"], md["att_r"], atol=1e-7)
                    and np.allclose(md.loc[nzd, "se_py"], md.loc[nzd, "se_r"], rtol=1e-5))
            check(name + ": same cells", same_cells)
            check(name + ": ATT(g,t)", ok_att)
            check(name + ": ATT(g,t) standard errors", ok_se)
            check(name + ": simple aggregate and its standard error", ok_s)
            check(name + ": event-study aggregate and standard errors", ok_d)
            check(name + ": same number of units kept", int(rs["n"]) == res["n"])

        # 6. the other scripts run end to end on made-up files
        try:
            import test_pipeline  # noqa: F401  (in this folder)
            ok_pipe = test_pipeline.run(scratch)
        except Exception as e:  # pragma: no cover
            ok_pipe = {"pipeline import or run": False}
            sys.stderr.write(f"pipeline error: {type(e).__name__}: {e}\n")
        for k, v in ok_pipe.items():
            check(k, v)

        # 7. tests added at the second check (2026-12-22); each fails on the code of 2026-12-18
        import test_second_check
        for k, v in test_second_check.run(scratch).items():
            check(k, v)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    with open(os.path.join(HERE, "RESULT.txt"), "w") as fh:
        fh.write("Tests on made-up files (header line MADE UP, FOR EXECUTION ONLY). Verdicts only.\n")
        for name, v in results:
            fh.write(f"{v}\t{name}\n")
        fh.write(f"{sum(v == 'passed' for _, v in results)} of {len(results)} passed\n")
    print(f"{sum(v == 'passed' for _, v in results)} of {len(results)} passed")
    for name, v in results:
        if v != "passed":
            print("FAILED:", name)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
