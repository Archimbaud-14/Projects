-- =====================================================================
-- Data Cleaning & Normalization Pipeline (Mock Representation)
-- =====================================================================
-- This script represents the logical workflow of standardizing raw CSV data
-- into analytical tables before feeding into the Power BI Data Model.
-- actual cleaning was primarily handled via Python Pandas pipelines.

-- 1. Standardizing ISCO Occupation Codes and Labels
UPDATE stg_employment
SET isco_label = CASE
    WHEN isco_label LIKE '%1. Managers%' THEN 'Management'
    WHEN isco_label LIKE '%2. Professionals%' THEN 'Specialized Professionals'
    WHEN isco_label LIKE '%3. Technicians%' THEN 'Tech & Associate'
    WHEN isco_label LIKE '%4. Clerical%' THEN 'Clerical & Admin'
    WHEN isco_label LIKE '%5. Service%' THEN 'Service & Sales'
    WHEN isco_label LIKE '%6. Skilled agricultural%' THEN 'Agriculture & Fishery'
    WHEN isco_label LIKE '%7. Craft%' THEN 'Craft & Trades'
    WHEN isco_label LIKE '%8. Plant%' THEN 'Machine Operators'
    WHEN isco_label LIKE '%9. Elementary%' THEN 'Elementary / Manual'
    WHEN isco_label LIKE '%0. Armed forces%' THEN 'Armed Forces'
    WHEN isco_label LIKE '%X.%' THEN 'Unclassified'
    ELSE isco_label
END;

-- 2. Removing Duplicates from Geography Dimension
DELETE FROM dim_geo a
WHERE rowid > (
    SELECT MIN(rowid) FROM dim_geo b
    WHERE a.iso3 = b.iso3
);

-- 3. Handling Null AI Risk Scores (Imputation logic representation)
UPDATE stg_global_kpis
SET AvgAIOE_Score = 0, AI_Risk_Category = 'Not Applicable'
WHERE AvgAIOE_Score IS NULL AND isco_label IN ('Armed Forces', 'Unclassified', 'Total');

COMMIT;
