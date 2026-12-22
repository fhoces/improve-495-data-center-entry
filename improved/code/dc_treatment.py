"""County treatment from the facility records: first data center activation quarter and the split variables.

"The Local Economic Effects of Data Center Entry" (Yue and Zeng, March 2026).
PDF p. n = page n of the working paper's PDF.

The facility records are Aterio's, a commercial product. The paper lists its fields on PDF p. 9; five are used here:
county code, activation date, status, operator and capacity in MW. The column names of the licensed file are not known here: map them with --col-* switches.

Output (one row per county with at least one counted facility):
  county_fips, G (quarter code of first activation, year*4 + quarter - 1), first_year, first_quarter,
  big_tech (first facility operated by one of six firms, PDF pp. 9-10), first_mw, cohort (PDF p. 10: pre-2010, 2010-2019,
  post-2020), n_within_5y (other facilities activated within five years after the first, PDF p. 18), clustered (n_within_5y >= 1), full_5y_window (first entry at least five years before the
  end of the data), undated.
A county whose counted facilities all lack a usable date gets a row with undated = 1 and an empty G: it hosts a data
center, so table3.py leaves it out of the controls (--undated control keeps it as a control; out/choices.tsv).
Every row of the facility file that is not used is counted in <out>-log.txt.

Run:  python3 code/dc_treatment.py facilities.csv out/treatment.csv [switches]
"""
import argparse
import os
import re
import sys

import numpy as np
import pandas as pd

# PDF pp. 9-10, 13: the paper names six Big Tech firms: Amazon, Google, Microsoft, Meta, Apple and Oracle. Name patterns are ours
# (out/choices.tsv): subsidiaries and former names are matched too.
BIG_TECH_PATTERNS = {
    "Amazon": r"\bamazon\b|\baws\b|amazon web services|vadata",
    "Google": r"\bgoogle\b|\balphabet\b",
    "Microsoft": r"\bmicrosoft\b|\bazure\b",
    "Meta": r"\bmeta\b|\bfacebook\b",
    "Apple": r"\bapple\b",
    "Oracle": r"\boracle\b",
}


def read_facilities(path):
    """Read the facility file as text. Only leading lines that start with "#" are skipped: a "#" inside a name or an
    address ("DC #4") is part of the record."""
    n = 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.startswith("#"):
                break
            n += 1
    return pd.read_csv(path, skiprows=n, dtype=str)


def quarter_code(dates):
    d = pd.to_datetime(dates, errors="coerce", format="mixed")  # each date read on its own, not by the first one's form
    return d.dt.year * 4 + (d.dt.quarter - 1), d.dt.year, d.dt.quarter


def code_to_label(code):
    code = int(code)
    return f"{code // 4}Q{code % 4 + 1}"


def is_big_tech(name):
    s = str(name).lower()
    return any(re.search(p, s) for p in BIG_TECH_PATTERNS.values())


def build(fac, col_county="county_fips", col_date="activation_date", col_status="status",
          col_operator="operator", col_mw="capacity_mw", statuses=("active",), last_quarter="2024Q4",
          tie_rule="any", window_years=5, undated="drop", log=None):
    log = log if log is not None else []
    f = fac.copy()
    log.append(("facilities in the file", len(f)))
    f["county_fips"] = f[col_county].astype(str).str.extract(r"(\d+)")[0].str.zfill(5)
    log.append(("not used, no county code", int(f["county_fips"].isna().sum())))
    f = f[f["county_fips"].notna()]
    f["status_n"] = f[col_status].astype(str).str.strip().str.lower()
    keep_status = {s.lower() for s in statuses}
    for s, k in f.loc[~f["status_n"].isin(keep_status), "status_n"].value_counts().items():
        log.append((f"not used, status {s}", int(k)))
    f = f[f["status_n"].isin(keep_status)].copy()
    f["q"], f["year"], f["quarter"] = quarter_code(f[col_date])
    log.append(("not used, no usable activation date", int(f["q"].isna().sum())))
    no_date = set(f.loc[f["q"].isna(), "county_fips"])
    f = f[f["q"].notna()]
    ly, lq = int(last_quarter[:4]), int(last_quarter[-1])
    last_code = ly * 4 + lq - 1
    log.append((f"not used, activated after {last_quarter}", int((f["q"] > last_code).sum())))
    f = f[f["q"] <= last_code].copy()
    f["big_tech_fac"] = f[col_operator].map(is_big_tech)
    f["mw"] = pd.to_numeric(f[col_mw], errors="coerce")
    out = []
    for c, g in f.groupby("county_fips"):
        G = int(g["q"].min())
        first = g[g["q"] == G]
        if tie_rule == "any":
            bt = bool(first["big_tech_fac"].any())
            mw = first["mw"].sum(min_count=1)
        else:  # 'largest': the facility with the largest capacity in the first quarter
            top = first.sort_values("mw", ascending=False).iloc[0]
            bt = bool(top["big_tech_fac"])
            mw = top["mw"]
        y = G // 4
        cohort = "pre-2010" if y <= 2009 else ("2010-2019" if y <= 2019 else "post-2020")
        later = g[(g["q"] > G) & (g["q"] <= G + 4 * window_years)]
        # facilities activated in the same first quarter beyond the first one are not "additional" (our reading)
        out.append({"county_fips": c, "G": G, "first_year": y, "first_quarter": G % 4 + 1, "big_tech": int(bt),
                    "first_mw": mw, "cohort": cohort, "n_within_5y": len(later),
                    "clustered": int(len(later) >= 1),
                    "full_5y_window": int(G + 4 * window_years <= last_code), "undated": 0})
    log.append(("counties with a first activation quarter", len(out)))
    only_undated = sorted(no_date - {r["county_fips"] for r in out})
    log.append((f"counties with undated counted facilities only (rule: {undated})", len(only_undated)))
    if undated == "drop":
        out += [{"county_fips": c, "undated": 1} for c in only_undated]
    t = pd.DataFrame(out)
    for c in ["G", "first_year", "first_quarter", "big_tech", "n_within_5y", "clustered", "full_5y_window"]:
        t[c] = t[c].astype("Int64")
    return t


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("facilities")
    ap.add_argument("out")
    ap.add_argument("--col-county", default="county_fips")
    ap.add_argument("--col-date", default="activation_date")
    ap.add_argument("--col-status", default="status")
    ap.add_argument("--col-operator", default="operator")
    ap.add_argument("--col-mw", default="capacity_mw")
    ap.add_argument("--statuses", default="active",
                    help="comma list of status values counted as activated (default: active; PDF p. 9)")
    ap.add_argument("--last-quarter", default="2024Q4")
    ap.add_argument("--tie-rule", choices=["any", "largest"], default="any",
                    help="several facilities in the first quarter: Big Tech if any is (default) or by the largest")
    ap.add_argument("--undated", choices=["drop", "control"], default="drop",
                    help="counties whose counted facilities all lack a usable date: leave out (default) or keep as controls")
    a = ap.parse_args(argv)
    fac = read_facilities(a.facilities)
    log = []
    t = build(fac, a.col_county, a.col_date, a.col_status, a.col_operator, a.col_mw,
              tuple(s.strip() for s in a.statuses.split(",")), a.last_quarter, a.tie_rule,
              undated=a.undated, log=log)
    t.to_csv(a.out, index=False)
    with open(os.path.splitext(a.out)[0] + "-log.txt", "w") as fh:
        fh.write("".join(f"{k}: {v}\n" for k, v in log))
    sys.stderr.write(f"{len(t)} counties with a counted facility written to {a.out}\n")


if __name__ == "__main__":
    main()
