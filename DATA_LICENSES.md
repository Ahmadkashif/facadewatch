# Data sources and terms

The MIT licence covers the code only.

| File | Dataset | Columns fetched |
|---|---|---|
| `facades.csv` | [DOB NOW: Safety Facades Compliance Filings](https://data.cityofnewyork.us/d/xubg-57si) | filing and control numbers, filing type, cycle, building number, borough, block, lot, dates, statuses, penalty amounts, wall types and materials |
| `lots.csv` | [Primary Land Use Tax Lot Output (PLUTO)](https://data.cityofnewyork.us/d/64uk-42ks), version 26v3, only lots with `numfloors >= 5` | borough code, block, lot, year built, year altered, floors, homes, building area and class, landmark |

- **Publisher:** New York City Department of Buildings (filings) and Department of City Planning (PLUTO), through NYC Open Data.
- **Version:** as published on 2026-12-31. 88,224 filing rows and 42,587 lots.
- **How fetched:** 2026-12-31, one request per file to the documented API (`https://data.cityofnewyork.us/resource/<id>.csv` with `$select`, `$where` and `$limit=200000`), with a generic client name. Owner names, inspector names and street addresses were not fetched. Penalty amounts were fetched but are not used, because they may have been set later.
- **Terms:** the dataset pages show no licence. New York City Administrative Code 23-502(d) says: "Such public data sets shall be made available without any registration requirement, license requirement or restrictions on their use provided that the department may require a third party providing to the public any public data set, or application utilizing such data set, to explicitly identify the source and version of the public data set, and a description of any modifications made to such public data set." Read 2026-12-31 in an unofficial copy at https://nyc-laws.readthedocs.io/en/latest/nycadmincode/t23/c05/
- **Changes made:** filings were joined by building number into one row per repaired building and cycle, with its lot's details.
- **In this repo:** no records. `model.json` holds the trees and `results.json` holds summary scores. The buildings in the demo are made up.

The City of New York does not endorse this project.
