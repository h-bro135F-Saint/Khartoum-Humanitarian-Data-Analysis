/* =====================================================================
   Khartoum State Humanitarian Response 2023-2024
   Phase 4 - Step 1: create the schema and tables (PostgreSQL)

   Run once, connected to your database (e.g. khartoum_humanitarian):
     psql -U postgres -d khartoum_humanitarian -f SQL/01_Create_Tables.sql
   or open this file in pgAdmin > Query Tool and press F5.

   Design
   - stg_responses : the cleaned CSV exactly as exported by Phase 2 (one row per response)
   - dim_locality, dim_partner, dim_service_type : lookup (dimension) tables
   - fact_responses : the analysis table, linked to the dimensions by keys
   ===================================================================== */

DROP SCHEMA IF EXISTS khartoum CASCADE;
CREATE SCHEMA khartoum;
SET search_path TO khartoum;

-- 1. Staging table: same 49 columns, same order as Dataset/Cleaned_Dataset.csv
CREATE TABLE stg_responses (
    response_key                 VARCHAR(10) PRIMARY KEY,
    response_id                  VARCHAR(30),
    excel_row                    INTEGER,
    locality                     VARCHAR(50)  NOT NULL,
    locality_type                VARCHAR(20)  NOT NULL,
    partner                      VARCHAR(50)  NOT NULL,
    service_type                 VARCHAR(50)  NOT NULL,
    status                       VARCHAR(20)  NOT NULL,
    report_status                VARCHAR(30),
    start_date                   DATE,
    end_date                     DATE,
    end_date_flag                VARCHAR(30),
    duration_days                NUMERIC(6,1),
    duration_flag                VARCHAR(30),
    year                         INTEGER,
    quarter                      VARCHAR(10),
    month                        VARCHAR(7),
    base_err_count               NUMERIC(6,1),
    activity_count               NUMERIC(6,1),
    total_cost_usd               NUMERIC(12,2),
    cost_food                    NUMERIC(12,2),
    cost_health                  NUMERIC(12,2),
    cost_protection              NUMERIC(12,2),
    cost_capacity_building       NUMERIC(12,2),
    cost_wash_services           NUMERIC(12,2),
    cost_women_err               NUMERIC(12,2),
    has_sector_breakdown         BOOLEAN,
    sector_gap_usd               NUMERIC(12,2),
    sector_mismatch              BOOLEAN,
    shared_grant                 BOOLEAN,
    beneficiaries                NUMERIC(10,0),
    beneficiaries_male           NUMERIC(10,0),
    beneficiaries_female         NUMERIC(10,0),
    beneficiaries_adults         NUMERIC(10,0),
    beneficiaries_under18        NUMERIC(10,0),
    gender_split_status          VARCHAR(60),
    beneficiaries_zero_reported  BOOLEAN,
    beneficiary_outlier          BOOLEAN,
    cost_per_beneficiary         NUMERIC(12,2),
    has_cost                     BOOLEAN,
    has_beneficiaries            BOOLEAN,
    has_start_date               BOOLEAN,
    is_completed                 BOOLEAN,
    report_complete              BOOLEAN,
    id_reused                    BOOLEAN,
    is_statewide_batch           BOOLEAN,
    base_err_names               TEXT,
    purpose                      TEXT,
    achievements                 TEXT
);

-- 2. Dimension tables
CREATE TABLE dim_locality (
    locality_id     SERIAL PRIMARY KEY,
    locality        VARCHAR(50) NOT NULL UNIQUE,
    locality_type   VARCHAR(20) NOT NULL          -- 'Locality' or 'Statewide'
);

CREATE TABLE dim_partner (
    partner_id      SERIAL PRIMARY KEY,
    partner         VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE dim_service_type (
    service_type_id SERIAL PRIMARY KEY,
    service_type    VARCHAR(50) NOT NULL UNIQUE,
    service_group   VARCHAR(50) NOT NULL          -- broader grouping for reporting
);

-- 3. Fact table: one row per humanitarian response
CREATE TABLE fact_responses (
    response_key            VARCHAR(10) PRIMARY KEY,
    response_id             VARCHAR(30),
    locality_id             INTEGER NOT NULL REFERENCES dim_locality(locality_id),
    partner_id              INTEGER NOT NULL REFERENCES dim_partner(partner_id),
    service_type_id         INTEGER NOT NULL REFERENCES dim_service_type(service_type_id),
    status                  VARCHAR(20) NOT NULL,
    report_status           VARCHAR(30),
    start_date              DATE,
    end_date                DATE,
    end_date_flag           VARCHAR(30),
    duration_days           NUMERIC(6,1),
    year                    INTEGER,
    month                   VARCHAR(7),
    total_cost_usd          NUMERIC(12,2) CHECK (total_cost_usd >= 0),
    beneficiaries           NUMERIC(10,0) CHECK (beneficiaries > 0),   -- 0 was cleaned to NULL (not reported)
    beneficiaries_male      NUMERIC(10,0),
    beneficiaries_female    NUMERIC(10,0),
    beneficiaries_adults    NUMERIC(10,0),
    beneficiaries_under18   NUMERIC(10,0),
    gender_split_status     VARCHAR(60),
    beneficiary_outlier     BOOLEAN NOT NULL,
    shared_grant            BOOLEAN NOT NULL,
    sector_mismatch         BOOLEAN NOT NULL,
    id_reused               BOOLEAN NOT NULL,
    is_completed            BOOLEAN NOT NULL,
    report_complete         BOOLEAN NOT NULL
);

-- 4. Sector budget lines in long format (one row per response x sector with an amount > 0)
CREATE TABLE fact_sector_budget (
    response_key    VARCHAR(10) NOT NULL REFERENCES fact_responses(response_key),
    sector          VARCHAR(30) NOT NULL,
    amount_usd      NUMERIC(12,2) NOT NULL CHECK (amount_usd > 0),
    PRIMARY KEY (response_key, sector)
);

CREATE INDEX ix_fact_locality ON fact_responses(locality_id);
CREATE INDEX ix_fact_partner  ON fact_responses(partner_id);
CREATE INDEX ix_fact_service  ON fact_responses(service_type_id);
CREATE INDEX ix_fact_start    ON fact_responses(start_date);
