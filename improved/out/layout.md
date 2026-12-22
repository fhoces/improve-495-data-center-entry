# Input layout for the code of this folder

PDF p. n = page n of the working paper's PDF (March 2026). Period code: year*4 + quarter - 1
(2000Q2 = 8001, 2024Q4 = 8099).

## Facilities (Aterio, commercial; PDF p. 9)

One row per facility. The licensed file's column names are not known here; map them with the switches of
code/dc_treatment.py.

| column (default name) | type | use |
|---|---|---|
| county_fips | text, 5 digits | county of the facility (PDF p. 9) |
| activation_date | date | first activation quarter of the county, G (PDF p. 11) |
| status | text: active, announced, under construction, canceled | which facilities count (out/choices.tsv) |
| operator | text | Big Tech flag (PDF pp. 9-10) |
| capacity_mw | number | first-entry capacity (Appendix C only, PDF p. 10) |

## QCEW (Bureau of Labor Statistics, public)

CSV files in the QCEW open-data layout, one per quarter or per year; the columns read are area_fips, own_code,
industry_code, agglvl_code, year, qtr, disclosure_code, qtrly_estabs, month1_emplvl, month2_emplvl, month3_emplvl,
total_qtrly_wages. In the yearly archives the establishment column is named qtrly_estabs_count; both names are read. Rows kept: agglvl_code 71, own_code 5, industry_code 10 (PDF p. 10). Checked against one real
file (inputs/qcew-api-2024q1-industry10.csv): 3,275 county private rows, 17 not disclosed (employment and wages are zero there,
the establishment count is published). Also read: the all-industries files of the 2000 and 2023 yearly archives (not kept).

## Tidy county files (made by the user from public files; README.md says how)

| file | columns | frequency | outcome |
|---|---|---|---|
| SAIPE median household income | county_fips, year, value (dollars) | annual | log median household income |
| LAUS unemployment rate | county_fips, year, month, value (percent) | monthly (or annual) | unemployment rate |
| Building Permits Survey | county_fips, year, value (units) | annual (or monthly) | log(1 + permits) |
| metro status | county_fips, metro (1 or 0) | fixed | metro split (PDF p. 10) |

## Covariates (PDF p. 12)

- Census Bureau county population estimates by age, sex and race ("cc-est" files): STATE, COUNTY, YEAR (a code
  that depends on the vintage), AGEGRP (total row 0 or 99 by vintage; 5 to 13 are the five-year groups 20-24 to 60-64), TOT_POP, TOT_MALE, WA_MALE,
  WA_FEMALE. Checked against the Delaware files of both vintages (inputs/): the total row is AGEGRP 99 in the 2000 to 2010 intercensal file and 0 in the 2020 to 2024 file.
- Census Gazetteer county file (tab separated): GEOID, ALAND (square metres). Checked against
  inputs/2020_Gaz_counties_national.txt.

## Sample rules (each in out/choices.tsv)

- County-quarter panel 2000Q2 to 2024Q4, 99 quarters (PDF p. 11).
- Treated: counties with a counted facility; G = quarter of first activation (PDF p. 11). Controls: counties
  that never host a data center (PDF p. 11), or not yet treated (Appendix B).
- Counties with a missing outcome in any quarter are dropped (PDF p. 13); counties treated in or before 2000Q2
  are dropped (no pre-period).
