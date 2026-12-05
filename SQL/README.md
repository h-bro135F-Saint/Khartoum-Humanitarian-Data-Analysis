# Phase 4: SQL Analysis (PostgreSQL)

## Files
| File | Purpose |
|---|---|
| `01_Create_Tables.sql` | Creates schema `khartoum`: staging table, dimensions (locality, partner, service type), fact table, sector budget table, indexes |
| `02_Load_Data.sql` | Loads `Dataset/Cleaned_Dataset.csv` into the staging table with `\copy` |
| `03_Build_Star_Schema.sql` | Fills dimensions and facts, unpivots sector budgets, creates view `v_responses`, runs validation checks |
| `SQL_Analysis.sql` | 19 analysis queries (Q00 to Q18) answering the business questions |
| `SQL_Analysis_Results.md` | Every query with its output as returned by PostgreSQL 16, plus interpretation |
| `run_all.bat` | Runs scripts 01 to 03 and the analysis from a Windows command prompt |

## Data model
```
dim_locality ─┐
dim_partner ──┼──< fact_responses >── fact_sector_budget (one row per sector line)
dim_service_type ┘
v_responses = fact_responses joined to all dimensions (used by every query and by Power BI)
```

## Setup on Windows
1. Install PostgreSQL 16 or later from https://www.postgresql.org/download/windows/ (keep pgAdmin and Command Line Tools ticked). Remember the password you set for the `postgres` user.
2. Add psql to PATH (optional): `C:\Program Files\PostgreSQL\16\bin`.
3. Create the database, either in pgAdmin (right-click Databases > Create > Database, name `khartoum_humanitarian`) or:
   ```
   psql -U postgres -c "CREATE DATABASE khartoum_humanitarian;"
   ```

## Option A: psql (recommended)
Open a command prompt **in the project root folder** (the folder that contains `Dataset` and `SQL`), then:
```
psql -U postgres -d khartoum_humanitarian -f SQL/01_Create_Tables.sql
psql -U postgres -d khartoum_humanitarian -f SQL/02_Load_Data.sql
psql -U postgres -d khartoum_humanitarian -f SQL/03_Build_Star_Schema.sql
psql -U postgres -d khartoum_humanitarian -f SQL/SQL_Analysis.sql
```
Or simply double-click / run `SQL\run_all.bat` from the project root.

## Option B: pgAdmin only
1. Open the Query Tool on `khartoum_humanitarian`, open `01_Create_Tables.sql`, press F5.
2. `\copy` is a psql command and does not run in the Query Tool. Instead, right-click table `khartoum > Tables > stg_responses` > **Import/Export Data**: Import, file `Dataset/Cleaned_Dataset.csv`, format csv, Header on, encoding UTF8.
3. Run `03_Build_Star_Schema.sql`, then `SQL_Analysis.sql` (run each query by selecting it and pressing F5). Each query starts with `SET search_path TO khartoum;` at the top of the file, so run that line first.

## Expected validation (end of script 03)
368 staging rows, 368 fact rows, 8 localities, 18 partners, total cost $3,299,265.29 in both staging and fact tables, 296 sector budget lines.

## SQL techniques covered
Joins and a view, GROUP BY / HAVING, subqueries (including in HAVING), CTEs, CASE WHEN, FILTER, window functions (LAG, RANK, ROW_NUMBER, running SUM, moving average), ROLLUP, CROSS JOIN with NOT EXISTS, PERCENTILE_CONT, CORR, LATERAL VALUES unpivot.
