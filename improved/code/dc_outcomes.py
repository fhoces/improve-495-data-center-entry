"""County-quarter outcomes and county covariates from public files (Yue and Zeng, March 2026).

PDF p. n = page n of the working paper's PDF.

Outcomes (PDF p. 10):
- QCEW, Bureau of Labor Statistics: private employment and wages for the whole county, in logs
  (PDF p. 10), and establishment counts. Reads CSV files in the QCEW open-data layout (columns area_fips,
  own_code, industry_code, agglvl_code, year, qtr, disclosure_code, qtrly_estabs, month1_emplvl, month2_emplvl,
  month3_emplvl, total_qtrly_wages), either the files of the yearly archives <year>_qtrly_by_industry.zip (file for
  industry 10; there the establishment column is named qtrly_estabs_count) or the quarterly slices
  https://data.bls.gov/cew/data/api/<year>/<q>/industry/10.csv (from 2014 only). Rows kept:
  county level, private ownership, all industries (agglvl_code 71, own_code 5, industry_code 10).
- SAIPE median household income, LAUS unemployment rate and Building Permits Survey: read from tidy CSV files
  (county_fips, year, [month], value). How to make them from the agencies' files is in README.md.
Covariates (PDF p. 12): log population, log land area, percent white, percent aged 20 to 39, percent aged
40 to 64, percent male. Read from the Census Bureau county population estimates by age, sex and race (cc-est files:
columns STATE, COUNTY, YEAR, AGEGRP, TOT_POP, TOT_MALE, WA_MALE, WA_FEMALE) and the Census Gazetteer county file
(GEOID, ALAND).

Period code everywhere: year*4 + quarter - 1 (2000Q2 = 8001).
"""
import argparse
import glob
import sys

import numpy as np
import pandas as pd


def qcode(year, quarter):
    return np.asarray(year).astype(int) * 4 + np.asarray(quarter).astype(int) - 1


def parse_quarter(s):
    s = s.upper()
    return int(s[:4]) * 4 + int(s[-1]) - 1


# ---------------------------------------------------------------- QCEW

def read_qcew(paths, employment="mean3"):
    """County private-sector series. employment: 'mean3' (mean of the three monthly levels, default) or 'month3'.
    In not-disclosed cells (disclosure_code N) employment and wages are zeros in the files and become missing, so a
    county with any such quarter leaves the balanced panel of these two outcomes; the establishment count is
    published in those cells and is kept. Zeros become missing (out/choices.tsv)."""
    want = {"area_fips", "own_code", "industry_code", "agglvl_code", "year", "qtr", "disclosure_code", "qtrly_estabs",
            "qtrly_estabs_count", "month1_emplvl", "month2_emplvl", "month3_emplvl", "total_qtrly_wages"}
    frames = []
    for p in paths:
        d = pd.read_csv(p, comment="#", usecols=lambda c: c in want,
                        dtype={"area_fips": str, "own_code": str, "industry_code": str, "agglvl_code": str,
                               "disclosure_code": str})
        d = d.rename(columns={"qtrly_estabs_count": "qtrly_estabs"})  # the name in the yearly archives
        d = d[(d["agglvl_code"] == "71") & (d["own_code"] == "5") & (d["industry_code"] == "10")]
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d = d[~d["area_fips"].str.endswith("999")]  # "unknown or undefined" county codes
    months = d[["month1_emplvl", "month2_emplvl", "month3_emplvl"]].astype(float)
    emp = months.mean(axis=1) if employment == "mean3" else months["month3_emplvl"]
    nd = d["disclosure_code"].fillna("").str.upper().eq("N")
    out = pd.DataFrame({
        "county_fips": d["area_fips"].str.zfill(5),
        "period": qcode(d["year"], d["qtr"]),
        "employment": emp.where(~nd),
        "wages": d["total_qtrly_wages"].astype(float).where(~nd),
        "establishments": d["qtrly_estabs"].astype(float),
    })
    for c in ["employment", "wages", "establishments"]:
        out[c] = out[c].where(out[c] > 0)
    out["log_employment"] = np.log(out["employment"])
    out["log_total_wages"] = np.log(out["wages"])
    out["log_establishments"] = np.log(out["establishments"])
    return out.drop_duplicates(["county_fips", "period"])


# ---------------------------------------------------------------- tidy annual or monthly series

def read_tidy(path, name, transform="none", annual_rule="repeat"):
    """A tidy county file with columns county_fips, year, [month or quarter], value.
    Annual series: annual_rule 'repeat' gives each quarter of the year the annual value (default; the paper does
    not say how SAIPE enters a quarterly panel); 'interpolate' puts it in the second quarter and interpolates
    linearly between years (flat before the first and after the last).
    Monthly series: mean of the three months of each quarter.
    transform: 'log' (zeros become missing), 'log1p', or 'none'."""
    d = pd.read_csv(path, comment="#", dtype={"county_fips": str})
    d["county_fips"] = d["county_fips"].str.zfill(5)
    if "month" in d.columns:
        d["quarter"] = (d["month"].astype(int) - 1) // 3 + 1
        d = d.groupby(["county_fips", "year", "quarter"], as_index=False)["value"].mean()
    elif "quarter" not in d.columns:
        if annual_rule == "repeat":
            d = d.merge(pd.DataFrame({"quarter": [1, 2, 3, 4]}), how="cross")
        else:  # 'interpolate': the annual value sits in the second quarter, linear between years, flat at the ends
            d = d.merge(pd.DataFrame({"quarter": [1, 2, 3, 4]}), how="cross")
            d.loc[d["quarter"] != 2, "value"] = np.nan
            d = d.sort_values(["county_fips", "year", "quarter"])
            d["value"] = d.groupby("county_fips")["value"].transform(
                lambda v: v.astype(float).interpolate(limit_direction="both"))
    d["period"] = qcode(d["year"], d["quarter"])
    v = d["value"].astype(float)
    if transform == "log":
        v = np.log(v.where(v > 0))
    elif transform == "log1p":
        v = np.log1p(v.where(v >= 0))
    return pd.DataFrame({"county_fips": d["county_fips"], "period": d["period"], name: v})


# ---------------------------------------------------------------- covariates

def read_covariates(ccest_paths, gazetteer, year_code):
    """Covariates at one estimate year of the cc-est files (YEAR is a code that depends on the vintage: see
    README.md). Percent white is 'white alone' (WA_MALE + WA_FEMALE); the paper does not say alone or
    non-Hispanic (out/choices.tsv). Age groups: AGEGRP 5 to 8 are 20 to 39, 9 to 13 are 40 to 64. YEAR codes: 1 to 13
    in the 2000 to 2010 intercensal files, 1 to 6 in the 2020 to 2024 files."""
    frames = [pd.read_csv(p, comment="#", dtype={"STATE": str, "COUNTY": str}, encoding="latin-1")
              for p in ccest_paths]
    c = pd.concat(frames, ignore_index=True)
    c = c[c["YEAR"].astype(int) == int(year_code)]
    c["county_fips"] = c["STATE"].str.zfill(2) + c["COUNTY"].str.zfill(3)
    # the total row is AGEGRP 99 in the 2000 to 2010 intercensal files (where 0 is age under 1 and 1 is ages 1 to
    # 4) and AGEGRP 0 in the 2020s files (where 1 is ages 0 to 4); groups 5 to 13 are 20-24 to 60-64 in both
    # (checked on the Delaware files of both vintages, inputs/)
    total_code = 99 if (c["AGEGRP"] == 99).any() else 0
    tot = c[c["AGEGRP"] == total_code].set_index("county_fips")
    a2039 = c[c["AGEGRP"].between(5, 8)].groupby("county_fips")["TOT_POP"].sum()
    a4064 = c[c["AGEGRP"].between(9, 13)].groupby("county_fips")["TOT_POP"].sum()
    out = pd.DataFrame({
        "log_population": np.log(tot["TOT_POP"].astype(float)),
        "pct_white": 100 * (tot["WA_MALE"] + tot["WA_FEMALE"]) / tot["TOT_POP"],
        "pct_20_39": 100 * a2039 / tot["TOT_POP"],
        "pct_40_64": 100 * a4064 / tot["TOT_POP"],
        "pct_male": 100 * tot["TOT_MALE"] / tot["TOT_POP"],
    })
    g = pd.read_csv(gazetteer, sep="\t", dtype={"GEOID": str}, comment="#")
    g.columns = [x.strip() for x in g.columns]
    land = pd.Series(np.log(g["ALAND"].astype(float) / 1e6).to_numpy(), index=g["GEOID"].str.zfill(5))
    out["log_land_area"] = land.reindex(out.index)
    out.index.name = "county_fips"
    return out.reset_index()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qcew", required=True, help="glob of QCEW CSV files")
    ap.add_argument("--saipe", help="tidy annual county file of median household income")
    ap.add_argument("--laus", help="tidy monthly or annual county file of the unemployment rate (percent)")
    ap.add_argument("--permits", help="tidy annual or monthly county file of permits (units)")
    ap.add_argument("--permits-transform", default="log1p", choices=["log", "log1p"])
    ap.add_argument("--annual-rule", default="repeat", choices=["repeat", "interpolate"])
    ap.add_argument("--employment", default="mean3", choices=["mean3", "month3"])
    ap.add_argument("--ccest", help="glob of cc-est county files")
    ap.add_argument("--gazetteer", help="Census Gazetteer county file (tab separated)")
    ap.add_argument("--year-code", type=int, help="YEAR code of the cc-est files for the covariates")
    ap.add_argument("--first", default="2000Q2")
    ap.add_argument("--last", default="2024Q4")
    ap.add_argument("--out-panel", required=True)
    ap.add_argument("--out-covariates")
    a = ap.parse_args(argv)
    panel = read_qcew(sorted(glob.glob(a.qcew)), a.employment)
    if a.saipe:
        panel = panel.merge(read_tidy(a.saipe, "log_median_hh_income", "log", a.annual_rule),
                            on=["county_fips", "period"], how="left")
    if a.laus:
        panel = panel.merge(read_tidy(a.laus, "unemployment_rate", "none", a.annual_rule),
                            on=["county_fips", "period"], how="left")
    if a.permits:
        panel = panel.merge(read_tidy(a.permits, "log_building_permits", a.permits_transform, a.annual_rule),
                            on=["county_fips", "period"], how="left")
    lo, hi = parse_quarter(a.first), parse_quarter(a.last)
    panel = panel[(panel["period"] >= lo) & (panel["period"] <= hi)]
    panel.to_csv(a.out_panel, index=False)
    if a.ccest:
        cov = read_covariates(sorted(glob.glob(a.ccest)), a.gazetteer, a.year_code)
        cov.to_csv(a.out_covariates, index=False)
    sys.stderr.write(f"panel written to {a.out_panel}\n")


if __name__ == "__main__":
    main()
