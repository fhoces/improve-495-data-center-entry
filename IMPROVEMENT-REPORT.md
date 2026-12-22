# Improvement report: The Local Economic Effects of Data Center Entry

| | |
|---|---|
| Study | The Local Economic Effects of AI Data Center Entry (title of the proceedings abstract; the working paper is titled The Local Economic Effects of Data Center Entry) |
| Authors | Daniel Yue and Yiyang Zeng, 2026 |
| Version used | Working paper, March 2026, 52 pages. The published abstract is at https://journals.aom.org/doi/abs/10.5465/AMPROC.2026.15909abstract |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code written by the census project, not run on the study's data; mark "our code" |
| Date | 18 December 2026 (searches, code, checks); 22 December 2026 (second check, corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second check, corrections, report), under the census project's improvement protocol |
| Cost | 13.67 dollars at API list prices: 11.14 for the plan, code and checks of 18 December and 2.53 for the second check of 22 December |

## 1. Summary
The paper estimates what happens to a US county after its first data center opens. Its main result is a rise in private
employment of about 3.5 percent (Table 3, PDF p. 27: 0.0345, standard error 0.0100, 301 treated counties). The authors
published no code and no data. This work adds Python code from the facility records to Table 3, which moves the
study from 3 to 4 of 7: code now exists, though it cannot be run without the commercial facility records.

## 2. What the authors published
The paper only. It has no data or code availability statement. Places searched on 18 December 2026:

- GitHub: four searches on the title and the data, no result. Both authors have accounts. All their repositories were
  listed. The paper is listed on their sites, with no link to code or data.
- Both authors' web pages, the faculty page and news page of the Scheller College of Business, the Georgia Tech news
  page, and the authors' article in The Conversation: no code or data link.
- OSF, Harvard Dataverse and Zenodo: no deposit.
- openICPSR: the search page answered with an error, so it was not searched.
- The proceedings page: the abstract only.
- The working paper's archive page: not opened, under the project's rules. A code or data link there would not be known.

## 3. What was improved
- `code/dc_treatment.py` turns facility records into one row per county: the quarter of the first activation, whether the
  first operator is one of the six Big Tech firms, the entry cohort, and later entries within five years.
- `code/dc_outcomes.py` builds the six outcomes by county and quarter, and the six covariates, from public files.
- `code/cs_did.py` is the Callaway and Sant'Anna estimator: effects by cohort and quarter, their average, event-study
  averages and standard errors.
- `code/table3.py` prints Table 3 in the paper's layout and, on request, the splits of Tables 4 to 7.
- `code/printed_checks.py` checks the arithmetic of the numbers printed in the paper.

## 4. How it was checked
All checks were run by the census project's agents. No check uses the study's data, so no result here can be compared
with the 0.0345 of Table 3.

- **Re-run of the first build: passed.** On 22 December 2026 the code of 18 December gave the same output files.
- **Estimator against the R package did, on made-up data: passed** in six combinations of options (cohort effects,
  averages, standard errors, units kept).
- **The same comparison on a made-up panel of the paper's size: fell short in part.** The two programs agree in every
  cohort of two or more counties. They differ in some cohorts of one county, where the propensity score separates that county
  from the controls perfectly and no finite logit fit exists. The overall effect then differs a little. The option
  `--method reg` avoids the problem.
- **All tests on made-up files: 78 of 78 passed.** Nine were added at the second check. Each of the nine fails on the
  first version of the code.
- **Reading real public files: passed.** The employment reader was run on the 2000 and 2023 archives of the Bureau of
  Labor Statistics, for its layout only.
- **Arithmetic on printed numbers: 80 of 87 agree.** All 18 intervals of Tables 3, A1 and B1 equal the estimate plus or
  minus 1.96 standard errors, and the difference column of Table 1 holds. The seven that differ:

| Item | Printed | Compared with |
|---|---|---|
| Wages, percent effect | 5.0 | 5.1, the exact change from 0.0496 |
| Establishments, percent effect | 4.7 | 4.8, the exact change from 0.0467 |
| Building permits, percent effect | 16 | 18, the exact change from 0.1613 |
| Treated counties, Table 7 against Table 3 | 301 | 206 |
| Metro share of treated counties, Table 1 against Figure 2 | 78.1% | 78.7% |
| Metro share, Table 1 against Table 5 | 78.1% | 69.1% |
| Big Tech share, Table 1 against Table 4 | 15.4% | 22.9% |

**Corrected on 22 December 2026.** The employment reader stopped on the yearly archives, the only files that cover 2000
to 2013. It also dropped establishment counts that are published. The facility reader cut records at a "#" and lost dates
written in a second form. A county whose active facilities had no usable date was used as a control. Rows that leave
the sample were not all counted.

## 5. What it does not do
- It does not reproduce Table 3 or any other estimate of the paper.
- It does not explain why 447 treated counties (Table 1) become 301 (Table 3). The paper gives one rule, that counties are
  dropped to balance the panel (PDF p. 13).
- It does not cover the electricity prices (Table 8), the adjacent-county design (Appendix A) or the splits by size,
  population and rural-urban code (Appendix C). The event-study averages are coded, but no script draws the figures.
- It does not settle the metro status of the controls. Table 1 gives 1.7 percent metro among 2,846 controls, so about 397
  metro counties in all. The federal list of July 2023 has 1,186 outside Puerto Rico.

## 6. Choices the paper does not state
All 40 choices are in `out/choices.tsv`, with the place in the paper and the reason. A few follow the paper directly. The
ones that matter most:

- Estimator with covariates: doubly robust, the default of the R package. Switch: `--method`.
- Standard errors: a bootstrap by county, the default of the R package. Switch: `--se`.
- Year of the covariates: one fixed year, 2000 suggested. Switch: `--year-code`.
- Annual series (income, permits) in a quarterly panel: the annual value in each quarter. Switch: `--annual-rule`.
- Facilities that count: status "active" only. Switch: `--statuses`.
- A county whose active facilities have no usable date: left out. Switch: `--undated`.
- Balanced panel: one for each outcome. Switch: `--common-sample` for one sample for all six.

## 7. How to get the data
- Facility records: Aterio, a commercial provider. A licence is needed. The paper does not say whether the authors may
  share their extract. No public file with the opening dates of facilities was found. Nothing was obtained.
- Employment, wages and establishments (QCEW) and unemployment (LAUS): Bureau of Labor Statistics, public.
- Median household income (SAIPE), building permits, population by age, sex and race, and land area: Census Bureau, public.
- Metro status: the federal list of metropolitan areas, public.

`README.md` gives the addresses. A few public files were read to check their layouts, and none is included here. The full
public series were not downloaded.

Whoever runs the code on the facility records can compare with 0.0345 (standard error 0.0100) for 301 treated counties.

## 8. How to run it
Python 3 with pandas, numpy and scipy. Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4 and scipy 1.13.1. The tests
also need R (4.4.0) with the package did (2.3.0).

From the folder `improved/`:

```
python3 code/dc_treatment.py facilities.csv out/treatment.csv
python3 code/dc_outcomes.py --qcew 'qcew/*.csv' --saipe saipe.csv --laus laus.csv --permits permits.csv \
    --ccest 'ccest/*.csv' --gazetteer 2020_Gaz_counties_national.txt --year-code 1 \
    --out-panel out/panel.csv --out-covariates out/covariates.csv
python3 code/table3.py --panel out/panel.csv --treatment out/treatment.csv --covariates out/covariates.csv \
    --metro metro.csv --splits --out out/table3.csv
python3 code/printed_checks.py
python3 test/run_tests.py
```

The first three need the data. The last two run without them.

## 9. Files
Everything is in `improved/`: `README.md`; `code/`, the five scripts; `out/`, the input layout, the choices and the
arithmetic checks; `test/`, the tests, the R comparison script and their result; `inputs/`, the list of public files read, without
the files. The authors published no code or data, so nothing of theirs is included.
