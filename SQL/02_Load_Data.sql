/* =====================================================================
   Phase 4 - Step 2: load the cleaned CSV into the staging table

   OPTION A (recommended, psql). Open a terminal in the PROJECT ROOT folder
   (the one that contains Dataset\ and SQL\) and run:
     psql -U postgres -d khartoum_humanitarian -f SQL/02_Load_Data.sql
   \copy reads the file from YOUR computer, so no special server permissions are needed.

   OPTION B (pgAdmin). Do not run this file. Instead: in the browser tree open
   Schemas > khartoum > Tables, right-click stg_responses > Import/Export Data...
     Import, File = ...\Dataset\Cleaned_Dataset.csv, Format = csv, Header = ON,
     Encoding = UTF8, Delimiter = ","  -> OK
   ===================================================================== */

SET search_path TO khartoum;
TRUNCATE stg_responses CASCADE;
\copy stg_responses FROM 'Dataset/Cleaned_Dataset.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

SELECT COUNT(*) AS rows_loaded, SUM(total_cost_usd) AS total_cost_usd FROM stg_responses;   -- expect 368 and 3299265.29
