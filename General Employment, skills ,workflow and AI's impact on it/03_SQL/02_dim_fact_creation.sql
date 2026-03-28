-- =====================================================================
-- Dimensional Model Creation (Star Schema Representation)
-- =====================================================================

CREATE TABLE dim_geo AS
SELECT DISTINCT iso3, country_name, region
FROM stg_employment;

CREATE TABLE dim_occupation AS
SELECT DISTINCT isco_code, isco_label
FROM stg_employment;

CREATE TABLE fact_employment AS
SELECT 
    iso3,
    isco_code,
    sex,
    year_key,
    SUM(employment_thousands) * 1000 AS employment_absolute
FROM stg_employment
WHERE isco_code NOT IN ('TOTAL', 'X')
GROUP BY iso3, isco_code, sex, year_key;

CREATE TABLE fact_global_kpis AS
SELECT
    isco_label,
    AvgAIOE_Score,
    AvgTechAISkill_Need,
    AvgHumanSkill_Need,
    AI_Risk_Category
FROM stg_global_kpis;

-- Add Primary and Foreign Keys
ALTER TABLE dim_geo ADD PRIMARY KEY (iso3);
ALTER TABLE dim_occupation ADD PRIMARY KEY (isco_code);
ALTER TABLE fact_employment ADD FOREIGN KEY (iso3) REFERENCES dim_geo(iso3);
ALTER TABLE fact_employment ADD FOREIGN KEY (isco_code) REFERENCES dim_occupation(isco_code);
