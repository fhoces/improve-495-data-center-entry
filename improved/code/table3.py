"""Table 3 and the splits of Tables 4 to 7 of the working paper (Yue and Zeng, March 2026), Callaway and Sant'Anna estimates.

PDF p. n = page n of the working paper's PDF. Table 3: PDF p. 27 (main output: row Log
Employment). Splits: Table 4 Big Tech (PDF p. 27), Table 5 metro (PDF p. 28), Table 6
entry cohort (PDF p. 28), Table 7 clustering (PDF p. 29).

Inputs: the county-quarter panel and covariates from dc_outcomes.py, the treatment file from dc_treatment.py, and
for the metro split a tidy file county_fips, metro (1 or 0) made from the OMB delineation (README.md).

Run:
  python3 code/table3.py --panel out/panel.csv --treatment out/treatment.csv --covariates out/covariates.csv \
      [--metro metro.csv] [--control never|notyet] [--method dr|reg|ipw] [--se bootstrap|analytic] \
      [--splits] --out out/table3.csv
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs_did  # noqa: E402

OUTCOMES = [("Log Employment", "log_employment"), ("Log Total Wages", "log_total_wages"),
            ("Log Establishments", "log_establishments"), ("Log Median HH Income", "log_median_hh_income"),
            ("Unemployment Rate", "unemployment_rate"), ("Log Building Permits", "log_building_permits")]
COVARIATES = ("log_population", "log_land_area", "pct_white", "pct_20_39", "pct_40_64", "pct_male")


def build_panel(panel, treatment, covariates, notes=None):
    """notes: a list that receives one line for each group of counties that leaves here."""
    notes = notes if notes is not None else []
    in_panel = set(panel["county_fips"])
    undated = set(treatment.loc[treatment["G"].isna(), "county_fips"])  # a data center, no usable date: not a control
    notes.append(f"Counties left out, data center with no usable date: {len(undated & in_panel)}")
    lost = set(treatment.loc[treatment["G"].notna(), "county_fips"]) - in_panel
    notes.append(f"Treated counties with no row in the outcome panel: {len(lost)}")
    panel = panel[~panel["county_fips"].isin(undated)]
    p = panel.merge(treatment[["county_fips", "G"]], on="county_fips", how="left")
    p["G"] = p["G"].fillna(0)
    if covariates is not None:
        p = p.merge(covariates, on="county_fips", how="left")
    return p


def estimate(p, var, covs, control, method, se_mode, base="universal", draws=1000, seed=1):
    d = p[["county_fips", "period", var, "G", *covs]].rename(columns={var: "y"})
    res = cs_did.att_gt(d, "county_fips", "period", "y", "G", covs, control, method, base, balance=True)
    s = cs_did.aggte_simple(res)
    se = s["se"] if se_mode == "analytic" else cs_did.multiplier_bootstrap_se(s["inf"], draws, seed)
    lo, hi = cs_did.ci(s["att"], se)
    n_treated = int((res["G"] > 0).sum())
    return {"ATT": s["att"], "SE": se, "CI lower": lo, "CI upper": hi, "N treated": n_treated,
            "N control": int((res["G"] == 0).sum()), "sample log": "; ".join(f"{k}: {v}" for k, v in res["log"])}


def run_table(p, covs, control, method, se_mode, outcomes=OUTCOMES, label=None):
    rows = []
    for name, var in outcomes:
        if var not in p.columns or p[var].notna().sum() == 0:
            rows.append({"Outcome": name, "Group": label or "", "note": "outcome not in the panel"})
            continue
        r = estimate(p, var, covs, control, method, se_mode)
        rows.append({"Outcome": name, "Group": label or "", **r})
    return pd.DataFrame(rows)


def splits(p, treatment, metro, covs, control, method, se_mode, outcomes=OUTCOMES, metro_controls="all"):
    """Each split: the treated counties of one stratum and the same control pool (all never-treated counties by
    default; for the metro split --metro-controls same keeps controls of the same metro status). The paper says
    only that the model is estimated on each group by itself (PDF p. 13)."""
    t = treatment.set_index("county_fips")
    strata = {
        "Big Tech": [("Non-Big Tech", t.index[t["big_tech"] == 0]), ("Big Tech", t.index[t["big_tech"] == 1])],
        "Entry Cohort": [(c, t.index[t["cohort"] == c]) for c in ["pre-2010", "2010-2019", "post-2020"]],
        "Entry Clustering": [("Isolated Entry", t.index[t["clustered"] == 0]),
                             ("Clustered Entry", t.index[t["clustered"] == 1])],
    }
    if metro is not None:
        m = metro.set_index("county_fips")["metro"]
        mt = m.reindex(t.index)
        strata["Metro"] = [("Non-Metro", t.index[mt == 0]), ("Metro", t.index[mt == 1])]
    out = []
    for split, groups in strata.items():
        for label, ids in groups:
            keep_t = p["county_fips"].isin(ids)
            keep_c = p["G"] == 0
            if split == "Metro" and metro_controls == "same":
                status = 1 if label == "Metro" else 0
                cm = p["county_fips"].map(metro.set_index("county_fips")["metro"])
                keep_c = keep_c & (cm == status)
            sub = p[keep_t | keep_c]
            if sub.loc[sub["G"] > 0, "county_fips"].nunique() == 0:
                continue
            tab = run_table(sub, covs, control, method, se_mode, outcomes, label)
            tab.insert(0, "Split", split)
            out.append(tab)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def stars(att, se):
    from scipy.stats import norm
    pv = 2 * (1 - norm.cdf(abs(att / se)))
    return "***" if pv < 0.01 else "**" if pv < 0.05 else "*" if pv < 0.10 else ""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--panel", required=True)
    ap.add_argument("--treatment", required=True)
    ap.add_argument("--covariates")
    ap.add_argument("--metro")
    ap.add_argument("--control", default="never", choices=["never", "notyet"])
    ap.add_argument("--method", default="dr", choices=["dr", "reg", "ipw"])
    ap.add_argument("--se", default="bootstrap", choices=["bootstrap", "analytic"])
    ap.add_argument("--no-covariates", action="store_true")
    ap.add_argument("--splits", action="store_true")
    ap.add_argument("--metro-controls", default="all", choices=["all", "same"])
    ap.add_argument("--common-sample", action="store_true",
                    help="keep only counties complete in all six outcomes in every quarter (one N for all rows, as "
                         "Table 3 prints one count); default: the balanced panel of each outcome")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    panel = pd.read_csv(a.panel, dtype={"county_fips": str})
    treat = pd.read_csv(a.treatment, dtype={"county_fips": str})
    cov = pd.read_csv(a.covariates, dtype={"county_fips": str}) if a.covariates else None
    metro = pd.read_csv(a.metro, dtype={"county_fips": str}, comment="#") if a.metro else None
    covs = () if (a.no_covariates or cov is None) else COVARIATES
    notes = [f"Covariates: {', '.join(covs) if covs else 'none (the paper includes six)'}"]
    p = build_panel(panel, treat, cov, notes)
    if metro is not None:
        known = set(metro.loc[metro["metro"].notna(), "county_fips"])
        ids = set(p.loc[p["G"] > 0, "county_fips"])
        notes.append(f"Treated counties with no metro status (in neither metro stratum): {len(ids - known)}")
    if a.common_sample:
        cols = [c for _, c in OUTCOMES if c in p.columns]
        bad = p.loc[p[cols].isna().any(axis=1), "county_fips"].unique()
        notes.append(f"Counties left out by --common-sample: {len(bad)}")
        p = p[~p["county_fips"].isin(bad)]
    tab = run_table(p, covs, a.control, a.method, a.se)
    tab.to_csv(a.out, index=False)
    with open(os.path.splitext(a.out)[0] + ".txt", "w") as fh:
        fh.write(f"CS-DID baseline results (control: {a.control}, method: {a.method}, SE: {a.se})\n")
        for _, r in tab.iterrows():
            if pd.isna(r.get("ATT")):
                fh.write(f"{r['Outcome']}: {r.get('note', '')}\n")
                continue
            fh.write(f"{r['Outcome']:<22}{r['ATT']:.4f}{stars(r['ATT'], r['SE']):<4}({r['SE']:.4f})  "
                     f"{r['CI lower']:.4f}  {r['CI upper']:.4f}\n")
        fh.write(f"Treated counties: {int(tab['N treated'].dropna().iloc[0]) if tab['N treated'].notna().any() else 0}\n")
        fh.write("".join(x + "\n" for x in notes))
    if a.splits:
        sp = splits(p, treat, metro, covs, a.control, a.method, a.se, metro_controls=a.metro_controls)
        sp.to_csv(os.path.splitext(a.out)[0] + "-splits.csv", index=False)
    sys.stderr.write(f"written {a.out}\n")


if __name__ == "__main__":
    main()
