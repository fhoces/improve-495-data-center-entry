"""Arithmetic checks on numbers printed in the paper (no data). Yue and Zeng, March 2026.

PDF p. n = page n of the working paper's PDF. Every number below was read at the page given.
Writes out/checks.txt: each pair of numbers and a verdict (agrees, differs, or note).
Run:  python3 code/printed_checks.py
"""
import math
import os

from scipy.stats import norm

Z = 1.959963984540054
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lines = []


def put(what, printed, computed, ok, line):
    lines.append(f"{'agrees' if ok else 'DIFFERS'}\t{what}\tprinted {printed}\tcomputed {computed}\tPDF p. {line}")


def note(what, text, line):
    lines.append(f"note\t{what}\t{text}\tPDF p. {line}")


def interval_check(table, outcome, att, se, lo, hi, star, line, d_att=4, d_se=4):
    """Interval ATT +/- 1.96 SE at the printed digits, allowing for rounding of ATT and SE."""
    ha, hs = 0.5 * 10 ** -d_att, 0.5 * 10 ** -d_se
    lo_rng = (att - ha - Z * (se + hs), att + ha - Z * (se - hs))
    hi_rng = (att - ha + Z * (se - hs), att + ha + Z * (se + hs))
    h = 0.5e-4
    ok = lo_rng[0] - h <= lo <= lo_rng[1] + h and hi_rng[0] - h <= hi <= hi_rng[1] + h
    put(f"{table} {outcome}: 95 percent interval", f"{lo} to {hi}",
        f"{att - Z * se:.4f} to {att + Z * se:.4f}", ok, line)
    p = 2 * (1 - norm.cdf(abs(att / se)))
    st = "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
    put(f"{table} {outcome}: stars from the normal p-value", star or "none", st or "none", st == star, line)


# Table 3 (PDF p. 27), Table A1 (PDF p. 46), Table B1 (PDF p. 48)
T3 = [("Log Employment", 0.0345, 0.0100, 0.0149, 0.0542, "***", 27),
      ("Log Total Wages", 0.0496, 0.0116, 0.0268, 0.0723, "***", 27),
      ("Log Establishments", 0.0467, 0.0113, 0.0246, 0.0689, "***", 27),
      ("Log Median HH Income", 0.0189, 0.0049, 0.0093, 0.0285, "***", 27),
      ("Unemployment Rate", -0.0316, 0.1578, -0.3409, 0.2777, "", 27),
      ("Log Building Permits", 0.1613, 0.0462, 0.0708, 0.2519, "***", 27)]
TA1 = [("Log Employment", 0.0317, 0.0120, 0.0083, 0.0552, "***", 46),
       ("Log Total Wages", 0.0436, 0.0131, 0.0179, 0.0692, "***", 46),
       ("Log Establishments", 0.0472, 0.0122, 0.0233, 0.0711, "***", 46),
       ("Log Median HH Income", 0.0184, 0.0053, 0.0081, 0.0288, "***", 46),
       ("Unemployment Rate", -0.1064, 0.1518, -0.4038, 0.1910, "", 46),
       ("Log Building Permits", 0.1546, 0.0498, 0.0570, 0.2521, "***", 46)]
TB1 = [("Log Employment", 0.0340, 0.0106, 0.0133, 0.0548, "***", 48),
       ("Log Total Wages", 0.0487, 0.0119, 0.0254, 0.0720, "***", 48),
       ("Log Establishments", 0.0461, 0.0113, 0.0240, 0.0681, "***", 48),
       ("Log Median HH Income", 0.0186, 0.0047, 0.0094, 0.0278, "***", 48),
       ("Unemployment Rate", -0.0347, 0.1539, -0.3364, 0.2669, "", 48),
       ("Log Building Permits", 0.1571, 0.0508, 0.0575, 0.2566, "***", 48)]
for name, tab in [("Table 3", T3), ("Table A1", TA1), ("Table B1", TB1)]:
    for o, a, s, lo, hi, st, ln in tab:
        interval_check(name, o, a, s, lo, hi, st, ln)

# Text against Table 3 (PDF p. 16)
for what, txt, tab, ln in [("employment", (0.035, 0.010), (0.0345, 0.0100), 16),
                           ("wages", (0.050, 0.012), (0.0496, 0.0116), 16),
                           ("establishments", (0.047, 0.011), (0.0467, 0.0113), 16),
                           ("median household income", (0.019, 0.005), (0.0189, 0.0049), 16),
                           ("building permits", (0.161, 0.046), (0.1613, 0.0462), 16)]:
    ok = round(tab[0], 3) == txt[0] and round(tab[1], 3) == txt[1]
    put(f"text against Table 3, {what}: coefficient (SE)", f"{txt[0]} ({txt[1]})",
        f"{round(tab[0], 3)} ({round(tab[1], 3)})", ok, ln)

# Percent statements: 100 times the log coefficient against exp(b) - 1 (abstract PDF p. 1, text PDF p. 16)
for what, pct, b, ln in [("employment", 3.5, 0.0345, 1), ("wages", 5.0, 0.0496, 1),
                         ("establishments", 4.7, 0.0467, 1), ("median household income", 1.9, 0.0189, 1),
                         ("building permits", 16, 0.1613, 16)]:
    e = 100 * (math.exp(b) - 1)
    digits = 0 if what == "building permits" else 1
    put(f"percent for {what}: printed against 100 times b", pct, round(100 * b, digits),
        round(100 * b, digits) == pct, ln)
    put(f"percent for {what}: printed against exp(b) - 1", pct, round(e, digits), round(e, digits) == pct, ln)

# Splits: text against tables, employment rows
for what, txt, tab, ln in [("Big Tech", (0.040, 0.024), (0.0399, 0.0242), 16),
                           ("non-Big Tech", (0.036, 0.012), (0.0358, 0.0119), 16),
                           ("metro", (0.041, 0.010), (0.0406, 0.0104), 17),
                           ("non-metro", (0.001, 0.032), (0.0009, 0.0315), 17),
                           ("pre-2010", (0.033, 0.014), (0.0329, 0.0143), 17),
                           ("2010-2019", (0.050, 0.015), (0.0499, 0.0149), 17),
                           ("post-2020", (0.007, 0.007), (0.0073, 0.0072), 17)]:
    ok = round(tab[0], 3) == txt[0] and round(tab[1], 3) == txt[1]
    put(f"text against table, employment, {what}", f"{txt[0]} ({txt[1]})",
        f"{round(tab[0], 3)} ({round(tab[1], 3)})", ok, ln)
for what, pct, b, ln in [("clustered", 4.3, 0.0427, 18), ("isolated", 3.6, 0.0357, 18)]:
    put(f"Table 7 employment, {what}: percent against 100 times b", pct, round(100 * b, 1),
        round(100 * b, 1) == pct, ln)

# Counts
put("Table 4: Big Tech plus non-Big Tech treated counties against Table 3", 301, 69 + 232, 69 + 232 == 301, 27)
put("Table 5: metro plus non-metro treated counties against Table 3", 301, 208 + 93, 208 + 93 == 301, 28)
put("Table 6: three cohorts against Table 3", 301, 36 + 53 + 212, 36 + 53 + 212 == 301, 28)
put("Table 7: isolated plus clustered against Table 3", 301, 118 + 88, 118 + 88 == 301, 29)
put("Table 7: isolated share of 206 (Figure 3 note)", "57.3%", f"{100 * 118 / 206:.1f}%",
    f"{100 * 118 / 206:.1f}" == "57.3", 32)
put("Figure 2 note: metro share of 442", "79%", f"{100 * 348 / 442:.0f}%", round(100 * 348 / 442) == 79, 31)
put("Table 1: metro share of treated (78.1 percent) against Figure 2 (348 of 442)", "78.1%",
    f"{100 * 348 / 442:.1f}%", abs(78.1 - 100 * 348 / 442) < 0.05, 26)
put("Table 1: Big Tech share 15.4 percent of 447 treated, in counties", "Table 4: 69",
    f"{0.154 * 447:.1f}", round(0.154 * 447) == 69, 26)
put("Table 5: metro share of the 301 estimated against Table 1 (78.1 percent)", "78.1%",
    f"{100 * 208 / 301:.1f}%", abs(78.1 - 100 * 208 / 301) < 0.05, 28)
put("Table 4: Big Tech share of the 301 estimated against Table 1 (15.4 percent)", "15.4%",
    f"{100 * 69 / 301:.1f}%", abs(15.4 - 100 * 69 / 301) < 0.05, 27)
put("Quarters 2000Q2 to 2024Q4", 99, (2024 - 2000) * 4 + 4 - 1, (2024 - 2000) * 4 + 3 == 99, 11)
note("Treated counties", "Table 1 has 447 (PDF p. 11); Tables 3, 4, 5, 6 and B1 have 301; Table 7 has 206; "
     "Figure 2 has 442 as of 2024Q4; Table A1 has 280 with 803 adjacent controls while its text says 880 "
     "(PDF p. 46). The one stated rule is the balanced-panel drop (PDF p. 13).", 11)
note("Who is dropped", "Big Tech: 69 of 301 kept equals 15.4 percent of 447 (consistent with every Big Tech county kept); "
     "metro 208 of 301 against 78.1 percent of 447 (about 349): the drop rule removes metro and non-Big Tech "
     "counties more than others. Table 6 puts 212 of 301 in the post-2020 cohort while Table 1 gives a median "
     "entry year of 2016 for 447.", 26)

note("Controls and the county lists", "The paper counts 447 + 2,846 = 3,293 counties. The 2020 Census Gazetteer has "
     "3,143 counties in the states and DC, 3,221 with Puerto Rico. Which other codes are in is not stated.", 11)
note("Metro controls", "Table 1 gives 1.7 percent metro among 2,846 controls (about 48) and 78.1 percent of 447 treated "
     "(about 349): about 397 metro counties. The OMB list of July 2023 has 1,186 metropolitan counties without Puerto "
     "Rico (inputs/SOURCES.tsv). The metro status of the controls in the paper is not explained by that list.", 26)
note("Adjacent-county design", "The text of Appendix A has 102 treated and 880 control counties, the note of Table A1 "
     "280 and 803.", 46)

# Table 1: the difference column against treated minus control means, allowing for the rounding of each (plan, Checks)
T1 = [("Log Employment", "11.1", "8.84", "2.22"), ("Log Total Wages", "20.3", "17.9", "2.44"),
      ("Log Establishments", "8.33", "6.37", "1.96"), ("Median HH Income", "53574", "43284", "10290"),
      ("Unemployment Rate", "5.5", "5.9", "-0.4"), ("Building Permits", "1657", "205", "1452"),
      ("Residential price", "117.3", "109.7", "7.64"), ("Commercial price", "97.9", "92.5", "5.39"),
      ("Industrial price", "71.8", "65.9", "5.95"), ("Total price", "98.9", "90.5", "8.41"),
      ("Population (000s)", "436.9", "52.4", "384.6"), ("Population density", "995.7", "154.7", "841.0"),
      ("Metro County", "78.1", "1.7", "76.4")]


def half(s):
    return 0.5 * 10 ** -(len(s.split(".")[1]) if "." in s else 0)


for what, tr, co, df in T1:
    gap = float(tr) - float(co)
    put(f"Table 1 {what}: difference against treated minus control mean", df, f"{gap:.2f}",
        abs(gap - float(df)) <= half(tr) + half(co) + half(df) + 1e-9, 26)

# Electricity arithmetic (PDF pp. 9, 14)
put("100 MW for a year, in MWh", "876,000", f"{100 * 8760:,}", 100 * 8760 == 876000, 9)
put("10 MW at 50 percent for a year, in GWh", 44, round(10 * 0.5 * 8760 / 1000, 1),
    round(10 * 0.5 * 8760 / 1000) == 44, 14)
put("44 GWh as a share of 3,600 GWh", "1.2%", f"{100 * 44 / 3600:.2f}%", round(100 * 44 / 3600, 1) == 1.2, 14)

out = os.path.join(ROOT, "out", "checks.txt")
with open(out, "w") as fh:
    fh.write("Arithmetic checks on numbers printed in the paper. PDF p. n = page n of the working paper's PDF.\n")
    fh.write("verdict\twhat\tprinted\tcomputed\tpage\n")
    fh.write("\n".join(lines) + "\n")
    n_ok = sum(x.startswith("agrees") for x in lines)
    n_bad = sum(x.startswith("DIFFERS") for x in lines)
    fh.write(f"{n_ok} agree, {n_bad} differ, {sum(x.startswith('note') for x in lines)} notes\n")
print(f"{sum(x.startswith('agrees') for x in lines)} agree, {sum(x.startswith('DIFFERS') for x in lines)} differ")
