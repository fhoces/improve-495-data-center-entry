# Improvement of "The Local Economic Effects of AI Data Center Entry" (Yue and Zeng)

Daniel Yue and Yiyang Zeng, working paper "The Local Economic Effects of Data Center Entry", March 2026 (the proceedings abstract carries the
title "The Local Economic Effects of AI Data Center Entry", Academy of Management Proceedings 2026).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from facility records to the paper's Table 3 (the effect of the first data center on county employment), with checks on
made-up files and on the arithmetic of the printed numbers. The code was not run on the authors' data (our code). Everything is in `improved/`.
It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: working paper, March 2026, 52 pages. Its proceedings abstract is at https://journals.aom.org/doi/abs/10.5465/AMPROC.2026.15909abstract.
  The authors published no code and no data. Section 2 of the report lists the places searched.
- **Facility records** (opening dates, status, operator, capacity of each data center): Aterio, a commercial provider. A licence is needed. Nothing was obtained.
- **Employment, wages and establishments** (QCEW) and **unemployment** (LAUS): Bureau of Labor Statistics, public (https://data.bls.gov/cew/, https://www.bls.gov/lau/).
- **Median household income** (SAIPE), **building permits**, **population by age, sex and race**, **land area** (Gazetteer) and the **metropolitan list**: Census Bureau, public.
  Addresses are in `improved/README.md`; the public files read for their layout are in `improved/inputs/SOURCES.tsv`, without the files.

## Running

Python 3 with pandas, numpy and scipy. The tests also need R with the package `did`. From `improved/`:

    python3 code/printed_checks.py      # arithmetic on the printed numbers, no data needed
    python3 test/run_tests.py           # made-up files, written to a temporary folder and deleted

The steps that need the facility records and the public files are in `improved/README.md`.
