-- 05_rates.sql: requests per 1,000 residents, by ward, year and group.
--
-- Population is the 2021 Census count for each ward (the latest available by ward).
-- 2026 covers January to October only, so its rate is annualized (x 12 / months covered) and flagged.
-- Requests without a ward (a few dozen) are left out of ward rates but counted in the checks.

CREATE OR REPLACE TABLE census AS
SELECT * FROM read_csv('outputs/ward_census_2021.csv', header = true);

CREATE OR REPLACE TABLE months_covered AS
SELECT year, count(DISTINCT month) AS months
FROM requests
GROUP BY year;

CREATE OR REPLACE TABLE ward_year_group AS
WITH counts AS (
    SELECT r.year, r.ward, g.grp, count(*) AS n_requests
    FROM requests AS r
    JOIN request_groups AS g USING (division, section, request_type)
    WHERE r.ward BETWEEN 1 AND 25
    GROUP BY ALL
)
SELECT c.year,
       m.months,
       m.months < 12                                                   AS partial_year,
       c.ward,
       w.ward_name,
       c.grp,
       c.n_requests,
       w.population,
       round(1000.0 * c.n_requests / w.population * 12 / m.months, 2) AS per_1000_per_year
FROM counts AS c
JOIN months_covered AS m USING (year)
JOIN census AS w USING (ward)
ORDER BY c.year, c.ward, c.grp;

-- One row per ward: average yearly rate over the full years (2024-2025), each group plus the total.
CREATE OR REPLACE TABLE ward_summary AS
WITH full_years AS (
    SELECT ward, grp, avg(per_1000_per_year) AS rate
    FROM ward_year_group
    WHERE NOT partial_year
    GROUP BY ward, grp
),
wide AS (
    PIVOT full_years ON grp USING first(rate) GROUP BY ward
),
recent AS (
    SELECT ward, per_1000_per_year AS public_space_2026
    FROM ward_year_group
    WHERE partial_year AND grp = 'public_space'
)
SELECT w.*,
       round(wide.public_space, 1)    AS public_space,
       round(wide.household, 1)       AS household,
       round(wide.neighbour_bylaw, 1) AS neighbour_bylaw,
       round(wide.animals, 1)         AS animals,
       round(wide.other, 1)           AS other,
       round(wide.public_space + wide.household + wide.neighbour_bylaw + wide.animals + wide.other, 1) AS all_requests,
       round(recent.public_space_2026, 1) AS public_space_2026_annualized
FROM census AS w
JOIN wide USING (ward)
LEFT JOIN recent USING (ward)
ORDER BY w.ward;
