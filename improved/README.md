# Code for "The Local Economic Effects of Data Center Entry" (Yue and Zeng, 2026)

Daniel Yue and Yiyang Zeng, working paper, March 2026 (the proceedings abstract "The Local Economic Effects of AI
Data Center Entry", Academy of Management Proceedings 2026, is the same study). The authors published no code and no
data. This folder holds code written from the paper's text by an agent of the AI-economy census project on
2026-12-18. It has not been run on the paper's data: the facility records are commercial (see "Inputs and how to get them").
The full report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

PDF p. n below is page n of the PDF of the working paper. The main output is Table 3, row Log Employment: 0.0345 (s.e. 0.0100), 301 treated counties
(PDF p. 27).

## What each script does

| script | what it does | paper |
|---|---|---|
| code/dc_treatment.py | facilities to counties: first activation quarter G, Big Tech flag, cohort, first-entry MW, clustered entry within five years | PDF pp. 9-11, 18 |
| code/dc_outcomes.py | QCEW county private employment, wages and establishments (logs); SAIPE, LAUS and permits from tidy files; covariates from the Census estimates and Gazetteer | PDF pp. 10, 12 |
| code/cs_did.py | Callaway and Sant'Anna estimator: ATT(g,t) (doubly robust, outcome regression or weighting), never-treated or not-yet-treated controls, influence functions, simple and event-study aggregation, multiplier bootstrap; balanced-panel rule | PDF pp. 12-13 |
| code/table3.py | Table 3 (six outcomes) and, with --splits, the splits of Tables 4 to 7 | PDF pp. 27-29 |
| code/printed_checks.py | arithmetic checks on printed numbers (no data); writes out/checks.txt | |
| test/run_tests.py | tests on made-up files and against the R package did; writes verdicts only to test/RESULT.txt | |
| test/oracle.R | the R package did on the same made-up panel (used by run_tests.py) | |
| test/test_pipeline.py | end-to-end test of the three data scripts on made-up files in the real layouts | |

out/layout.md gives every input file and column. out/choices.tsv gives every choice the paper does not settle, with
its switch. The search for the authors' materials is described in section 2 of the report.

## How to run

Python 3 with pandas, numpy and scipy. From this folder (`improved/`):

    python3 code/dc_treatment.py aterio.csv out/treatment.csv --col-date <date column> --col-status <status column> \
        --col-operator <operator column> --col-county <county column> --col-mw <MW column>
    python3 code/dc_outcomes.py --qcew 'qcew/*.csv' --saipe saipe.csv --laus laus.csv --permits permits.csv \
        --ccest 'ccest/co-est00int-alldata-*.csv' --gazetteer 2020_Gaz_counties_national.txt --year-code <code> \
        --out-panel out/panel.csv --out-covariates out/covariates.csv
    python3 code/table3.py --panel out/panel.csv --treatment out/treatment.csv --covariates out/covariates.csv \
        --metro metro.csv --splits --out out/table3.csv
    python3 code/printed_checks.py
    python3 test/run_tests.py          # needs Rscript with the package did for the oracle checks

table3.py writes out/table3.csv, out/table3.txt (the table in the paper's layout) and, with --splits,
out/table3-splits.csv. dc_treatment.py also writes out/treatment-log.txt, which counts the facility rows not used and
why; table3.txt ends with the counties left out before the estimation. No script writes the event-study figures: call
cs_did.aggte_dynamic. The influence matrix holds one column per group-time cell: on a panel of the paper's size
(about 3,300 counties, 99 quarters, up to about 9,800 cells) that is a few hundred MB by arithmetic.

## Switches (defaults first; each is a line of out/choices.tsv)

- dc_treatment.py: --statuses active (which statuses count as activated), --undated drop|control (counties whose
  counted facilities have no usable date), --tie-rule any|largest, --last-quarter 2024Q4, and the --col-* names of the
  licensed file.
- dc_outcomes.py: --employment mean3|month3, --annual-rule repeat|interpolate, --permits-transform log1p|log, --first 2000Q2,
  --last 2024Q4, --year-code (covariate year).
- table3.py: --control never|notyet (Appendix B), --method dr|reg|ipw, --se bootstrap|analytic, --no-covariates,
  --common-sample, --metro-controls all|same.
- cs_did.att_gt: base "universal" (event studies with e = -1 as reference) or "varying"; balance True or False.

## Inputs and how to get them

- Aterio facility records: commercial (PDF p. 9). A licence from the provider is needed; the paper does
  not say whether the authors may share their extract. No public file with facility activation dates was found
  (the public county inventory that was read holds counts as of a date, not opening dates; the IM3 atlas field list was
  not read).
- QCEW, Bureau of Labor Statistics, public. Use the yearly archives
  https://data.bls.gov/cew/data/files/<year>/csv/<year>_qtrly_by_industry.zip and in each the file for industry 10
  (total, all industries). They name the establishment column qtrly_estabs_count; the reader takes both names (checked
  on the 2000 and 2023 archives). The quarterly slices
  https://data.bls.gov/cew/data/api/<year>/<quarter>/industry/10.csv start in 2014, so they do not cover the panel.
- SAIPE, Census Bureau: county median household income by year (https://www.census.gov/programs-surveys/saipe.html,
  yearly county files; not checked). Make a tidy file county_fips, year, value.
- LAUS, Bureau of Labor Statistics: county unemployment rates by month (series file la.data.64.County at
  https://download.bls.gov/pub/time.series/la/; not checked). Make a tidy file county_fips, year,
  month, value.
- Building Permits Survey, Census Bureau: county annual units authorized (https://www.census.gov/construction/bps/;
  not checked). Make a tidy file county_fips, year, value (total units).
- Covariates: Census county population estimates by age, sex and race, 2000 to 2010 intercensal files
  (co-est00int-alldata-<state>.csv, layout checked: inputs/; the total row is AGEGRP 99 there) and 2020 to 2024 files (cc-est2024-alldata-<state>.csv, layout checked:
  inputs/); the YEAR code differs by vintage (the 2020 to 2024 Delaware file has codes 1 to 6, read as the April 2020
  base and July 2020 to 2024; not checked against the file layout document). Land area: Census Gazetteer 2020 county file (fetched: inputs/).
- Metro status: OMB core-based statistical area delineation file (Census Bureau, metro and micro delineation
  files); make a tidy file county_fips, metro (1 for a county in a metropolitan statistical area).

inputs/SOURCES.tsv lists the six public files fetched (address, date, sha256); two were read and not kept. No estimate
uses them.

## Tests

test/RESULT.txt: 78 of 78 passed (69 of 18 December 2026, 9 added on 22 December 2026). The Python estimator agrees with
the R package did on ATT(g,t), their standard errors, the simple and event-study aggregates and their standard errors, and
the units kept, for six combinations of control group, method, base period and covariates. The data scripts run end to
end on made-up files in the real layouts and give back the planted treatment coding and a planted effect. Every switch
of the scripts is run once. The made-up files are deleted at the end of each run; no number from them is kept.

Limit, checked on 22 December 2026 on one made-up panel of the paper's size (six covariates, small cohorts): both programs
finish. They agree in every cohort of two or more counties and in most cohorts of one. In the other one-county cohorts the
propensity score separates the county from the controls perfectly. No finite logit fit exists there, and the
answer depends on when the fitting stops, in this code and in R. The overall effect then differs a little between the
two programs. `--method reg` uses no propensity score and does not have this problem.

## Corrections of 22 December 2026

Found in a second check. None changes a number in this folder, since the code has not been run on the paper's data.

1. The QCEW reader stopped on the yearly archives, which name the establishment column differently.
2. The establishment count of a not-disclosed QCEW cell was set to missing. BLS publishes it, so it is now kept.
3. A "#" inside a facility name or address cut the record. Dates written in more than one form were lost.
4. A county whose active facilities had no usable date became a control. It is now left out (switch --undated).
5. Rows that leave (facilities not used, counties with no outcome at all, counties left out by a switch) are now counted.
