-- 02_load.sql: load Toronto 311 requests into DuckDB and repair the source files.
--
-- The City's yearly CSVs have two quirks:
--   1. They are Latin-1 encoded, not UTF-8 (for example "CaféTO").
--   2. Three names contain a comma but are not quoted, which shifts the columns in about 8% of rows:
--      'Parks, Forestry & Recreation', 'Environment, Climate & Forestry' (divisions) and
--      'Transfer, Disposal & Operations' (a section).
-- So each row is read as one line of text, the commas inside those three names are protected with a
-- placeholder (§), and only then is the line split into its 9 fields.
-- The two "Intersection Street" fields are not kept: the analysis does not need street names.

CREATE OR REPLACE TABLE raw_lines AS
SELECT filename, line
FROM read_csv('data/raw/SR*.csv',
              columns = {'line': 'VARCHAR'}, delim = chr(1), quote = '', escape = '',
              header = true, encoding = 'latin-1', filename = true);

CREATE OR REPLACE TABLE split_lines AS
SELECT filename,
       string_split(
         replace(replace(replace(line,
           'Parks, Forestry & Recreation',    'Parks§ Forestry & Recreation'),
           'Environment, Climate & Forestry', 'Environment§ Climate & Forestry'),
           'Transfer, Disposal & Operations', 'Transfer§ Disposal & Operations'),
         ',') AS f
FROM raw_lines;

-- Rows that still do not have 9 fields are kept aside (the checks require this table to be empty).
CREATE OR REPLACE TABLE rejected_lines AS
SELECT filename, f FROM split_lines WHERE len(f) <> 9;

CREATE OR REPLACE TABLE requests AS
SELECT
    CAST(substr(f[1], 1, 19) AS TIMESTAMP)                          AS created_at,
    year(CAST(substr(f[1], 1, 19) AS TIMESTAMP))                     AS year,
    month(CAST(substr(f[1], 1, 19) AS TIMESTAMP))                    AS month,
    trim(f[2])                                                       AS status,
    CASE WHEN regexp_matches(trim(f[3]), '^M[0-9][A-Z]$') THEN trim(f[3]) END AS fsa,
    trim(f[3]) = 'Intersection'                                      AS at_intersection,
    TRY_CAST(regexp_extract(f[6], '\((\d+)\)\s*$', 1) AS INTEGER)    AS ward,
    trim(f[7])                                                       AS request_type,
    replace(trim(f[8]), '§', ',')                                    AS division,
    replace(trim(f[9]), '§', ',')                                    AS section
FROM split_lines
WHERE len(f) = 9;
