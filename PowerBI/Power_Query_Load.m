// =====================================================================
// Power Query (M) to load the 7 tables with the correct data types.
// Option A (CSV, recommended): Home > Transform data > Manage Parameters > New:
//   Name DataFolder, Type Text, Current value = full path of PowerBI\Data\ ending with "\"
//   e.g. C:\Users\Hima\Documents\Khartoum_Humanitarian_Data_Analysis\PowerBI\Data\
// Then for each table: Home > New Source > Blank Query > Advanced Editor, paste the
// block, and rename the query to the name in its comment (exact spelling matters for DAX).
// =====================================================================

// ---------- query name: fact_responses ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_responses.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"response_key", type text}, {"response_id", type text},
        {"locality_id", Int64.Type}, {"partner_id", Int64.Type}, {"service_type_id", Int64.Type},
        {"status", type text}, {"report_status", type text},
        {"start_date", type date}, {"end_date", type date}, {"end_date_flag", type text},
        {"duration_days", type number}, {"total_cost_usd", Currency.Type},
        {"beneficiaries", Int64.Type}, {"beneficiaries_male", Int64.Type},
        {"beneficiaries_female", Int64.Type}, {"beneficiaries_under18", Int64.Type},
        {"gender_split_status", type text}, {"beneficiary_outlier", type logical},
        {"cost_per_beneficiary", type number}, {"has_cost", type logical},
        {"has_beneficiaries", type logical}, {"is_completed", type logical},
        {"report_complete", type logical}, {"shared_grant", type logical},
        {"sector_mismatch", type logical}, {"id_reused", type logical},
        {"purpose", type text}, {"achievements", type text}}, "en-US")
in
    Typed

// ---------- query name: fact_sector_budget ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "fact_sector_budget.csv"), [Delimiter = ",", Encoding = 65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"response_key", type text}, {"sector", type text}, {"amount_usd", Currency.Type}}, "en-US")
in
    Typed

// ---------- query name: dim_locality ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_locality.csv"), [Delimiter = ",", Encoding = 65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"locality_id", Int64.Type}, {"locality", type text},
        {"locality_type", type text}, {"latitude", type number}, {"longitude", type number},
        {"display_name", type text}}, "en-US")
in
    Typed

// ---------- query name: dim_partner ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_partner.csv"), [Delimiter = ",", Encoding = 65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"partner_id", Int64.Type}, {"partner", type text}}, "en-US")
in
    Typed

// ---------- query name: dim_service_type ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_service_type.csv"), [Delimiter = ",", Encoding = 65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"service_type_id", Int64.Type}, {"service_type", type text},
        {"service_group", type text}}, "en-US")
in
    Typed

// ---------- query name: dim_status ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_status.csv"), [Delimiter = ",", Encoding = 65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"status", type text}, {"status_order", Int64.Type},
        {"status_group", type text}}, "en-US")
in
    Typed

// ---------- query name: dim_date ----------
let
    Source = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"date", type date}, {"year", Int64.Type},
        {"quarter", type text}, {"year_quarter", type text}, {"month_num", Int64.Type},
        {"month_name", type text}, {"year_month", type text}, {"year_month_label", type text},
        {"year_month_sort", Int64.Type}}, "en-US")
in
    Typed

// =====================================================================
// Option B: read straight from the PostgreSQL database of Phase 4.
// Home > Get data > PostgreSQL database: Server localhost, Database khartoum_humanitarian,
// Data Connectivity mode Import. In the Navigator tick khartoum.fact_responses,
// khartoum.fact_sector_budget, khartoum.dim_locality, khartoum.dim_partner and
// khartoum.dim_service_type, then rename them without the "khartoum " prefix.
// dim_status and dim_date are not in PostgreSQL: load them from the CSV files (Option A blocks).
// Example query for one table:
// let
//     Source = PostgreSQL.Database("localhost", "khartoum_humanitarian"),
//     fact = Source{[Schema = "khartoum", Item = "fact_responses"]}[Data]
// in
//     fact
// Note: the PostgreSQL fact table has fewer columns (no purpose/achievements text);
// the measures in Dashboard_Measures.dax work with both sources.
// =====================================================================
