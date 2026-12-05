-- 04_groups.sql: sort the ~900 request types into five groups.
--
-- The question is who *reports*. Some requests are tied to owning or living in a house (bins, the water
-- service line, the tree in front of your lot), so wards with more houses will file more of them whatever
-- their income. Public-space problems (potholes, litter, illegal dumping, broken signals, park upkeep) can be
-- reported by anyone who walks past, so they are the fairest test of a reporting gap.
--
--   public_space      problems on streets, sidewalks, parks and public water infrastructure
--   household         services to a home: waste collection, water service line, trees, driveways
--   neighbour_bylaw   complaints about someone else: noise, property standards, zoning, private trees
--   animals           Toronto Animal Services (mostly wildlife)
--   other             311 information, staff/service complaints, records, and requests with unknown division
--
-- Rules are applied in order; the first match wins. The full mapping, with counts, is written to
-- outputs/request_groups.csv so anyone can audit it.

CREATE OR REPLACE TABLE request_groups AS
WITH types AS (
    SELECT division, section, request_type, count(*) AS n_requests
    FROM requests
    GROUP BY ALL
)
SELECT *,
    CASE
        -- other: information, feedback about the City's own service, records, unknown division
        WHEN division IN ('311', 'Unknown') THEN 'other'
        WHEN section = 'Business Operations Management' THEN 'other'
        WHEN section = 'Transfer, Disposal & Operations' THEN 'other'
        WHEN request_type ILIKE '%complaint - %' OR request_type ILIKE 'Staff Conduct%'
          OR request_type ILIKE 'Dispute SR Status%' OR request_type ILIKE '%Timeliness%'
          OR request_type ILIKE '%Compliment%' THEN 'other'

        -- animals
        WHEN section = 'Toronto Animal Services' OR request_type ILIKE 'Coyote%' THEN 'animals'

        -- household items that sit inside otherwise public divisions
        WHEN division = 'Transportation Services' AND request_type ILIKE '%driveway%' THEN 'household'

        -- public space
        WHEN division IN ('Transportation Services', 'Parks and Recreation') THEN 'public_space'
        WHEN section = 'Parks Enforcement' THEN 'public_space'
        WHEN division = 'Solid Waste Management Services'
         AND (section IN ('Litter Operations', 'Collections and Litter Operations')
              OR request_type ILIKE '%litter%' OR request_type ILIKE '%illegal dumping%'
              OR request_type ILIKE '%needle%' OR request_type ILIKE 'Bike Removal%') THEN 'public_space'
        WHEN division = 'Toronto Water'
         AND (request_type ILIKE 'Hydrant%' OR request_type ILIKE 'Sink Hole%' OR request_type ILIKE 'Maintenance Hole%'
              OR request_type ILIKE 'Catch basin%' OR request_type ILIKE 'Watermain%'
              OR request_type ILIKE 'Pollution Spill%' OR request_type ILIKE 'Sewer Odour%') THEN 'public_space'
        WHEN section = 'Waste Enforcement'
         AND (request_type ILIKE '%City Property%') THEN 'public_space'

        -- complaints about neighbours, landlords, businesses or private trees
        WHEN section IN ('Investigation Services', 'Bylaw Enforcement', 'Business Licensing Enforcement',
                         'Waste Enforcement', 'Tree Protection and Plan Review') THEN 'neighbour_bylaw'
        WHEN division = 'Municipal Licensing & Standards' THEN 'neighbour_bylaw'

        -- household services
        WHEN division IN ('Solid Waste Management Services', 'Toronto Water') THEN 'household'
        WHEN division IN ('Environment, Climate & Forestry', 'Parks, Forestry & Recreation') THEN 'household'

        ELSE 'unassigned'
    END AS grp
FROM types;
