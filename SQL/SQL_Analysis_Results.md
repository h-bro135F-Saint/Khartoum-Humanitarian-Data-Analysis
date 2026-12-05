# Phase 4: SQL Analysis Results (PostgreSQL)

All queries in `SQL_Analysis.sql` were run on PostgreSQL 16 against the database built by scripts 01 to 03. Each section shows the business question, the SQL techniques used, the result as returned by PostgreSQL, and the interpretation. Amounts are USD; Male/Female beneficiaries are adults.

**Cross-check with Phase 3:** every total below (activities, funding, beneficiaries, partner and locality figures) matches the Python results.

## Q00. Data validation before analysis
**Question:** Do the loaded data match Phase 2 (368 responses, $3,299,265.29, 18 partners, 8 localities)?  
**Techniques:** aggregates, FILTER, subquery

```sql
-- Q00 | Data validation before analysis | aggregates, FILTER, subquery
-- Do the loaded data match Phase 2 (368 responses, $3,299,265.29, 18 partners, 8 localities)?
SELECT COUNT(*)                                          AS responses,
       COUNT(DISTINCT locality_id)                       AS localities,
       COUNT(DISTINCT partner_id)                        AS partners,
       COUNT(DISTINCT service_type_id)                   AS service_types,
       SUM(total_cost_usd)                               AS total_cost_usd,
       COUNT(*) FILTER (WHERE total_cost_usd IS NULL)    AS responses_without_cost,
       COUNT(*) FILTER (WHERE start_date IS NULL)        AS responses_without_start_date,
       COUNT(beneficiaries)                              AS responses_reporting_beneficiaries,
       (SELECT COUNT(*) FROM fact_responses WHERE end_date < start_date) AS end_before_start
FROM fact_responses;


/* ---------------------------------------------------------------------
   PART 1. KEY ANALYSIS
   --------------------------------------------------------------------- */
```

**Result (1 rows):**

|   responses |   localities |   partners |   service_types |   total_cost_usd |   responses_without_cost |   responses_without_start_date |   responses_reporting_beneficiaries |   end_before_start |
|------------:|-------------:|-----------:|----------------:|-----------------:|-------------------------:|-------------------------------:|------------------------------------:|-------------------:|
|         368 |            8 |         18 |               9 |      3.29927e+06 |                       22 |                             11 |                                 177 |                  0 |

**Interpretation:** The database matches Phase 2 exactly: 368 responses, 8 localities, 18 partners, 9 service types, $3,299,265.29. 22 responses have no cost, 11 no start date, 177 report beneficiaries, and no end date falls before its start date.

## Q01. Activities by locality
**Question:** Which localities had the most recorded humanitarian activities and funding?  
**Techniques:** SELECT, JOIN, GROUP BY, ORDER BY, aggregates

```sql
-- Q01 | Activities by locality | SELECT, JOIN, GROUP BY, ORDER BY, aggregates
-- Which localities had the most recorded humanitarian activities and funding?
SELECT l.locality,
       COUNT(*)                                  AS activities,
       SUM(f.total_cost_usd)                     AS funding_usd,
       ROUND(AVG(f.total_cost_usd), 0)           AS avg_grant_usd,
       COUNT(DISTINCT f.partner_id)              AS partners,
       COUNT(DISTINCT f.service_type_id)         AS service_types
FROM fact_responses f
JOIN dim_locality l ON l.locality_id = f.locality_id
GROUP BY l.locality
ORDER BY activities DESC;
```

**Result (8 rows):**

| locality    |   activities |   funding_usd |   avg_grant_usd |   partners |   service_types |
|:------------|-------------:|--------------:|----------------:|-----------:|----------------:|
| Khartoum    |           61 |        535406 |            8777 |         15 |               7 |
| East Nile   |           55 |        508436 |            9415 |         16 |               8 |
| Bahri       |           51 |        447053 |            8766 |         15 |               9 |
| Jabel Awlia |           51 |        459280 |            9005 |         15 |               8 |
| Ombada      |           51 |        475684 |            9910 |         13 |               8 |
| Omdurman    |           49 |        486171 |           12154 |         13 |               9 |
| Karari      |           43 |        374598 |           10406 |         14 |               8 |
| Workgroups  |            7 |         12637 |            2527 |          2 |               2 |

**Interpretation:** Khartoum has the most activities (61) and funding ($535K). Omdurman has the largest average grant ($12.2K). Karari has the fewest activities (43). Bahri and Omdurman are the only localities that received all 9 service types.

## Q02. Activities by year with growth
**Question:** How did activities and funding change between 2023 and 2024?  
**Techniques:** CTE, window function (LAG), WHERE

```sql
-- Q02 | Activities by year with growth | CTE, window function (LAG), WHERE
-- How did activities and funding change between 2023 and 2024?
WITH yearly AS (
    SELECT year,
           COUNT(*)                     AS activities,
           SUM(total_cost_usd)          AS funding_usd,
           COUNT(DISTINCT partner_id)   AS partners,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_cost_usd) AS median_grant_usd
    FROM fact_responses
    WHERE start_date IS NOT NULL                     -- 11 undated responses excluded
    GROUP BY year
)
SELECT year, activities, funding_usd, partners, median_grant_usd,
       ROUND(activities::NUMERIC / LAG(activities) OVER (ORDER BY year), 1)  AS activities_growth_x,
       ROUND(funding_usd / LAG(funding_usd) OVER (ORDER BY year), 1)        AS funding_growth_x
FROM yearly
ORDER BY year;
```

**Result (2 rows):**

|   year |   activities |      funding_usd |   partners |   median_grant_usd |   activities_growth_x |   funding_growth_x |
|-------:|-------------:|-----------------:|-----------:|-------------------:|----------------------:|-------------------:|
|   2023 |           64 | 517742           |          9 |               5000 |                       |                    |
|   2024 |          293 |      2.74512e+06 |         17 |               6000 |                   4.6 |                5.3 |

**Interpretation:** From 2023 to 2024 activities grew 4.6x and funding 5.3x, while the median grant only moved from $5,000 to $6,000. Growth came from more activities, not bigger grants. Active partners rose from 9 to 17.

## Q03. Monthly trend
**Question:** When did the response peak, and how did funding accumulate over time?  
**Techniques:** window functions (running total, moving average, RANK)

```sql
-- Q03 | Monthly trend | window functions (running total, moving average, RANK)
-- When did the response peak, and how did funding accumulate over time?
SELECT month,
       COUNT(*)                                                          AS activities,
       SUM(total_cost_usd)                                               AS funding_usd,
       SUM(SUM(total_cost_usd)) OVER (ORDER BY month)                    AS cumulative_funding_usd,
       ROUND(AVG(SUM(total_cost_usd)) OVER (ORDER BY month
             ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0)               AS funding_3m_avg_usd,
       RANK() OVER (ORDER BY SUM(total_cost_usd) DESC)                   AS funding_rank
FROM fact_responses
WHERE month IS NOT NULL
GROUP BY month
ORDER BY month;
```

**Result (17 rows):**

| month   |   activities |   funding_usd |   cumulative_funding_usd |   funding_3m_avg_usd |   funding_rank |
|:--------|-------------:|--------------:|-------------------------:|---------------------:|---------------:|
| 2023-07 |            1 |          3500 |           3500           |                 3500 |             17 |
| 2023-08 |            4 |         17500 |          21000           |                10500 |             16 |
| 2023-09 |           10 |         30000 |          51000           |                17000 |             15 |
| 2023-10 |           29 |        296371 |         347371           |               114624 |              6 |
| 2023-11 |            6 |         58000 |         405371           |               128124 |             14 |
| 2023-12 |           14 |        112371 |         517742           |               155581 |             10 |
| 2024-01 |           19 |        115562 |         633304           |                95311 |              9 |
| 2024-02 |            4 |         95000 |         728304           |               107644 |             11 |
| 2024-03 |           25 |        123187 |         851491           |               111250 |              8 |
| 2024-04 |           37 |        380505 |              1.232e+06   |               199564 |              3 |
| 2024-05 |           35 |        496537 |              1.72853e+06 |               333410 |              2 |
| 2024-06 |           37 |        204019 |              1.93255e+06 |               360354 |              7 |
| 2024-07 |           11 |         65597 |              1.99815e+06 |               255384 |             12 |
| 2024-08 |           31 |        519100 |              2.51725e+06 |               262905 |              1 |
| 2024-09 |           41 |        341217 |              2.85847e+06 |               308638 |              4 |
| 2024-10 |           50 |        341200 |              3.19967e+06 |               400506 |              5 |
| 2024-11 |            3 |         63200 |              3.26287e+06 |               248539 |             13 |

**Interpretation:** August 2024 is the peak month ($519K), followed by May 2024 ($497K) and April 2024 ($381K). The 3-month average climbs from about $100K in early 2024 to $400K in October 2024. Funding passed $1M in April 2024 and $3M in October 2024.

## Q04. Funding by service type
**Question:** Which service categories received the highest funding, and what share of the total?  
**Techniques:** JOIN, aggregates, window SUM() OVER () for shares

```sql
-- Q04 | Funding by service type | JOIN, aggregates, window SUM() OVER () for shares
-- Which service categories received the highest funding, and what share of the total?
SELECT t.service_type,
       t.service_group,
       COUNT(*)                                                         AS activities,
       SUM(f.total_cost_usd)                                            AS funding_usd,
       ROUND(100.0 * SUM(f.total_cost_usd) / SUM(SUM(f.total_cost_usd)) OVER (), 1) AS funding_share_pct,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)               AS activity_share_pct,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.total_cost_usd)    AS median_grant_usd
FROM fact_responses f
JOIN dim_service_type t ON t.service_type_id = f.service_type_id
GROUP BY t.service_type, t.service_group
ORDER BY funding_usd DESC;
```

**Result (9 rows):**

| service_type      | service_group           |   activities |      funding_usd |   funding_share_pct |   activity_share_pct |   median_grant_usd |
|:------------------|:------------------------|-------------:|-----------------:|--------------------:|---------------------:|-------------------:|
| Flexible Grant    | Multi-sector (flexible) |          113 |      1.37313e+06 |                41.6 |                 30.7 |            6428    |
| Food Security     | Food & livelihoods      |          116 |      1.21289e+06 |                36.8 |                 31.5 |            6933    |
| Services          | WASH & basic services   |           28 | 302447           |                 9.2 |                  7.6 |            7735.5  |
| Health            | Health                  |           46 | 132271           |                 4   |                 12.5 |            4000    |
| Protection        | Protection              |           22 | 113925           |                 3.5 |                  6   |            3000    |
| Capacity Building | Capacity & volunteers   |           25 | 102782           |                 3.1 |                  6.8 |            3000    |
| Women             | Protection              |            7 |  32200           |                 1   |                  1.9 |            4600    |
| WASH              | WASH & basic services   |            4 |  19600           |                 0.6 |                  1.1 |            5100    |
| Volunteer Support | Capacity & volunteers   |            7 |  10018           |                 0.3 |                  1.9 |            1669.66 |

**Interpretation:** Flexible Grants (41.6%) and Food Security (36.8%) take 78% of funding. Health is 12.5% of activities but only 4.0% of funding, because health grants are small (median $4,000). Protection, Capacity Building, Women and WASH together receive 8.2%.

## Q05. Beneficiaries by locality
**Question:** How many beneficiaries were recorded per locality, and how reliable is the figure?  
**Techniques:** CASE WHEN, FILTER, aggregates

```sql
-- Q05 | Beneficiaries by locality | CASE WHEN, FILTER, aggregates
-- How many beneficiaries were recorded per locality, and how reliable is the figure?
SELECT l.locality,
       COUNT(*)                                                             AS activities,
       COUNT(f.beneficiaries)                                               AS activities_reporting,
       ROUND(100.0 * COUNT(f.beneficiaries) / COUNT(*), 0)                  AS reporting_rate_pct,
       SUM(f.beneficiaries)                                                 AS beneficiaries_all,
       SUM(CASE WHEN NOT f.beneficiary_outlier THEN f.beneficiaries END)    AS beneficiaries_excl_extreme,
       COUNT(*) FILTER (WHERE f.beneficiary_outlier)                        AS extreme_counts
FROM fact_responses f
JOIN dim_locality l ON l.locality_id = f.locality_id
GROUP BY l.locality
ORDER BY beneficiaries_excl_extreme DESC NULLS LAST;
```

**Result (8 rows):**

| locality    |   activities |   activities_reporting |   reporting_rate_pct |   beneficiaries_all |   beneficiaries_excl_extreme |   extreme_counts |
|:------------|-------------:|-----------------------:|---------------------:|--------------------:|-----------------------------:|-----------------:|
| Khartoum    |           61 |                     42 |                   69 |              201194 |                       144213 |                2 |
| Bahri       |           51 |                     32 |                   63 |              138816 |                       138816 |                0 |
| East Nile   |           55 |                     28 |                   51 |              395282 |                       101151 |                5 |
| Jabel Awlia |           51 |                     23 |                   45 |              176756 |                        75756 |                2 |
| Omdurman    |           49 |                     19 |                   39 |              103324 |                        73324 |                1 |
| Ombada      |           51 |                     18 |                   35 |               73177 |                        73177 |                0 |
| Karari      |           43 |                     14 |                   33 |               68527 |                        41919 |                1 |
| Workgroups  |            7 |                      1 |                   14 |                2500 |                         2500 |                0 |

**Interpretation:** Khartoum (144K) and Bahri (139K) report the most beneficiaries, and they also report most often. East Nile's total falls from 395K to 101K once its 5 extreme counts are removed. Karari has both the lowest reach (42K) and the lowest reporting rate (33%).

## Q06. Partner performance scorecard
**Question:** Which partners implemented the most activities, how much did they fund, and how well did they deliver and report?  
**Techniques:** JOIN, aggregates, CASE WHEN, RANK()

```sql
-- Q06 | Partner performance scorecard | JOIN, aggregates, CASE WHEN, RANK()
-- Which partners implemented the most activities, how much did they fund, and how well did they deliver and report?
SELECT p.partner,
       COUNT(*)                                                         AS activities,
       SUM(f.total_cost_usd)                                            AS funding_usd,
       RANK() OVER (ORDER BY SUM(f.total_cost_usd) DESC NULLS LAST)     AS funding_rank,
       COUNT(DISTINCT f.locality_id)                                    AS localities,
       COUNT(DISTINCT f.service_type_id)                                AS service_types,
       ROUND(100.0 * AVG(CASE WHEN f.is_completed THEN 1 ELSE 0 END), 0)     AS completion_pct,
       ROUND(100.0 * AVG(CASE WHEN f.report_complete THEN 1 ELSE 0 END), 0)  AS full_report_pct,
       ROUND(100.0 * COUNT(f.beneficiaries) / COUNT(*), 0)              AS beneficiary_reporting_pct,
       CASE WHEN AVG(CASE WHEN f.is_completed THEN 1 ELSE 0 END) >= 0.95 THEN 'Strong'
            WHEN AVG(CASE WHEN f.is_completed THEN 1 ELSE 0 END) >= 0.75 THEN 'Watch'
            ELSE 'Follow up' END                                        AS delivery_rating
FROM fact_responses f
JOIN dim_partner p ON p.partner_id = f.partner_id
GROUP BY p.partner
ORDER BY activities DESC;
```

**Result (18 rows):**

| partner   |   activities |   funding_usd |   funding_rank |   localities |   service_types |   completion_pct |   full_report_pct |   beneficiary_reporting_pct | delivery_rating   |
|:----------|-------------:|--------------:|---------------:|-------------:|----------------:|-----------------:|------------------:|----------------------------:|:------------------|
| Loc Hub   |           72 |        491476 |              3 |            7 |               7 |               96 |                82 |                          47 | Strong            |
| IRC       |           42 |        929000 |              1 |            7 |               4 |               98 |                67 |                          40 | Strong            |
| Al-Ayam   |           41 |        103594 |              9 |            7 |               7 |              100 |                73 |                          34 | Strong            |
| KACE      |           39 |        231139 |              4 |            7 |               4 |               97 |                90 |                          33 | Strong            |
| NRC       |           37 |        597371 |              2 |            7 |               5 |               73 |                65 |                          16 | Follow up         |
| Adeela    |           26 |        129135 |              8 |            7 |               6 |               92 |                81 |                          92 | Watch             |
| DRC       |           25 |        130419 |              7 |            7 |               3 |              100 |                72 |                          92 | Strong            |
| CRS       |           22 |        179294 |              6 |            7 |               1 |              100 |               100 |                          36 | Strong            |
| Core      |           14 |         56200 |             11 |            7 |               3 |              100 |               100 |                          86 | Strong            |
| NPA       |           12 |         36000 |             13 |            7 |               5 |              100 |               100 |                         100 | Strong            |
| DKH       |            7 |        224000 |              5 |            7 |               1 |                0 |                 0 |                           0 | Follow up         |
| LAG       |            6 |         25000 |             15 |            6 |               3 |              100 |                67 |                         100 | Strong            |
| SSC       |            6 |         10000 |             17 |            6 |               1 |               50 |                17 |                          17 | Follow up         |
| UNICEF    |            5 |         64000 |             10 |            5 |               1 |              100 |               100 |                         100 | Strong            |
| SAPA      |            5 |         50000 |             12 |            5 |               1 |              100 |               100 |                          20 | Strong            |
| ACTED     |            4 |          1649 |             18 |            1 |               1 |              100 |               100 |                           0 | Strong            |
| PACT      |            3 |         10988 |             16 |            1 |               2 |               67 |                67 |                          33 | Follow up         |
| ACH       |            2 |         30000 |             14 |            2 |               1 |              100 |               100 |                           0 | Strong            |

**Interpretation:** Loc Hub runs the most activities (72) across all 7 service types. IRC is the largest funder ($929K). Four partners need follow-up on delivery: NRC (73% complete), DKH (0%), SSC (50%) and PACT (67%). NRC also reports beneficiaries for only 16% of its activities.

## Q07. Activity completion rates
**Question:** What percentage of activities were completed, overall and in each locality?  
**Techniques:** CASE WHEN pivot, aggregates, ROLLUP

```sql
-- Q07 | Activity completion rates | CASE WHEN pivot, aggregates, ROLLUP
-- What percentage of activities were completed, overall and in each locality?
SELECT COALESCE(l.locality, 'ALL LOCALITIES')                      AS locality,
       COUNT(*)                                                   AS activities,
       SUM(CASE WHEN f.status = 'Done'    THEN 1 ELSE 0 END)      AS done,
       SUM(CASE WHEN f.status = 'Ongoing' THEN 1 ELSE 0 END)      AS ongoing,
       SUM(CASE WHEN f.status = 'Stuck'   THEN 1 ELSE 0 END)      AS stuck,
       SUM(CASE WHEN f.status = 'Waiting' THEN 1 ELSE 0 END)      AS waiting,
       ROUND(100.0 * SUM(CASE WHEN f.status = 'Done' THEN 1 ELSE 0 END) / COUNT(*), 1) AS completion_pct
FROM fact_responses f
JOIN dim_locality l ON l.locality_id = f.locality_id
GROUP BY ROLLUP (l.locality)
ORDER BY GROUPING(l.locality), completion_pct;


/* ---------------------------------------------------------------------
   PART 2. DEEPER QUESTIONS
   --------------------------------------------------------------------- */
```

**Result (9 rows):**

| locality       |   activities |   done |   ongoing |   stuck |   waiting |   completion_pct |
|:---------------|-------------:|-------:|----------:|--------:|----------:|-----------------:|
| Ombada         |           51 |     43 |         3 |       2 |         3 |             84.3 |
| East Nile      |           55 |     47 |         8 |       0 |         0 |             85.5 |
| Workgroups     |            7 |      6 |         0 |       1 |         0 |             85.7 |
| Khartoum       |           61 |     57 |         4 |       0 |         0 |             93.4 |
| Karari         |           43 |     41 |         2 |       0 |         0 |             95.3 |
| Omdurman       |           49 |     47 |         2 |       0 |         0 |             95.9 |
| Bahri          |           51 |     49 |         2 |       0 |         0 |             96.1 |
| Jabel Awlia    |           51 |     50 |         1 |       0 |         0 |             98   |
| ALL LOCALITIES |          368 |    340 |        22 |       3 |         3 |             92.4 |

**Interpretation:** 92.4% of all activities are done. Ombada (84.3%) and East Nile (85.5%) have the lowest completion. Ombada holds 2 of the 3 stuck activities and all 3 waiting ones.

## Q08. Localities below the average funding
**Question:** Which localities received less funding than the average locality? (Workgroups excluded)  
**Techniques:** subquery in HAVING

```sql
-- Q08 | Localities below the average funding | subquery in HAVING
-- Which localities received less funding than the average locality? (Workgroups excluded)
SELECT l.locality,
       SUM(f.total_cost_usd)                                          AS funding_usd,
       ROUND((SELECT AVG(loc_total) FROM (
                  SELECT SUM(f2.total_cost_usd) AS loc_total
                  FROM fact_responses f2
                  JOIN dim_locality l2 ON l2.locality_id = f2.locality_id
                  WHERE l2.locality_type = 'Locality'
                  GROUP BY f2.locality_id) t), 0)                     AS avg_locality_funding_usd
FROM fact_responses f
JOIN dim_locality l ON l.locality_id = f.locality_id
WHERE l.locality_type = 'Locality'
GROUP BY l.locality
HAVING SUM(f.total_cost_usd) < (SELECT AVG(loc_total) FROM (
                                    SELECT SUM(f3.total_cost_usd) AS loc_total
                                    FROM fact_responses f3
                                    JOIN dim_locality l3 ON l3.locality_id = f3.locality_id
                                    WHERE l3.locality_type = 'Locality'
                                    GROUP BY f3.locality_id) t)
ORDER BY funding_usd;
```

**Result (3 rows):**

| locality    |   funding_usd |   avg_locality_funding_usd |
|:------------|--------------:|---------------------------:|
| Karari      |        374598 |                     469518 |
| Bahri       |        447053 |                     469518 |
| Jabel Awlia |        459280 |                     469518 |

**Interpretation:** The average locality received $469,518. Three localities fall below it: Karari ($375K, 20% below), Bahri and Jabel Awlia.

## Q09. Service coverage gaps
**Question:** Which service types never reached a locality?  
**Techniques:** CROSS JOIN, NOT EXISTS (correlated subquery)

```sql
-- Q09 | Service coverage gaps | CROSS JOIN, NOT EXISTS (correlated subquery)
-- Which service types never reached a locality?
SELECT l.locality, t.service_type
FROM dim_locality l
CROSS JOIN dim_service_type t
WHERE l.locality_type = 'Locality'
  AND NOT EXISTS (SELECT 1
                  FROM fact_responses f
                  WHERE f.locality_id = l.locality_id
                    AND f.service_type_id = t.service_type_id)
ORDER BY t.service_type, l.locality;
```

**Result (6 rows):**

| locality    | service_type      |
|:------------|:------------------|
| Khartoum    | Volunteer Support |
| East Nile   | WASH              |
| Jabel Awlia | WASH              |
| Karari      | WASH              |
| Khartoum    | WASH              |
| Ombada      | WASH              |

**Interpretation:** Stand-alone WASH never reached 5 of the 7 localities (only Bahri and Omdurman got it). Khartoum is the only locality with no Volunteer Support activity.

## Q10. Partner funding concentration (Pareto)
**Question:** How dependent is the response on a few partners?  
**Techniques:** CTE, window running share

```sql
-- Q10 | Partner funding concentration (Pareto) | CTE, window running share
-- How dependent is the response on a few partners?
WITH partner_funding AS (
    SELECT p.partner, SUM(f.total_cost_usd) AS funding_usd
    FROM fact_responses f
    JOIN dim_partner p ON p.partner_id = f.partner_id
    GROUP BY p.partner
)
SELECT partner,
       funding_usd,
       ROUND(100.0 * funding_usd / SUM(funding_usd) OVER (), 1)                         AS share_pct,
       ROUND(100.0 * SUM(funding_usd) OVER (ORDER BY funding_usd DESC NULLS LAST
             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / SUM(funding_usd) OVER (), 1) AS cumulative_share_pct
FROM partner_funding
ORDER BY funding_usd DESC NULLS LAST;
```

**Result (18 rows):**

| partner   |   funding_usd |   share_pct |   cumulative_share_pct |
|:----------|--------------:|------------:|-----------------------:|
| IRC       |        929000 |        28.2 |                   28.2 |
| NRC       |        597371 |        18.1 |                   46.3 |
| Loc Hub   |        491476 |        14.9 |                   61.2 |
| KACE      |        231139 |         7   |                   68.2 |
| DKH       |        224000 |         6.8 |                   75   |
| CRS       |        179294 |         5.4 |                   80.4 |
| DRC       |        130419 |         4   |                   84.3 |
| Adeela    |        129135 |         3.9 |                   88.3 |
| Al-Ayam   |        103594 |         3.1 |                   91.4 |
| UNICEF    |         64000 |         1.9 |                   93.3 |
| Core      |         56200 |         1.7 |                   95   |
| SAPA      |         50000 |         1.5 |                   96.6 |
| NPA       |         36000 |         1.1 |                   97.6 |
| ACH       |         30000 |         0.9 |                   98.6 |
| LAG       |         25000 |         0.8 |                   99.3 |
| PACT      |         10988 |         0.3 |                   99.6 |
| SSC       |         10000 |         0.3 |                  100   |
| ACTED     |          1649 |         0   |                  100   |

**Interpretation:** IRC, NRC and Loc Hub hold 61.2% of funding, and the top 6 partners 80.4%. The last 8 partners together hold under 7%.

## Q11. Largest response in each locality
**Question:** What were the three biggest grants in each locality?  
**Techniques:** CTE, ROW_NUMBER() OVER (PARTITION BY)

```sql
-- Q11 | Largest response in each locality | CTE, ROW_NUMBER() OVER (PARTITION BY)
-- What were the three biggest grants in each locality?
WITH ranked AS (
    SELECT l.locality, f.response_id, p.partner, t.service_type, f.total_cost_usd, f.start_date,
           ROW_NUMBER() OVER (PARTITION BY l.locality ORDER BY f.total_cost_usd DESC NULLS LAST) AS rn
    FROM fact_responses f
    JOIN dim_locality l     ON l.locality_id = f.locality_id
    JOIN dim_partner p      ON p.partner_id = f.partner_id
    JOIN dim_service_type t ON t.service_type_id = f.service_type_id
    WHERE l.locality_type = 'Locality'
)
SELECT locality, rn AS rank_in_locality, response_id, partner, service_type, total_cost_usd, start_date
FROM ranked
WHERE rn <= 3
ORDER BY locality, rn;
```

**Result (21 rows):**

| locality    |   rank_in_locality | response_id   | partner   | service_type   |   total_cost_usd | start_date   |
|:------------|-------------------:|:--------------|:----------|:---------------|-----------------:|:-------------|
| Bahri       |                  1 | Ba-2405-0030  | NRC       | Food Security  |            40000 | 2024-05-01   |
| Bahri       |                  2 | Ba-2409-0089  | DKH       | Flexible Grant |            32000 | 2024-09-13   |
| Bahri       |                  3 | Ba-2310-0006  | IRC       | Flexible Grant |            30000 | 2023-10-15   |
| East Nile   |                  1 | Ea-2408-0034  | NRC       | Food Security  |            40000 | 2024-08-19   |
| East Nile   |                  2 | Ea-2405-0032  | NRC       | Food Security  |            40000 | 2024-05-01   |
| East Nile   |                  3 | Ea-2409-0090  | DKH       | Flexible Grant |            32000 | 2024-09-13   |
| Jabel Awlia |                  1 | Ja-2408-0031  | NRC       | Food Security  |            40000 | 2024-08-19   |
| Jabel Awlia |                  2 | Ja-2409-0091  | DKH       | Flexible Grant |            32000 | 2024-09-13   |
| Jabel Awlia |                  3 | Ja-2410-0005  | IRC       | Services       |            30000 | 2024-10-13   |
| Karari      |                  1 | Ka-2409-0092  | DKH       | Flexible Grant |            32000 | 2024-09-13   |
| Karari      |                  2 | Ka-2310-0008  | IRC       | Flexible Grant |            30000 | 2023-10-15   |
| Karari      |                  3 | Ka-2408-0036  | NRC       | Food Security  |            30000 | 2024-08-19   |
| Khartoum    |                  1 | Kh-2408-0035  | NRC       | Food Security  |            45000 | 2024-08-19   |
| Khartoum    |                  2 | Kh-2405-0029  | NRC       | Food Security  |            40000 | 2024-05-01   |
| Khartoum    |                  3 | Kh-2409-0088  | DKH       | Flexible Grant |            32000 | 2024-09-13   |
| Ombada      |                  1 | Om-2408-0032  | NRC       | Food Security  |            45000 | 2024-08-19   |
| Ombada      |                  2 | Om-2409-0094  | DKH       | Flexible Grant |            32000 | 2024-09-13   |
| Ombada      |                  3 | Om-2410-0001  | IRC       | Services       |            30000 | 2024-10-13   |
| Omdurman    |                  1 | Om-2408-0033  | NRC       | Food Security  |            40000 | 2024-08-19   |
| Omdurman    |                  2 | Om-2405-0031  | NRC       | Food Security  |            40000 | 2024-05-01   |
| Omdurman    |                  3 | Om-2411-0001  | Adeela    | Food Security  |            33200 | 2024-11-10   |

**Interpretation:** NRC's large food grants ($40K to $45K, May and August 2024) are the biggest single grants in 6 of 7 localities. DKH's $32K flexible grants appear in every top-3 list and are all still ongoing.

## Q12. Locality funding 2023 vs 2024
**Question:** Which localities grew fastest between 2023 and 2024?  
**Techniques:** CTE, CASE WHEN pivot, NULLIF

```sql
-- Q12 | Locality funding 2023 vs 2024 | CTE, CASE WHEN pivot, NULLIF
-- Which localities grew fastest between 2023 and 2024?
WITH by_year AS (
    SELECT l.locality,
           SUM(CASE WHEN f.year = 2023 THEN f.total_cost_usd END) AS funding_2023,
           SUM(CASE WHEN f.year = 2024 THEN f.total_cost_usd END) AS funding_2024,
           COUNT(*) FILTER (WHERE f.year = 2023)                  AS activities_2023,
           COUNT(*) FILTER (WHERE f.year = 2024)                  AS activities_2024
    FROM fact_responses f
    JOIN dim_locality l ON l.locality_id = f.locality_id
    WHERE l.locality_type = 'Locality'
    GROUP BY l.locality
)
SELECT *,
       ROUND(funding_2024 / NULLIF(funding_2023, 0), 1) AS funding_growth_x
FROM by_year
ORDER BY funding_growth_x DESC;
```

**Result (7 rows):**

| locality    |   funding_2023 |   funding_2024 |   activities_2023 |   activities_2024 |   funding_growth_x |
|:------------|---------------:|---------------:|------------------:|------------------:|-------------------:|
| Ombada      |          58571 |         417113 |                11 |                40 |                7.1 |
| Jabel Awlia |          58300 |         400980 |                 7 |                44 |                6.9 |
| East Nile   |          76000 |         423336 |                 9 |                45 |                5.6 |
| Bahri       |          71000 |         366953 |                 8 |                42 |                5.2 |
| Khartoum    |          89800 |         436506 |                12 |                48 |                4.9 |
| Karari      |          66071 |         299427 |                 9 |                26 |                4.5 |
| Omdurman    |          98000 |         388171 |                 8 |                41 |                4   |

**Interpretation:** Every locality grew 4x to 7x. Ombada (7.1x) and Jabel Awlia (6.9x) grew fastest; Omdurman grew slowest (4.0x) but had the highest 2023 base. Karari added the fewest activities in 2024 (26).

## Q13. Cost per beneficiary by service
**Question:** How much does it cost to reach one person with each type of service?  
**Techniques:** aggregates, PERCENTILE_CONT, WHERE

```sql
-- Q13 | Cost per beneficiary by service | aggregates, PERCENTILE_CONT, WHERE
-- How much does it cost to reach one person with each type of service?
SELECT t.service_type,
       COUNT(*)                                                                 AS activities_with_both,
       ROUND(SUM(f.total_cost_usd) / SUM(f.beneficiaries), 2)                   AS weighted_cost_per_beneficiary,
       ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP
             (ORDER BY f.total_cost_usd / f.beneficiaries)::NUMERIC, 2)         AS median_cost_per_beneficiary
FROM fact_responses f
JOIN dim_service_type t ON t.service_type_id = f.service_type_id
WHERE f.total_cost_usd IS NOT NULL
  AND f.beneficiaries IS NOT NULL
  AND NOT f.beneficiary_outlier
GROUP BY t.service_type
ORDER BY median_cost_per_beneficiary;
```

**Result (8 rows):**

| service_type      |   activities_with_both |   weighted_cost_per_beneficiary |   median_cost_per_beneficiary |
|:------------------|-----------------------:|--------------------------------:|------------------------------:|
| WASH              |                      4 |                            0.6  |                          0.75 |
| Services          |                     10 |                            0.81 |                          0.77 |
| Health            |                     22 |                            0.82 |                          0.9  |
| Food Security     |                     47 |                            1.57 |                          1.84 |
| Flexible Grant    |                     49 |                            1.98 |                          3    |
| Women             |                      7 |                            2.91 |                          3.02 |
| Protection        |                     18 |                            7.71 |                          7.64 |
| Capacity Building |                      9 |                            2.22 |                         14.29 |

**Interpretation:** WASH, Services and Health are the cheapest per person reached (median $0.75 to $0.90). Food costs about $1.84 and flexible grants $3.00 per person. Protection ($7.64) and Capacity Building ($14.29) are expensive per person because they serve small targeted groups such as evacuations and trainings.

## Q14. Adult men, adult women and children
**Question:** What is the male / female / child split where it is reported consistently?  
**Techniques:** CTE, aggregates, window share

```sql
-- Q14 | Adult men, adult women and children | CTE, aggregates, window share
-- What is the male / female / child split where it is reported consistently?
WITH split AS (
    SELECT SUM(beneficiaries_male)    AS adult_men,
           SUM(beneficiaries_female)  AS adult_women,
           SUM(beneficiaries_under18) AS children,
           COUNT(*)                   AS activities
    FROM fact_responses
    WHERE gender_split_status LIKE 'consistent%'          -- 17 activities where adults + under-18 = total
)
SELECT g.grp AS beneficiary_group, g.people,
       ROUND(100.0 * g.people / SUM(g.people) OVER (), 1) AS share_pct,
       s.activities AS based_on_activities
FROM split s
CROSS JOIN LATERAL (VALUES ('Adult men', s.adult_men), ('Adult women', s.adult_women), ('Children (under 18)', s.children)) AS g(grp, people)
ORDER BY g.people DESC;
```

**Result (3 rows):**

| beneficiary_group   |   people |   share_pct |   based_on_activities |
|:--------------------|---------:|------------:|----------------------:|
| Children (under 18) |    21650 |        36.2 |                    17 |
| Adult women         |    20764 |        34.7 |                    17 |
| Adult men           |    17404 |        29.1 |                    17 |

**Interpretation:** Where the split is reported consistently (17 activities), children are 36.2%, adult women 34.7% and adult men 29.1%. These 17 are mostly protection and women's ERR activities, so the split does not describe the whole response.

## Q15. Open activities to follow up
**Question:** Which activities are not finished, and how long have they been open (as of 30 Nov 2024)?  
**Techniques:** JOIN, WHERE, CASE WHEN ordering, date arithmetic

```sql
-- Q15 | Open activities to follow up | JOIN, WHERE, CASE WHEN ordering, date arithmetic
-- Which activities are not finished, and how long have they been open (as of 30 Nov 2024)?
SELECT f.response_id, l.locality, p.partner, t.service_type, f.status, f.start_date,
       DATE '2024-11-30' - f.start_date AS days_since_start,
       f.total_cost_usd
FROM fact_responses f
JOIN dim_locality l     ON l.locality_id = f.locality_id
JOIN dim_partner p      ON p.partner_id = f.partner_id
JOIN dim_service_type t ON t.service_type_id = f.service_type_id
WHERE f.status <> 'Done'
ORDER BY CASE f.status WHEN 'Stuck' THEN 1 WHEN 'Waiting' THEN 2 ELSE 3 END,
         f.total_cost_usd DESC NULLS LAST;
```

**Result (28 rows):**

| response_id   | locality    | partner   | service_type      | status   | start_date   |   days_since_start |   total_cost_usd |
|:--------------|:------------|:----------|:------------------|:---------|:-------------|-------------------:|-----------------:|
| Om-2310-0004  | Ombada      | IRC       | Flexible Grant    | Stuck    | 2023-10-15   |                412 |            29200 |
| Wo-2405-0001  | Workgroups  | PACT      | Protection        | Stuck    | 2024-05-09   |                205 |             4225 |
| Om-2309-0002  | Ombada      | Adeela    | Flexible Grant    | Stuck    | 2023-09-10   |                447 |             4000 |
| Om-2310-0018  | Ombada      | NRC       | Flexible Grant    | Waiting  | 2023-10-28   |                399 |                  |
| Om-2310-0019  | Ombada      | NRC       | Flexible Grant    | Waiting  | 2023-10-28   |                399 |                  |
| Om-2310-0020  | Ombada      | NRC       | Flexible Grant    | Waiting  | 2023-10-28   |                399 |                  |
| Om-2411-0001  | Omdurman    | Adeela    | Food Security     | Ongoing  | 2024-11-10   |                 20 |            33200 |
| Om-2409-0094  | Ombada      | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Ba-2409-0089  | Bahri       | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Ja-2409-0091  | Jabel Awlia | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Ka-2409-0092  | Karari      | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Kh-2409-0088  | Khartoum    | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Om-2409-0093  | Omdurman    | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Ea-2409-0090  | East Nile   | DKH       | Flexible Grant    | Ongoing  | 2024-09-13   |                 78 |            32000 |
| Kh-2409-0046  | Khartoum    | Loc Hub   | Flexible Grant    | Ongoing  | 2024-09-19   |                 72 |             6000 |
| Om-2410-0008  | Ombada      | KACE      | Food Security     | Ongoing  | 2024-10-17   |                 44 |             5200 |
| Om-2310-0014  | Ombada      | NRC       | Flexible Grant    | Ongoing  | 2023-10-28   |                399 |             5000 |
| Ea-2310-0031  | East Nile   | NRC       | Flexible Grant    | Ongoing  | 2023-10-18   |                409 |             5000 |
| Ea-2310-0030  | East Nile   | NRC       | Flexible Grant    | Ongoing  | 2023-10-18   |                409 |             5000 |
| Ea-2310-0028  | East Nile   | NRC       | Flexible Grant    | Ongoing  | 2023-10-22   |                405 |             5000 |
| Ea-2310-0029  | East Nile   | NRC       | Food Security     | Ongoing  | 2023-10-22   |                405 |             5000 |
| Ba-2310-0021  | Bahri       | NRC       | Flexible Grant    | Ongoing  | 2023-10-28   |                399 |             5000 |
| Ea-2310-0032  | East Nile   | NRC       | Flexible Grant    | Ongoing  | 2023-10-18   |                409 |             5000 |
| Kh-2409-0038  | Khartoum    | Loc Hub   | Flexible Grant    | Ongoing  | 2024-09-19   |                 72 |             1800 |
| Ka-2403-0018  | Karari      | SSC       | Health            | Ongoing  | 2024-03-29   |                246 |             1000 |
| Ea-2403-0022  | East Nile   | SSC       | Health            | Ongoing  | 2024-03-29   |                246 |             1000 |
| Kh-2403-0019  | Khartoum    | SSC       | Health            | Ongoing  | 2024-03-29   |                246 |             1000 |
| Ea-2409-0059  | East Nile   | Loc Hub   | Volunteer Support | Ongoing  | 2024-09-30   |                 61 |                  |

**Interpretation:** 28 activities are not done. The most urgent are IRC's $29.2K Ombada grant (stuck for 412 days), three NRC Ombada grants waiting since Oct 2023 with no cost recorded, and 7 NRC grants still ongoing after about 400 days. DKH's seven $32K grants (Sep 2024) are the largest open amount ($224K).

## Q16. Reporting compliance by partner
**Question:** Which partners completed activities but did not submit full (narrative + financial) reports?  
**Techniques:** CASE WHEN pivot, HAVING

```sql
-- Q16 | Reporting compliance by partner | CASE WHEN pivot, HAVING
-- Which partners completed activities but did not submit full (narrative + financial) reports?
SELECT p.partner,
       COUNT(*)                                                               AS completed_activities,
       SUM(CASE WHEN f.report_status = 'Full'           THEN 1 ELSE 0 END)    AS full_report,
       SUM(CASE WHEN f.report_status = 'Financial only' THEN 1 ELSE 0 END)    AS financial_only,
       SUM(CASE WHEN f.report_status = 'Narrative only' THEN 1 ELSE 0 END)    AS narrative_only,
       SUM(CASE WHEN f.report_status = 'Not submitted'  THEN 1 ELSE 0 END)    AS not_submitted,
       SUM(CASE WHEN NOT f.report_complete THEN f.total_cost_usd END)         AS funding_without_full_report_usd
FROM fact_responses f
JOIN dim_partner p ON p.partner_id = f.partner_id
WHERE f.is_completed
GROUP BY p.partner
HAVING SUM(CASE WHEN NOT f.report_complete THEN 1 ELSE 0 END) > 0
ORDER BY funding_without_full_report_usd DESC NULLS LAST;
```

**Result (9 rows):**

| partner   |   completed_activities |   full_report |   financial_only |   narrative_only |   not_submitted |   funding_without_full_report_usd |
|:----------|-----------------------:|--------------:|-----------------:|-----------------:|----------------:|----------------------------------:|
| IRC       |                     41 |            28 |                9 |                4 |               0 |                          297000   |
| Loc Hub   |                     69 |            59 |                7 |                3 |               0 |                           56156.5 |
| DRC       |                     25 |            18 |                5 |                2 |               0 |                           38498   |
| Al-Ayam   |                     41 |            30 |                3 |                8 |               0 |                           20285.7 |
| KACE      |                     38 |            35 |                3 |                0 |               0 |                           17913   |
| NRC       |                     27 |            24 |                0 |                0 |               3 |                           15000   |
| Adeela    |                     24 |            21 |                0 |                3 |               0 |                            7935   |
| LAG       |                      6 |             4 |                0 |                2 |               0 |                            7000   |
| SSC       |                      3 |             1 |                2 |                0 |               0 |                            6000   |

**Interpretation:** Completed IRC activities worth $297,000 lack a full report (9 financial-only, 4 narrative-only). Loc Hub ($56K) and DRC ($38K) follow. NRC has 3 completed activities with no report at all.

## Q17. Sector budget lines
**Question:** Inside itemised budgets, where did the money actually go?  
**Techniques:** JOIN to long table, window share

```sql
-- Q17 | Sector budget lines | JOIN to long table, window share
-- Inside itemised budgets, where did the money actually go?
SELECT sector,
       COUNT(*)                                                   AS activities_with_line,
       SUM(amount_usd)                                            AS amount_usd,
       ROUND(100.0 * SUM(amount_usd) / SUM(SUM(amount_usd)) OVER (), 1) AS share_pct
FROM fact_sector_budget
GROUP BY sector
ORDER BY amount_usd DESC;
```

**Result (6 rows):**

| sector            |   activities_with_line |       amount_usd |   share_pct |
|:------------------|-----------------------:|-----------------:|------------:|
| Food              |                    113 |      1.05989e+06 |        63.3 |
| WASH / Services   |                     51 | 212125           |        12.7 |
| Health            |                     35 | 141660           |         8.5 |
| Women ERR         |                     38 | 104927           |         6.3 |
| Protection        |                     20 |  96412           |         5.8 |
| Capacity Building |                     39 |  60690           |         3.6 |

**Interpretation:** Inside the 202 itemised budgets, food is 63.3% of spending, WASH/services 12.7% and health 8.5%. This confirms that flexible grants were mainly spent on food.

## Q18. Duration vs funding
**Question:** Do longer activities receive more funding?  
**Techniques:** aggregates, CASE WHEN bucketing, CORR()

```sql
-- Q18 | Duration vs funding | aggregates, CASE WHEN bucketing, CORR()
-- Do longer activities receive more funding?
SELECT CASE WHEN duration_days <= 14 THEN '1) up to 2 weeks'
            WHEN duration_days <= 30 THEN '2) 2 weeks - 1 month'
            WHEN duration_days <= 60 THEN '3) 1 - 2 months'
            ELSE                          '4) over 2 months' END        AS duration_band,
       COUNT(*)                                                       AS activities,
       ROUND(AVG(total_cost_usd), 0)                                  AS avg_funding_usd,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_cost_usd)    AS median_funding_usd,
       ROUND((SELECT CORR(duration_days, total_cost_usd)::NUMERIC
              FROM fact_responses
              WHERE duration_days IS NOT NULL AND total_cost_usd IS NOT NULL), 2) AS overall_correlation
FROM fact_responses
WHERE duration_days IS NOT NULL AND total_cost_usd IS NOT NULL
GROUP BY 1
ORDER BY 1;
```

**Result (4 rows):**

| duration_band        |   activities |   avg_funding_usd |   median_funding_usd |   overall_correlation |
|:---------------------|-------------:|------------------:|---------------------:|----------------------:|
| 1) up to 2 weeks     |           34 |              6240 |                 6166 |                 -0.07 |
| 2) 2 weeks - 1 month |           77 |             13560 |                 7571 |                 -0.07 |
| 3) 1 - 2 months      |          120 |              6565 |                 5000 |                 -0.07 |
| 4) over 2 months     |           35 |             11953 |                 5200 |                 -0.07 |

**Interpretation:** There is no relationship between duration and funding (correlation -0.07). Median grants are similar ($5,000 to $7,600) in every duration band, so grant size depends on the partner and service, not on how long the activity runs.
