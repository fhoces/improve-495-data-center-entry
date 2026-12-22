"""Tests added at the second check (2026-12-22), one per error found. Made-up files; verdicts only.

Each check below fails on the code of 2026-12-18. Called by run_tests.py.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "code"))
import cs_did  # noqa: E402
import dc_outcomes  # noqa: E402
import dc_treatment  # noqa: E402
import table3  # noqa: E402

HEADER = "# MADE UP, FOR EXECUTION ONLY\n"


def _try(fn):
    try:
        return bool(fn())
    except (Exception, SystemExit):
        return False


def _qcew(path, estabs_name):
    """Two made-up counties, one not disclosed; estabs_name is the establishment column of the file type."""
    rows = [dict(area_fips=f, own_code="5", industry_code="10", agglvl_code="71", size_code="0", year=2000, qtr=2,
                 disclosure_code=dc, **{estabs_name: 40}, month1_emplvl=e, month2_emplvl=e, month3_emplvl=e,
                 total_qtrly_wages=e * 9000) for f, dc, e in [("10001", "", 500), ("10003", "N", 0)]]
    with open(path, "w") as fh:
        fh.write(HEADER)
        pd.DataFrame(rows).to_csv(fh, index=False)


def run(scratch):
    d = os.path.join(scratch, "second")
    os.makedirs(d)
    v = {}

    # 1. the yearly archives of BLS name the establishment column qtrly_estabs_count
    _qcew(os.path.join(d, "archive.csv"), "qtrly_estabs_count")
    v["second check: QCEW yearly-archive column name is read"] = _try(
        lambda: dc_outcomes.read_qcew([os.path.join(d, "archive.csv")])["establishments"].eq(40).all())

    # 2. the establishment count of a not-disclosed cell is kept; employment and wages are missing
    _qcew(os.path.join(d, "slice.csv"), "qtrly_estabs")

    def nd():
        q = dc_outcomes.read_qcew([os.path.join(d, "slice.csv")]).set_index("county_fips").loc["10003"]
        return q["establishments"] == 40 and np.isnan(q["log_employment"]) and np.isnan(q["log_total_wages"])
    v["second check: establishment count of a not-disclosed cell is kept"] = _try(nd)

    # 3 to 5. facilities: a '#' inside a name, dates in two forms, a county with an undated active facility
    fac = os.path.join(d, "fac.csv")
    with open(fac, "w") as fh:
        fh.write(HEADER + "name,county_fips,activation_date,status,operator,capacity_mw\n"
                 "Site A,10001,2011-05-01,Active,Equinix,5\n"
                 "Site #4,10003,2012-05-01,Active,Equinix,5\n"
                 "Site C,10005,8/15/2013,Active,Equinix,5\n"
                 "Site D,10007,,Active,Equinix,5\n"
                 "Site E,10009,2013-05-01,Announced,Equinix,5\n")
    out = os.path.join(d, "t.csv")

    def treat():
        dc_treatment.main([fac, out])
        return pd.read_csv(out, dtype={"county_fips": str}).set_index("county_fips")
    v["second check: a '#' inside a facility name does not cut the record"] = _try(
        lambda: treat().loc["10003", "G"] == 2012 * 4 + 1)
    v["second check: dates written in two forms are both read"] = _try(
        lambda: treat().loc["10005", "G"] == 2013 * 4 + 2)
    panel = pd.DataFrame({"county_fips": ["10001", "10007", "10009"], "period": 8044, "log_employment": 1.0})
    tr = lambda: treat().reset_index()  # noqa: E731
    v["second check: a county with an undated active facility is not a control"] = _try(
        lambda: set(table3.build_panel(panel, tr(), None)["county_fips"]) == {"10001", "10009"})
    v["second check: unused facility rows are counted in the log"] = _try(
        lambda: treat() is not None and "no usable activation date: 1" in open(os.path.join(d, "t-log.txt")).read())

    def control_switch():
        dc_treatment.main([fac, out, "--undated", "control"])
        t = pd.read_csv(out, dtype={"county_fips": str})
        return "10007" in set(table3.build_panel(panel, t, None)["county_fips"])
    v["second check: switch --undated control runs"] = _try(control_switch)

    def statuses():
        dc_treatment.main([fac, out, "--statuses", "active,announced", "--last-quarter", "2012Q4"])
        t = pd.read_csv(out, dtype={"county_fips": str})
        dc_treatment.main([fac, out, "--statuses", "active,announced"])
        t2 = pd.read_csv(out, dtype={"county_fips": str})
        dated = lambda x: set(x.loc[x["G"].notna(), "county_fips"])  # noqa: E731
        return dated(t) == {"10001", "10003"} and dated(t2) == {"10001", "10003", "10005", "10009"}
    v["second check: switches --statuses and --last-quarter change the counties counted"] = _try(statuses)

    # 6. a unit with no outcome in any period is counted as dropped
    rng = np.random.default_rng(1)
    df = pd.DataFrame([(u, t, rng.normal(), 3 if u <= 5 else 0) for u in range(1, 21) for t in range(1, 6)],
                      columns=["unit", "period", "y", "G"])
    df.loc[df["unit"] == 9, "y"] = np.nan

    def count():
        log = dict(cs_did.att_gt(df, "unit", "period", "y", "G")["log"])
        return log["units at start"] == 20 and log["dropped, not in every period (balanced panel)"] == 1
    v["second check: a unit with no outcome at all is counted as dropped"] = _try(count)
    return v
