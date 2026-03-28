/*******************************************************************************
 * 02_oracle_merge_load.sql — MERGE/UPSERT Statement Templates
 * ============================================================================
 * Schema : SYSTEM
 * Purpose: Template MERGE statements for each canonical table.
 *          Actual loading is done via load_new_data.py using these patterns.
 *
 * NOTE: These are documentation/reference templates. The Python loader
 *       executes equivalent MERGE logic programmatically.
 ******************************************************************************/

ALTER SESSION SET CURRENT_SCHEMA = SYSTEM;

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_GEO MERGE
-- ═══════════════════════════════════════════════════════════════════════
-- MERGE INTO DIM_GEO tgt
-- USING (SELECT :1 AS ISO3_OR_CODE, :2 AS COUNTRY_NAME, :3 AS REGION, :4 AS SOURCE FROM DUAL) src
-- ON (tgt.ISO3_OR_CODE = src.ISO3_OR_CODE)
-- WHEN MATCHED THEN UPDATE SET
--   tgt.COUNTRY_NAME = src.COUNTRY_NAME,
--   tgt.REGION = src.REGION,
--   tgt.SOURCE = src.SOURCE
-- WHEN NOT MATCHED THEN INSERT (ISO3_OR_CODE, COUNTRY_NAME, REGION, SOURCE)
--   VALUES (src.ISO3_OR_CODE, src.COUNTRY_NAME, src.REGION, src.SOURCE);

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_TIME MERGE
-- ═══════════════════════════════════════════════════════════════════════
-- MERGE INTO DIM_TIME tgt
-- USING (SELECT :1 AS YEAR_KEY, :2 AS DECADE, :3 AS PERIOD_LABEL FROM DUAL) src
-- ON (tgt.YEAR_KEY = src.YEAR_KEY)
-- WHEN NOT MATCHED THEN INSERT (YEAR_KEY, DECADE, PERIOD_LABEL)
--   VALUES (src.YEAR_KEY, src.DECADE, src.PERIOD_LABEL);

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_SKILL MERGE
-- ═══════════════════════════════════════════════════════════════════════
-- MERGE INTO DIM_SKILL tgt
-- USING (SELECT :1 AS SKILL_CODE, :2 AS SKILL_NAME, :3 AS SKILL_TYPE,
--               :4 AS TAXONOMY_CATEGORY, :5 AS TAXONOMY_LABEL, :6 AS SOURCE FROM DUAL) src
-- ON (tgt.SKILL_CODE = src.SKILL_CODE)
-- WHEN MATCHED THEN UPDATE SET
--   tgt.SKILL_NAME = src.SKILL_NAME,
--   tgt.TAXONOMY_CATEGORY = src.TAXONOMY_CATEGORY,
--   tgt.TAXONOMY_LABEL = src.TAXONOMY_LABEL
-- WHEN NOT MATCHED THEN INSERT (SKILL_CODE, SKILL_NAME, SKILL_TYPE, TAXONOMY_CATEGORY, TAXONOMY_LABEL, SOURCE)
--   VALUES (src.SKILL_CODE, src.SKILL_NAME, src.SKILL_TYPE, src.TAXONOMY_CATEGORY, src.TAXONOMY_LABEL, src.SOURCE);

-- ═══════════════════════════════════════════════════════════════════════
-- FACT_SKILLS MERGE
-- ═══════════════════════════════════════════════════════════════════════
-- MERGE INTO FACT_SKILLS tgt
-- USING (SELECT :1 AS ONET_SOC_CODE, :2 AS SKILL_CODE, :3 AS SKILL_NAME,
--               :4 AS SCALE_ID, :5 AS VALUE_NUM, :6 AS TAXONOMY_CATEGORY,
--               :7 AS DATA_TYPE, :8 AS SOURCE FROM DUAL) src
-- ON (tgt.ONET_SOC_CODE = src.ONET_SOC_CODE AND tgt.SKILL_CODE = src.SKILL_CODE AND tgt.SCALE_ID = src.SCALE_ID)
-- WHEN MATCHED THEN UPDATE SET tgt.VALUE_NUM = src.VALUE_NUM
-- WHEN NOT MATCHED THEN INSERT (ONET_SOC_CODE, SKILL_CODE, SKILL_NAME, SCALE_ID, VALUE_NUM, TAXONOMY_CATEGORY, DATA_TYPE, SOURCE)
--   VALUES (src.ONET_SOC_CODE, src.SKILL_CODE, src.SKILL_NAME, src.SCALE_ID, src.VALUE_NUM, src.TAXONOMY_CATEGORY, src.DATA_TYPE, src.SOURCE);

-- ═══════════════════════════════════════════════════════════════════════
-- FACT_EMPLOYMENT MERGE
-- ═══════════════════════════════════════════════════════════════════════
-- MERGE INTO FACT_EMPLOYMENT tgt
-- USING (SELECT :1 AS REF_AREA, :2 AS ISCO_CODE, :3 AS ISCO_LABEL,
--               :4 AS SEX, :5 AS YEAR_KEY, :6 AS EMPLOYMENT_THOUSANDS, :7 AS SOURCE FROM DUAL) src
-- ON (tgt.REF_AREA = src.REF_AREA AND tgt.ISCO_CODE = src.ISCO_CODE AND tgt.SEX = src.SEX AND tgt.YEAR_KEY = src.YEAR_KEY)
-- WHEN MATCHED THEN UPDATE SET tgt.EMPLOYMENT_THOUSANDS = src.EMPLOYMENT_THOUSANDS
-- WHEN NOT MATCHED THEN INSERT (REF_AREA, ISCO_CODE, ISCO_LABEL, SEX, YEAR_KEY, EMPLOYMENT_THOUSANDS, SOURCE)
--   VALUES (src.REF_AREA, src.ISCO_CODE, src.ISCO_LABEL, src.SEX, src.YEAR_KEY, src.EMPLOYMENT_THOUSANDS, src.SOURCE);

/*******************************************************************************
 * END OF MERGE TEMPLATES
 ******************************************************************************/
