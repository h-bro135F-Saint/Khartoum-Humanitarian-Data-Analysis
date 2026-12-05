/* =====================================================================
   Phase 4 - Step 3: fill the dimension and fact tables from staging,
   create a reporting view, and validate the load.
   Run after 02_Load_Data.sql (psql -f or pgAdmin F5).
   ===================================================================== */

SET search_path TO khartoum;
TRUNCATE fact_sector_budget, fact_responses, dim_locality, dim_partner, dim_service_type RESTART IDENTITY CASCADE;

INSERT INTO dim_locality (locality, locality_type)
SELECT DISTINCT locality, locality_type FROM stg_responses ORDER BY locality;

INSERT INTO dim_partner (partner)
SELECT DISTINCT partner FROM stg_responses ORDER BY partner;

INSERT INTO dim_service_type (service_type, service_group)
SELECT DISTINCT service_type,
       CASE service_type
            WHEN 'Food Security'     THEN 'Food & livelihoods'
            WHEN 'Flexible Grant'    THEN 'Multi-sector (flexible)'
            WHEN 'Health'            THEN 'Health'
            WHEN 'Services'          THEN 'WASH & basic services'
            WHEN 'WASH'              THEN 'WASH & basic services'
            WHEN 'Protection'        THEN 'Protection'
            WHEN 'Women'             THEN 'Protection'
            ELSE                          'Capacity & volunteers'   -- Capacity Building, Volunteer Support
       END
FROM stg_responses ORDER BY service_type;

INSERT INTO fact_responses
SELECT s.response_key, s.response_id, l.locality_id, p.partner_id, t.service_type_id,
       s.status, s.report_status, s.start_date, s.end_date, s.end_date_flag, s.duration_days,
       s.year, s.month, s.total_cost_usd, s.beneficiaries, s.beneficiaries_male, s.beneficiaries_female,
       s.beneficiaries_adults, s.beneficiaries_under18, s.gender_split_status, s.beneficiary_outlier,
       s.shared_grant, s.sector_mismatch, s.id_reused, s.is_completed, s.report_complete
FROM stg_responses s
JOIN dim_locality     l ON l.locality     = s.locality
JOIN dim_partner      p ON p.partner      = s.partner
JOIN dim_service_type t ON t.service_type = s.service_type;

-- Unpivot the six sector budget columns into rows
INSERT INTO fact_sector_budget (response_key, sector, amount_usd)
SELECT response_key, sector, amount
FROM stg_responses
CROSS JOIN LATERAL (VALUES ('Food', cost_food), ('Health', cost_health), ('Protection', cost_protection),
                           ('Capacity Building', cost_capacity_building), ('WASH / Services', cost_wash_services),
                           ('Women ERR', cost_women_err)) AS v(sector, amount)
WHERE amount > 0;

-- Reporting view: the fact table with readable names (handy for Power BI in Phase 5)
CREATE OR REPLACE VIEW v_responses AS
SELECT f.*, l.locality, l.locality_type, p.partner, t.service_type, t.service_group
FROM fact_responses f
JOIN dim_locality     l USING (locality_id)
JOIN dim_partner      p USING (partner_id)
JOIN dim_service_type t USING (service_type_id);

-- Validation: every count and total must match staging (and Phase 2/3)
SELECT 'staging rows'                  AS check_name, COUNT(*)::TEXT AS value FROM stg_responses
UNION ALL SELECT 'fact rows',               COUNT(*)::TEXT FROM fact_responses
UNION ALL SELECT 'localities',              COUNT(*)::TEXT FROM dim_locality
UNION ALL SELECT 'partners',                COUNT(*)::TEXT FROM dim_partner
UNION ALL SELECT 'service types',           COUNT(*)::TEXT FROM dim_service_type
UNION ALL SELECT 'total cost staging',      SUM(total_cost_usd)::TEXT FROM stg_responses
UNION ALL SELECT 'total cost fact',         SUM(total_cost_usd)::TEXT FROM fact_responses
UNION ALL SELECT 'sector budget lines',     COUNT(*)::TEXT FROM fact_sector_budget;
-- Expected: 368, 368, 8, 18, 9, 3299265.29, 3299265.29, 296
