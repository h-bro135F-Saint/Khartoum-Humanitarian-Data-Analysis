# Khartoum State Humanitarian Response Data Analysis (2023–2024)

Portfolio project analysing 2023–2024 humanitarian response activities in Khartoum State, Sudan, with Python, SQL (PostgreSQL) and Power BI.

## Progress
| Phase | Deliverable | Status |
|---|---|---|
| 1. Data Understanding | `Python/01_Data_Understanding.ipynb`, `Reports/Phase1_Data_Profile.xlsx` | Done, validated |
| 2. Data Cleaning | `Python/02_Data_Cleaning.ipynb`, `Dataset/Cleaned_Dataset.xlsx` (+ `.csv`), `Reports/Data_Quality_Report.xlsx` | Done, validated |
| 3. Exploratory Data Analysis | `Python/03_Exploratory_Data_Analysis.ipynb`, `Reports/EDA_Summary_Tables.xlsx`, `Images/Phase3/` | Done, validated |
| 4. SQL Analysis | `SQL/SQL_Analysis.sql` (PostgreSQL), `SQL/SQL_Analysis_Results.md`, setup in `SQL/README.md` | Done, validated |
| 5. Power BI Dashboard | `PowerBI/` model data, DAX, theme, build guide, `Dashboard_Validation.xlsx`; `Humanitarian_Dashboard.pbix` built in Power BI Desktop | Materials done and validated; .pbix to build |
| 6. Advanced Analysis | `Python/04_Advanced_Analysis.ipynb`, `Reports/Advanced_Analysis_Tables.xlsx`, `Images/Phase6/` | Done, validated |
| 7. Final Report | `Reports/Final_Analysis_Report.pdf` (21 pages, built by `Python/build_final_report.py`) | Done, validated |

## Setup (Windows + VS Code)
```powershell
cd Khartoum_Humanitarian_Data_Analysis
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Open the folder in VS Code, install the **Python** and **Jupyter** extensions, open `Python/01_Data_Understanding.ipynb`, pick the `.venv` kernel (top right) and choose **Run All**.

## Phase 1 key facts
- 523 rows × 26 bilingual columns, but only **368 real responses** (152 empty template rows, 3 stub rows).
- Jul 2023 – Nov 2024; 7 localities + statewide Workgroups; 18 partners and 9 service types after spelling fixes.
- Beneficiaries missing for 50% of responses; gender/age split for only 22 (6%), where Male/Female appear to be adults only.
- 3 reused Response IDs, 5 impossible end dates, 11 extreme beneficiary counts, 25 budgets whose sector lines don't sum to total cost.

## Phase 2 key facts
- 368 responses × 49 columns; 155 empty/stub rows removed (copies kept in the quality report).
- 9 service types, 18 partners after spelling fixes; under-18 converted to numbers; 5 impossible end dates corrected and flagged.
- Total funding identical before and after cleaning: $3,299,265.
- No imputation: missing stays missing; 0 beneficiaries treated as not reported; 61 responses carry a review flag.
- Confirmed by the project owner: amounts in USD; Male/Female = adults (Male + Female + Under-18 = total in 17 of 22 rows).

## Phase 3 key findings
- 2024 vs 2023: 4.6x responses (64 to 293), 5.3x funding ($0.52M to $2.75M), partners 9 to 17; Apr-Oct 2024 = 72% of dated funding.
- Khartoum leads (61 responses, $535K, 144K beneficiaries); Karari is lowest on every measure.
- Food Security + Flexible Grants = 62% of responses and 78% of funding; WASH reached only Bahri and Omdurman.
- IRC, NRC and Loc Hub provide 61% of funding; 92% of responses completed; DKH's $224K all still ongoing.
- 1.16M beneficiaries recorded (0.65M excluding 11 extreme counts) by 48% of responses; adult men/women/children split only for 17 protection-type responses (29% / 35% / 36%).

## Phase 4 key findings (PostgreSQL)
- Star schema (3 dimensions, fact table, sector budget lines, view `v_responses`) rebuilt from the cleaned CSV; all totals reconcile with Phase 2 and 3 ($3,299,265.29; 368 responses).
- 19 queries using CTEs, window functions, ROLLUP, PERCENTILE_CONT, CORR and NOT EXISTS gap checks. See `SQL/SQL_Analysis_Results.md`.
- Health is 12.5% of activities but 4.0% of funding; Karari, Bahri and Jabel Awlia fall below average locality funding.
- 28 activities are not done, led by DKH's $224K of ongoing grants and long-open NRC and IRC grants in Ombada.
- IRC has $297K of completed work without a full report; duration has no link to grant size (correlation -0.07).

## Phase 5 Power BI dashboard
- Star-schema model (fact_responses, fact_sector_budget, 5 dimensions) in `PowerBI/Data/`, built by `PowerBI/prepare_powerbi_data.py` and identical to the PostgreSQL tables.
- 46 DAX measures (`PowerBI/Dashboard_Measures.dax`), Power Query load code, theme, and a step-by-step guide (`PowerBI/PowerBI_Build_Guide.md`) for the 4 pages: Executive Overview, Geographical, Financial & Partner, Beneficiary.
- `PowerBI/Dashboard_Validation.xlsx` gives the expected value of every visual, with and without slicers.
- Page previews with the real numbers: `Images/Dashboard_Screenshots/Preview_Page*.png`.
- The beneficiary page uses the 17 activities with a consistent gender/age split (adult men 17,404, adult women 20,764, children 21,650); all-reported sums are shown as context because one male-only count and 5 inconsistent rows distort them.

## Phase 6 key findings (advanced analysis)
- **Karari has the lowest recorded assistance** (composite index 0.70 vs Khartoum 0.95), with Ombada second; the gap is mostly recorded beneficiaries and reporting, not funding.
- Funding and reported beneficiaries are only loosely linked (Spearman 0.43) and not at all for Food Security (0.02), pointing to inconsistent beneficiary counting.
- **$1.63 per recorded beneficiary** overall (bootstrap 95% interval $1.37 to $1.94); WASH, Services and Health under $1, Protection about $7.70. Localities cannot be ranked on this measure.
- Food Security, Flexible Grants and Health are the high-activity services (75% of activities); location quotients show WASH only in Bahri and Omdurman and little Health in Khartoum and Jabel Awlia.
- Partner scorecard: NPA, Core, DRC and Adeela score highest; NRC lowest (10 activities open about 400 days, 16% beneficiary reporting).
- Duration explains about 1% of grant size; the partner explains 48% and the service 17%.

## Phase 7 final report
- `Reports/Final_Analysis_Report.pdf`: 21-page A4 report with the 14 planned sections (executive summary, background, dataset, cleaning, EDA, activities, geography, finance, partners, beneficiaries, key findings, recommendations, limitations, conclusion), a contents page and PDF bookmarks.
- Every table is recomputed from `Dataset/Cleaned_Dataset.csv` and `Reports/Advanced_Analysis_Tables.xlsx`; the script asserts the key totals (368 activities, $3,299,265.29, 1,159,576 / 650,856 beneficiaries, 340 completed, 17 consistent gender splits) before building.
- Rebuild with `python Python/build_final_report.py` (needs `reportlab` and `pillow`; uses Arial on Windows).
- Main recommendations: make beneficiary reporting with a gender and age split mandatory, prioritise Karari and Ombada, close the WASH gap, follow up the 28 open activities ($345,625), and broaden the partner base.

