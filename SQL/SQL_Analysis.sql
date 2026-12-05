/* =====================================================================
   Khartoum State Humanitarian Response 2023-2024
   Phase 4: SQL Analysis (PostgreSQL 14+)

   Prerequisite: run 01_Create_Tables.sql, 02_Load_Data.sql, 03_Build_Star_Schema.sql
   Tables: khartoum.fact_responses (368 rows) + dim_locality, dim_partner,
           dim_service_type, fact_sector_budget; view khartoum.v_responses

   Each query starts with a header:  -- Qnn | title | technique(s)
   followed by the business question it answers. Run them one at a time
   in pgAdmin (select the query, F5) or all at once with psql -f.

   Conventions
   - Amounts are USD. Male/Female beneficiaries are adults; children are in under-18.
   - NULL means "not reported", never zero: COUNT(column) counts reported values only.
   - Beneficiary totals are shown with and without the 11 extreme counts (beneficiary_outlier).
   ===================================================================== */

SET search_path TO khartoum;


/* ---------------------------------------------------------------------
   PART 0. DATA CHECKS
   --------------------------------------------------------------------- */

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


-- Q17 | Sector budget lines | JOIN to long table, window share
-- Inside itemised budgets, where did the money actually go?
SELECT sector,
       COUNT(*)                                                   AS activities_with_line,
       SUM(amount_usd)                                            AS amount_usd,
       ROUND(100.0 * SUM(amount_usd) / SUM(SUM(amount_usd)) OVER (), 1) AS share_pct
FROM fact_sector_budget
GROUP BY sector
ORDER BY amount_usd DESC;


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
