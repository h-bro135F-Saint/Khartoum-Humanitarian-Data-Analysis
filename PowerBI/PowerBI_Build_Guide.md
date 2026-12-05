# Phase 5: Power BI Dashboard, step-by-step build guide

**Goal:** build `PowerBI/Humanitarian_Dashboard.pbix`, an interactive 4-page dashboard
(Executive Overview, Geographical, Financial & Partner, Beneficiary) on the cleaned data,
with numbers that match Phases 2 to 4 exactly.

**Time needed:** about 2 to 3 hours the first time.
**You need:** Power BI Desktop (free, from the Microsoft Store or microsoft.com/power-bi), Windows.

| File in `PowerBI/` | What it is |
|---|---|
| `prepare_powerbi_data.py` | Builds the 7 model tables in `Data/` from `Dataset/Cleaned_Dataset.csv` and checks totals |
| `Data/*.csv` | The star-schema tables Power BI loads (already generated) |
| `Power_Query_Load.m` | Power Query code that loads each table with the right data types |
| `Dashboard_Measures.dax` | 46 DAX measures, each with its expected value |
| `Khartoum_Theme.json` | Colours and fonts (same blue as the Python charts) |
| `validate_dashboard_numbers.py` / `Dashboard_Validation.xlsx` | Expected value of every visual, for checking the dashboard |
| `make_dashboard_previews.py` | Draws the page previews in `Images/Dashboard_Screenshots/` |

The previews `Images/Dashboard_Screenshots/Preview_Page1..4*.png` show the target layout with the real numbers. Use them as your blueprint.

---

## Step 1. Refresh the model tables (optional)
They are already in `PowerBI/Data/`. To rebuild them after any change to the cleaned data:
```powershell
cd Khartoum_Humanitarian_Data_Analysis
.venv\Scripts\activate
python PowerBI\prepare_powerbi_data.py
python PowerBI\validate_dashboard_numbers.py
```
Expected last lines: `All validation checks passed.` and `All cross-checks passed.`

## Step 2. Load the data
1. Open Power BI Desktop > **Blank report**. Save it at once as `PowerBI\Humanitarian_Dashboard.pbix`.
2. **File > Options > Current file > Regional settings**: set Locale for import to **English (United States)** (so dates and decimals read correctly).
3. **Home > Get data > Text/CSV**, pick `PowerBI\Data\fact_responses.csv` > **Transform Data**. Repeat for the other 6 files (or use **Folder** and pick each file).
4. In Power Query check the types against `Power_Query_Load.m` (dates = Date, money = Fixed decimal, counts = Whole number, flags = True/False). The fastest way: create a text parameter `DataFolder` and paste each block from `Power_Query_Load.m` into a Blank Query (instructions at the top of the file).
5. Check the row counts at the bottom of Power Query: fact_responses 368, fact_sector_budget 296, dim_locality 8, dim_partner 18, dim_service_type 9, dim_status 4, dim_date 550.
6. **Close & Apply**.

*Alternative:* read `khartoum.*` tables straight from the Phase 4 PostgreSQL database (Option B at the bottom of `Power_Query_Load.m`).

## Step 3. Build the model (Model view)
Create these relationships (drag the field from the fact to the dimension). All are **Many-to-one, Single direction, Active**:

| From (many) | To (one) |
|---|---|
| fact_responses[locality_id] | dim_locality[locality_id] |
| fact_responses[partner_id] | dim_partner[partner_id] |
| fact_responses[service_type_id] | dim_service_type[service_type_id] |
| fact_responses[status] | dim_status[status] |
| fact_responses[start_date] | dim_date[date] |
| fact_sector_budget[response_key] | fact_responses[response_key] |

Then:
- Delete any relationship Power BI created by itself that is not in this list.
- Select `dim_date` > **Table tools > Mark as date table** > column `date`.
- Sort columns (select column > **Column tools > Sort by column**): `dim_date[year_month_label]` by `year_month_sort`, `dim_date[month_name]` by `month_num`, `dim_status[status]` by `status_order`.
- Hide from report view: all `_id` columns in the fact table, `response_key` in fact_sector_budget, `year_month_sort`, `status_order`.
- Set `dim_locality[latitude]`/`[longitude]` Data category to Latitude/Longitude (only needed for the optional map).

Why a star schema: each activity is stored once in the fact table, so funding and beneficiaries are summed once, and every slicer (year, locality, partner, service) filters all visuals the same way. This is the "avoid double counting" rule from the plan.

## Step 4. Add the measures
1. **Home > Enter data**, name the table `_Measures`, **Load**.
2. Select `_Measures` > **New measure**, paste one measure from `Dashboard_Measures.dax`, press Enter, and set its format (written under each measure). Repeat for all.
3. Delete `Column1`. `_Measures` moves to the top of the Data pane.
4. Quick check: put `Total Activities`, `Total Funding`, `Total Beneficiaries`, `Activity Completion Rate` in a table visual: **368, $3,299,265, 1,159,576, 92.4%**.

## Step 5. Apply the theme and page setup
- **View > Themes > Browse for themes** > `Khartoum_Theme.json`.
- Every page: canvas 16:9 (1280 x 720), page background light grey (comes with the theme).
- Slicer row at the top of page 1: `dim_date[year]`, `dim_date[year_quarter]`, `dim_locality[locality]`, `dim_partner[partner]`, `dim_service_type[service_type]` (style **Dropdown**). Copy them to the other pages and choose **Sync** when asked (or **View > Sync slicers**), so a selection follows you across pages.
- Page title as a text box (18 pt bold), with a one-line subtitle.

## Step 6. Build the four pages

Layout on every page (see the previews): title and slicers at the top, a row of 4 cards, then 4 visuals in a 2 x 2 grid.
Card formatting: callout value 26 pt, category label off, add the label as the card title, and add the explanatory line as a **subtitle** (Format > General > Title > Subtitle).

### Page 1: Executive Overview
| Visual | Type | Fields | Notes |
|---|---|---|---|
| Total Activities | Card | `Total Activities` | subtitle "64 in 2023, 293 in 2024, 11 undated" |
| Total Beneficiaries | Card | `Total Beneficiaries` | display units Millions, 2 decimals; subtitle "As reported by 48% of activities; 0.65M excl. 11 extreme counts" |
| Total Funding | Card | `Total Funding` | Millions, 2 decimals |
| Activity Completion Rate | Card | `Activity Completion Rate` | subtitle from `Open Activities` |
| Activities by year | Clustered column | X: `dim_date[year]`, Y: `Total Activities` | Data labels on. The (Blank) column = 11 activities with no start date: keep it and rename it in the tooltip, or filter it out and say so in the subtitle |
| Activities by locality | Clustered bar | Y: `dim_locality[display_name]`, X: `Total Activities` | sort descending by value |
| Service distribution | Clustered bar | Y: `dim_service_type[service_type]`, X: `Total Activities`; tooltip `% of Activities` | sort descending |
| Activity status | Clustered bar | Y: `dim_status[status]`, X: `Total Activities` | Format > Bars > Colors > fx: Done #0AAC23, Ongoing #FBB315, Waiting #F18A59, Stuck #DC3C3D; labels show count and % |

### Page 2: Geographical Analysis
| Visual | Type | Fields |
|---|---|---|
| Cards | Card | `Localities Reached` (8 incl. Workgroups); top and lowest locality by funding (use Top N filter = 1 on a card with `dim_locality[locality]`, by `Total Funding`; for lowest, Bottom 1 and filter locality_type = Locality); `Avg Funding per Locality` for the average ($469,518) |
| Activities by locality | Clustered bar | `display_name`, `Total Activities` |
| Funding by locality | Clustered bar | `display_name`, `Total Funding`; tooltip `% of Funding`, `Avg Funding per Activity` |
| Beneficiaries by locality | Clustered bar | `display_name`, `Beneficiaries excl. Extreme Counts`; tooltip `Total Beneficiaries`, `Beneficiary Reporting Rate` |
| Services by locality | Matrix | Rows `dim_locality[locality]`, Columns `dim_service_type[service_type]`, Values `Total Activities`; Cell elements > Background color > Gradient (#CCE3FD to #0F4A96). Empty cells are the coverage gaps (WASH missing in 5 localities) |
| *(optional)* Map | Azure Map / Map | Latitude, Longitude from dim_locality, bubble size `Total Funding`. Coordinates are approximate centres; Workgroups has none. Maps may be turned off by your organisation; the bar charts carry the same information |

### Page 3: Financial & Partner Analysis
| Visual | Type | Fields |
|---|---|---|
| Cards | Card | `Total Funding`; `Avg Funding per Activity` (subtitle `Median Grant`); top 3 partners' share (`% of Funding` with partner Top N = 3 filter); `Open Funding` |
| Funding by partner | Clustered bar (tall, left half) | `dim_partner[partner]`, `Total Funding`; tooltip `Partner Cumulative Share`, `Partner Funding Rank`. Optional Pareto: Line and clustered column chart with `Partner Cumulative Share` as the line on a **% axis only if** you show it as a separate chart (do not mix $ and % on two axes) |
| Funding by service category | Clustered bar | `service_type`, `Total Funding`, labels with `% of Funding` |
| Activities by partner | Clustered bar | `partner`, `Total Activities`, Top N = 10 |
| Average funding per activity | Clustered bar | `service_type` (or `partner`), `Avg Funding per Activity` |

### Page 4: Beneficiary Analysis
Only 23 of 368 activities report any gender/age split, and only 17 add up (men + women + under-18 = total). The cards therefore use the **consistent split** measures, and show the all-reported figure in the subtitle. Male/Female are adults; children are in Under-18.

| Visual | Type | Fields |
|---|---|---|
| Male beneficiaries (adults) | Card | `Adult Men (Consistent Split)` = 17,404; subtitle "All reported: 67,965 (23 activities)" from `Male Beneficiaries (Adults)` |
| Female beneficiaries (adults) | Card | `Adult Women (Consistent Split)` = 20,764; subtitle with `Female Beneficiaries (Adults)` = 34,713 |
| Under-18 beneficiaries | Card | `Children (Consistent Split)` = 21,650; subtitle with `Under-18 Beneficiaries` = 27,772 |
| Total beneficiaries | Card | `Total Beneficiaries`; subtitle `Data Coverage Note` |
| Gender and age split | Clustered bar, 3 bars | Values `Adult Men (Consistent Split)`, `Adult Women (Consistent Split)`, `Children (Consistent Split)` (no axis field). Colours #257DE0 / #F47230 / #00B894; labels with `% Adult Men` etc. |
| Beneficiaries by locality | Clustered bar | `display_name`, `Beneficiaries excl. Extreme Counts` |
| Beneficiaries by service | Clustered bar | `service_type`, `Beneficiaries excl. Extreme Counts` |
| Reporting coverage | Clustered bar | `display_name`, `Beneficiary Reporting Rate` (shows how complete the beneficiary data is) |
Add a text box: "Beneficiary figures are as reported by partners and can include people reached more than once. 11 extreme counts are excluded from the charts."

### Extra (recommended): Activity details drill-through
New page `Activity Details`, a table with `response_id`, locality, partner, service, status, start/end date, `total_cost_usd`, `beneficiaries`, `purpose`, `achievements`. Add `dim_locality[locality]`, `dim_partner[partner]` and `dim_service_type[service_type]` to **Drill through**. Then right-click any bar > Drill through > Activity Details.

## Step 7. Validate the dashboard (do not skip)
Open `PowerBI/Dashboard_Validation.xlsx`.
1. **No slicers:** every card and bar must match sheet *Measures* (column "As shown in Power BI") and the page sheets (P1 to P4).
2. **With slicers:** set each scenario on sheet *Scenarios (slicers)* (for example Year = 2024, Locality = Karari, Partner = IRC) and compare the 8 headline measures.
3. Totals must agree with SQL (`SQL/SQL_Analysis_Results.md`, Q00 to Q07) and Python (Phase 3).
If a number differs: check relationships (Step 3), that `beneficiary_outlier` loaded as True/False, and that the Locale was English (United States).

## Step 8. Screenshots for the portfolio
For each page: **File > Export > Export to PDF**, or Windows **Snipping Tool**, saved as
`Images/Dashboard_Screenshots/Page1_Executive_Overview.png` (and Page2 to Page4). Then the `Preview_*.png` files can be deleted.

## Design choices (and why)
- One blue for single-series bars; colour only where it carries meaning (status, gender/age groups).
- Bars sorted by value, data labels instead of axis gridlines.
- No dual-axis charts; amounts and percentages go in separate visuals or tooltips.
- Blanks are never shown as zero: averages and rates are computed on activities that report the value, and every coverage gap is stated on the page.
