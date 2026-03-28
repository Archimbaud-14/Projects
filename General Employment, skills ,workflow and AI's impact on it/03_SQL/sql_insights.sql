/*******************************************************************************
 * SQL INSIGHTS — AI-FOCUSED ANALYSIS (25+ Insights)
 * ============================================================================
 * Platform : Oracle SQL Developer (SYSTEM schema)
 * Schema   : SYSTEM
 * Date     : 2026-02-27
 *
 * Prerequisites:
 *   1. load_to_oracle.py (existing tables)
 *   2. load_new_data.py  (new dim_*fact_* tables)
 *   3. This file: F5 → all views created
 *
 * Existing tables (from load_to_oracle.py):
 *   ai_exposure_by_occupations__index, __appendix_a, __appendix_b
 *   ai_impact_by_domain__sheet1
 *   macroeconmics_indicators__sheet1
 *   wef_foj25_scrape_all_split__*_{pct,num}
 *   az_employment_*, az_vacancies_*, az_wages_*
 *
 * New canonical tables (from load_new_data.py):
 *   DIM_GEO, DIM_TIME, DIM_SKILL, DIM_OCCUPATION, DIM_OCCUPATION_CROSSWALK
 *   FACT_SKILLS, FACT_EMPLOYMENT, FACT_SKILL_DEMAND
 *
 * Analytic functions used:
 *   RANK, DENSE_RANK, LAG, NTILE, PERCENTILE_CONT, RATIO_TO_REPORT,
 *   CORR, REGR_SLOPE, GROUP BY ROLLUP, GROUP BY CUBE
 ******************************************************************************/

ALTER SESSION SET CURRENT_SCHEMA = SYSTEM;


/******************************************************************************
 * PART 1 — CANONICAL FACT VIEWS (existing data unions, kept for compatibility)
 ******************************************************************************/

CREATE OR REPLACE VIEW vw_fact_economy_metric AS
SELECT economy, region, section, metric_label,
    CASE WHEN REGEXP_LIKE(TO_CHAR(value), '^\s*-?\d+\.?\d*\s*$')
         THEN TO_NUMBER(REGEXP_REPLACE(TO_CHAR(value), '\s', ''))
         ELSE NULL END AS value_num,
    'pct' AS value_type
FROM wef_foj25_scrape_all_split__economies_long_pct WHERE economy IS NOT NULL
UNION ALL
SELECT economy, region, section, metric_label,
    CASE WHEN REGEXP_LIKE(TO_CHAR(value), '^\s*-?\d+\.?\d*\s*$')
         THEN TO_NUMBER(REGEXP_REPLACE(TO_CHAR(value), '\s', ''))
         ELSE NULL END AS value_num,
    'num' AS value_type
FROM wef_foj25_scrape_all_split__economies_long_num WHERE economy IS NOT NULL;

CREATE OR REPLACE VIEW vw_fact_region_metric AS
SELECT region, section, metric_label,
    CASE WHEN REGEXP_LIKE(TO_CHAR(value), '^\s*-?\d+\.?\d*\s*$')
         THEN TO_NUMBER(REGEXP_REPLACE(TO_CHAR(value), '\s', ''))
         ELSE NULL END AS value_num,
    'pct' AS value_type
FROM wef_foj25_scrape_all_split__regions_long_pct WHERE region IS NOT NULL
UNION ALL
SELECT region, section, metric_label,
    CASE WHEN REGEXP_LIKE(TO_CHAR(value), '^\s*-?\d+\.?\d*\s*$')
         THEN TO_NUMBER(REGEXP_REPLACE(TO_CHAR(value), '\s', ''))
         ELSE NULL END AS value_num,
    'num' AS value_type
FROM wef_foj25_scrape_all_split__regions_long_num WHERE region IS NOT NULL;

CREATE OR REPLACE VIEW vw_fact_industry_metric AS
SELECT industry, section, metric_label,
    CASE WHEN REGEXP_LIKE(TO_CHAR(value), '^\s*-?\d+\.?\d*\s*$')
         THEN TO_NUMBER(REGEXP_REPLACE(TO_CHAR(value), '\s', ''))
         ELSE NULL END AS value_num,
    'pct' AS value_type
FROM wef_foj25_scrape_all_split__industries_long_pct WHERE industry IS NOT NULL
UNION ALL
SELECT industry, section, metric_label,
    CASE WHEN REGEXP_LIKE(TO_CHAR(value), '^\s*-?\d+\.?\d*\s*$')
         THEN TO_NUMBER(REGEXP_REPLACE(TO_CHAR(value), '\s', ''))
         ELSE NULL END AS value_num,
    'num' AS value_type
FROM wef_foj25_scrape_all_split__industries_long_num WHERE industry IS NOT NULL;

CREATE OR REPLACE VIEW vw_fact_az_wages AS
SELECT sector, year_key, total AS wage_total, state_sector AS wage_state, non_state_sector AS wage_nonstate
FROM az_wages_4_5
UNION ALL SELECT sector, year_key, total, state_sector, non_state_sector FROM az_wages_4_6
UNION ALL SELECT sector, year_key, total, state_sector, non_state_sector FROM az_wages_4_7
UNION ALL SELECT sector, year_key, total, state_sector, non_state_sector FROM az_wages_4_8
UNION ALL SELECT sector, year_key, total, state_sector, non_state_sector FROM az_wages_dynamics;

CREATE OR REPLACE VIEW vw_fact_macro_long AS
SELECT m.ref_area, m.ref_area_label AS economy, m.indicator_label AS indicator_name,
    m.unit_measure_label AS unit_measure, u.yr AS year_key,
    CASE WHEN REGEXP_LIKE(TO_CHAR(u.val), '^\s*-?\d+\.?\d*(E[+-]?\d+)?\s*$')
         THEN TO_NUMBER(TO_CHAR(u.val)) ELSE NULL END AS value_num
FROM macroeconmics_indicators__sheet1 m
CROSS APPLY (
    SELECT 2000 AS yr, m."2000" AS val FROM DUAL UNION ALL
    SELECT 2001, m."2001" FROM DUAL UNION ALL SELECT 2002, m."2002" FROM DUAL UNION ALL
    SELECT 2003, m."2003" FROM DUAL UNION ALL SELECT 2004, m."2004" FROM DUAL UNION ALL
    SELECT 2005, m."2005" FROM DUAL UNION ALL SELECT 2006, m."2006" FROM DUAL UNION ALL
    SELECT 2007, m."2007" FROM DUAL UNION ALL SELECT 2008, m."2008" FROM DUAL UNION ALL
    SELECT 2009, m."2009" FROM DUAL UNION ALL SELECT 2010, m."2010" FROM DUAL UNION ALL
    SELECT 2011, m."2011" FROM DUAL UNION ALL SELECT 2012, m."2012" FROM DUAL UNION ALL
    SELECT 2013, m."2013" FROM DUAL UNION ALL SELECT 2014, m."2014" FROM DUAL UNION ALL
    SELECT 2015, m."2015" FROM DUAL UNION ALL SELECT 2016, m."2016" FROM DUAL UNION ALL
    SELECT 2017, m."2017" FROM DUAL UNION ALL SELECT 2018, m."2018" FROM DUAL
) u
WHERE m.ref_area_label IS NOT NULL AND u.val IS NOT NULL;


/******************************************************************************
 * PART 2 — 25+ AI-FOCUSED INSIGHT VIEWS
 ******************************************************************************/

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 01: Skill Taxonomy Distribution by Category (A–F) — RATIO_TO_REPORT
-- AI Focus: Shows concentration of AI & Data skills vs Human Skills
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_01_skill_taxonomy_distribution AS
SELECT
    ds.TAXONOMY_CATEGORY,
    ds.TAXONOMY_LABEL,
    COUNT(DISTINCT ds.SKILL_CODE)  AS skill_count,
    COUNT(*)                       AS total_fact_rows,
    ROUND(RATIO_TO_REPORT(COUNT(*)) OVER () * 100, 2) AS pct_of_total
FROM FACT_SKILLS fs
JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
GROUP BY ds.TAXONOMY_CATEGORY, ds.TAXONOMY_LABEL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 02: Top 30 AI-Critical Occupations by Average Skill Importance
-- AI Focus: Which occupations have highest AI-related skill requirements
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_02_top_ai_occupations AS
SELECT * FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY AVG(fs.VALUE_NUM) DESC) AS ai_rank,
        fs.ONET_SOC_CODE,
        occ.SOC_TITLE,
        ROUND(AVG(fs.VALUE_NUM), 3) AS avg_ai_skill_importance,
        COUNT(DISTINCT fs.SKILL_CODE) AS ai_skill_count
    FROM FACT_SKILLS fs
    JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
    LEFT JOIN DIM_OCCUPATION occ ON fs.ONET_SOC_CODE = occ.ONET_SOC_CODE
    WHERE ds.TAXONOMY_CATEGORY = 'A'
      AND fs.SCALE_ID = 'IM'
    GROUP BY fs.ONET_SOC_CODE, occ.SOC_TITLE
) WHERE ai_rank <= 30;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 03: Occupation AI Exposure vs Skill Profile — NTILE + JOIN
-- AI Focus: Cross-reference AIOE exposure with O*NET skill importance
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_03_aioe_vs_skill_profile AS
SELECT
    a.SOC_CODE,
    a.OCCUPATION_TITLE,
    CAST(a.AIOE AS NUMBER)           AS aioe,
    NTILE(5) OVER (ORDER BY CAST(a.AIOE AS NUMBER) DESC) AS exposure_quintile,
    s.avg_ai_skill,
    s.avg_human_skill,
    ROUND(s.avg_ai_skill - s.avg_human_skill, 3) AS ai_vs_human_gap
FROM AI_EXPOSURE_BY_OCCUPATIONS__APPENDIX_A a
LEFT JOIN (
    SELECT
        fs.ONET_SOC_CODE,
        ROUND(AVG(CASE WHEN ds.TAXONOMY_CATEGORY IN ('A','B') THEN fs.VALUE_NUM END), 3) AS avg_ai_skill,
        ROUND(AVG(CASE WHEN ds.TAXONOMY_CATEGORY = 'F' THEN fs.VALUE_NUM END), 3) AS avg_human_skill
    FROM FACT_SKILLS fs
    JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
    WHERE fs.SCALE_ID = 'IM'
    GROUP BY fs.ONET_SOC_CODE
) s ON TRIM(a.SOC_CODE) = SUBSTR(s.ONET_SOC_CODE, 1, 7)
WHERE a.AIOE IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 04: Global Employment by ISCO Occupation — RANK per Year
-- AI Focus: Which occupation groups are growing/declining globally
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_04_employment_occupation_rank AS
SELECT
    fe.YEAR_KEY,
    fe.ISCO_CODE,
    fe.ISCO_LABEL,
    SUM(fe.EMPLOYMENT_THOUSANDS)  AS global_employment_thsd,
    RANK() OVER (PARTITION BY fe.YEAR_KEY
                 ORDER BY SUM(fe.EMPLOYMENT_THOUSANDS) DESC) AS emp_rank
FROM FACT_EMPLOYMENT fe
WHERE fe.ISCO_CODE NOT IN ('TOTAL', 'X')
  AND fe.ISCO_CODE IS NOT NULL
  AND fe.YEAR_KEY IS NOT NULL
GROUP BY fe.YEAR_KEY, fe.ISCO_CODE, fe.ISCO_LABEL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 05: Employment YoY Growth by Occupation — LAG
-- AI Focus: Identifying AI-accelerated job displacement/growth
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_05_employment_yoy_by_occupation AS
SELECT
    ISCO_CODE, ISCO_LABEL, YEAR_KEY, global_emp,
    LAG(global_emp) OVER (PARTITION BY ISCO_CODE ORDER BY YEAR_KEY) AS prev_year_emp,
    CASE WHEN LAG(global_emp) OVER (PARTITION BY ISCO_CODE ORDER BY YEAR_KEY) > 0
         THEN ROUND((global_emp - LAG(global_emp) OVER (
             PARTITION BY ISCO_CODE ORDER BY YEAR_KEY
         )) / LAG(global_emp) OVER (
             PARTITION BY ISCO_CODE ORDER BY YEAR_KEY
         ) * 100, 2)
         ELSE NULL END AS yoy_growth_pct
FROM (
    SELECT ISCO_CODE, ISCO_LABEL, YEAR_KEY,
           SUM(EMPLOYMENT_THOUSANDS) AS global_emp
    FROM FACT_EMPLOYMENT
    WHERE ISCO_CODE NOT IN ('TOTAL', 'X')
    GROUP BY ISCO_CODE, ISCO_LABEL, YEAR_KEY
);

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 06: Skill Importance Percentile by Taxonomy — PERCENTILE_CONT
-- AI Focus: What percentile is each taxonomy category's skill importance?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_06_skill_percentiles AS
SELECT
    ds.TAXONOMY_CATEGORY,
    ds.TAXONOMY_LABEL,
    COUNT(*)                            AS n_observations,
    ROUND(AVG(fs.VALUE_NUM), 3)         AS mean_importance,
    ROUND(PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY fs.VALUE_NUM), 3) AS p25,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY fs.VALUE_NUM), 3) AS median,
    ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY fs.VALUE_NUM), 3) AS p75,
    ROUND(PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY fs.VALUE_NUM), 3) AS p90
FROM FACT_SKILLS fs
JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
WHERE fs.SCALE_ID = 'IM'
GROUP BY ds.TAXONOMY_CATEGORY, ds.TAXONOMY_LABEL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 07: Occupation Skill Profile Matrix — RATIO_TO_REPORT within Occ
-- AI Focus: For each occupation, what % of skills are AI vs Human
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_07_occ_skill_profile_matrix AS
SELECT
    fs.ONET_SOC_CODE,
    o.SOC_TITLE,
    ds.TAXONOMY_CATEGORY,
    ds.TAXONOMY_LABEL,
    ROUND(AVG(fs.VALUE_NUM), 3) AS avg_importance,
    ROUND(RATIO_TO_REPORT(AVG(fs.VALUE_NUM)) OVER (
        PARTITION BY fs.ONET_SOC_CODE
    ) * 100, 2) AS pct_of_occ_total
FROM FACT_SKILLS fs
JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
LEFT JOIN DIM_OCCUPATION o ON fs.ONET_SOC_CODE = o.ONET_SOC_CODE
WHERE fs.SCALE_ID = 'IM'
GROUP BY fs.ONET_SOC_CODE, o.SOC_TITLE, ds.TAXONOMY_CATEGORY, ds.TAXONOMY_LABEL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 08: SOC↔ISCO Bridge — AI-Exposed Occupations Mapped to Global Employment
-- AI Focus: Links US AI exposure data to global employment statistics
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_08_aioe_global_employment AS
SELECT
    a.SOC_CODE,
    a.OCCUPATION_TITLE,
    CAST(a.AIOE AS NUMBER) AS aioe,
    xw.ISCO08_CODE,
    xw.ISCO08_TITLE,
    NVL(emp.total_global_emp, 0) AS global_employment_thsd
FROM AI_EXPOSURE_BY_OCCUPATIONS__APPENDIX_A a
JOIN DIM_OCCUPATION_CROSSWALK xw
    ON TRIM(a.SOC_CODE) = TRIM(SUBSTR(xw.SOC_CODE, 1, 7))
LEFT JOIN (
    SELECT ISCO_CODE, SUM(EMPLOYMENT_THOUSANDS) AS total_global_emp
    FROM FACT_EMPLOYMENT
    WHERE YEAR_KEY = (SELECT MAX(YEAR_KEY) FROM FACT_EMPLOYMENT)
    GROUP BY ISCO_CODE
) emp ON SUBSTR(xw.ISCO08_CODE, 1, 1) = emp.ISCO_CODE
WHERE a.AIOE IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 09: CORR — AI Skill Importance vs AIOE Score per Occupation
-- AI Focus: Statistical correlation between skill requirements and AI exposure
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_09_corr_skill_vs_aioe AS
SELECT
    ds.TAXONOMY_CATEGORY,
    ds.TAXONOMY_LABEL,
    COUNT(*) AS n_pairs,
    ROUND(CORR(fs.VALUE_NUM, CAST(a.AIOE AS NUMBER)), 4) AS pearson_corr,
    ROUND(REGR_SLOPE(fs.VALUE_NUM, CAST(a.AIOE AS NUMBER)), 4) AS regr_slope,
    ROUND(REGR_INTERCEPT(fs.VALUE_NUM, CAST(a.AIOE AS NUMBER)), 4) AS regr_intercept,
    ROUND(REGR_R2(fs.VALUE_NUM, CAST(a.AIOE AS NUMBER)), 4) AS r_squared
FROM FACT_SKILLS fs
JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
JOIN AI_EXPOSURE_BY_OCCUPATIONS__APPENDIX_A a
    ON SUBSTR(fs.ONET_SOC_CODE, 1, 7) = TRIM(a.SOC_CODE)
WHERE fs.SCALE_ID = 'IM'
  AND a.AIOE IS NOT NULL
GROUP BY ds.TAXONOMY_CATEGORY, ds.TAXONOMY_LABEL
HAVING COUNT(*) >= 10;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 10: CORR — AI Impact vs Skill Level by Domain
-- AI Focus: Does higher AI impact domain require different skill profiles?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_10_corr_domain_ai_impact AS
SELECT
    d.DOMAIN,
    COUNT(*) AS n_jobs,
    ROUND(AVG(CAST(d.AI_IMPACT AS NUMBER)), 4) AS avg_ai_impact,
    ROUND(CORR(CAST(d.AI_IMPACT AS NUMBER), CAST(d.AI_WORKLOAD_RATIO AS NUMBER)), 4) AS corr_impact_workload,
    ROUND(REGR_SLOPE(CAST(d.AI_IMPACT AS NUMBER), CAST(d.AI_WORKLOAD_RATIO AS NUMBER)), 4) AS slope_impact_workload,
    ROUND(CORR(CAST(d.AI_IMPACT AS NUMBER), CAST(d.TASKS AS NUMBER)), 4) AS corr_impact_tasks
FROM AI_IMPACT_BY_DOMAIN__SHEET1 d
WHERE d.AI_IMPACT IS NOT NULL
  AND d.AI_WORKLOAD_RATIO IS NOT NULL
GROUP BY d.DOMAIN
HAVING COUNT(*) >= 5;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 11: REGR_SLOPE — Employment Trend Regression per ISCO Group
-- AI Focus: Which occupation groups have steepest growth/decline trend?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_11_employment_trend_regression AS
SELECT
    ISCO_CODE,
    ISCO_LABEL,
    COUNT(*) AS n_years,
    ROUND(REGR_SLOPE(emp_total, YEAR_KEY), 2) AS annual_slope_thsd,
    ROUND(REGR_R2(emp_total, YEAR_KEY), 4) AS r_squared,
    ROUND(REGR_INTERCEPT(emp_total, YEAR_KEY), 2) AS intercept,
    CASE WHEN REGR_SLOPE(emp_total, YEAR_KEY) > 0 THEN 'GROWING'
         WHEN REGR_SLOPE(emp_total, YEAR_KEY) < 0 THEN 'DECLINING'
         ELSE 'STABLE' END AS trend_direction
FROM (
    SELECT ISCO_CODE, ISCO_LABEL, YEAR_KEY,
           SUM(EMPLOYMENT_THOUSANDS) AS emp_total
    FROM FACT_EMPLOYMENT
    WHERE ISCO_CODE NOT IN ('TOTAL', 'X')
    GROUP BY ISCO_CODE, ISCO_LABEL, YEAR_KEY
)
GROUP BY ISCO_CODE, ISCO_LABEL
HAVING COUNT(*) >= 3;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 12: GROUP BY ROLLUP — Skill Taxonomy × Occupation Type Summary
-- AI Focus: Multi-level skill summary with subtotals
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_12_skill_rollup AS
SELECT
    NVL(ds.TAXONOMY_CATEGORY, '(ALL)') AS taxonomy_category,
    NVL(fs.DATA_TYPE, '(ALL)')         AS data_type,
    COUNT(*)                            AS n_records,
    ROUND(AVG(fs.VALUE_NUM), 3)         AS avg_importance,
    ROUND(MIN(fs.VALUE_NUM), 3)         AS min_importance,
    ROUND(MAX(fs.VALUE_NUM), 3)         AS max_importance
FROM FACT_SKILLS fs
JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
WHERE fs.SCALE_ID = 'IM'
GROUP BY ROLLUP(ds.TAXONOMY_CATEGORY, fs.DATA_TYPE);

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 13: GROUP BY CUBE — Employment × Occupation × Year Summary
-- AI Focus: All possible aggregation combinations for employment analysis
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_13_employment_cube AS
SELECT
    NVL(fe.ISCO_CODE, '(ALL)')   AS isco_code,
    NVL(fe.SEX, '(ALL)')         AS sex,
    fe.YEAR_KEY,
    COUNT(*)                      AS n_countries,
    ROUND(SUM(fe.EMPLOYMENT_THOUSANDS), 1) AS total_emp_thsd,
    ROUND(AVG(fe.EMPLOYMENT_THOUSANDS), 1) AS avg_emp_per_country
FROM FACT_EMPLOYMENT fe
WHERE fe.ISCO_CODE NOT IN ('TOTAL', 'X')
  AND fe.YEAR_KEY >= 2015
GROUP BY CUBE(fe.ISCO_CODE, fe.SEX, fe.YEAR_KEY);

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 14: Economy WEF Metric Ranking — RANK() partitioned
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_14_economy_metric_rank AS
SELECT
    RANK() OVER (PARTITION BY metric_label ORDER BY value_num DESC) AS metric_rank,
    economy, region, metric_label AS metric, ROUND(value_num, 4) AS value_num
FROM vw_fact_economy_metric
WHERE value_num IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 15: Economy vs Regional Median Gap — PERCENTILE_CONT
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_15_economy_vs_region_gap AS
SELECT
    e.economy, e.region, e.metric_label AS metric,
    ROUND(e.value_num, 4)   AS economy_value,
    ROUND(rm.region_median, 4) AS region_median,
    ROUND(e.value_num - rm.region_median, 4) AS gap_from_median,
    CASE WHEN rm.region_median != 0
         THEN ROUND((e.value_num - rm.region_median) / ABS(rm.region_median) * 100, 2)
         ELSE NULL END AS gap_pct
FROM vw_fact_economy_metric e
JOIN (
    SELECT region, metric_label,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY value_num) AS region_median
    FROM vw_fact_economy_metric WHERE value_num IS NOT NULL
    GROUP BY region, metric_label
) rm ON e.region = rm.region AND e.metric_label = rm.metric_label
WHERE e.value_num IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 16: Top AI-Exposed Occupations with AIOE — RANK
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_16_top_occupations_aioe AS
SELECT
    RANK() OVER (ORDER BY CAST(aioe AS NUMBER) DESC) AS aioe_rank,
    soc_code, occupation_title, CAST(aioe AS NUMBER) AS aioe
FROM ai_exposure_by_occupations__appendix_a
WHERE aioe IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 17: Domain AI Impact Scorecard — NTILE composite
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_17_domain_scorecard AS
SELECT
    domain,
    ROUND(avg_impact, 4) AS avg_impact,
    ROUND(avg_tasks, 2) AS avg_tasks,
    ROUND(avg_models, 2) AS avg_models,
    NTILE(4) OVER (ORDER BY avg_impact DESC) AS impact_quartile,
    NTILE(4) OVER (ORDER BY avg_tasks DESC)  AS tasks_quartile,
    ROUND((NTILE(4) OVER (ORDER BY avg_impact DESC)
         + NTILE(4) OVER (ORDER BY avg_tasks DESC)
         + NTILE(4) OVER (ORDER BY avg_models DESC)) / 3.0, 2) AS composite_score
FROM (
    SELECT domain,
           AVG(CAST(ai_impact AS NUMBER)) AS avg_impact,
           AVG(CAST(tasks AS NUMBER)) AS avg_tasks,
           AVG(CAST(ai_models AS NUMBER)) AS avg_models
    FROM ai_impact_by_domain__sheet1
    WHERE ai_impact IS NOT NULL
    GROUP BY domain
);

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 18: AZ Employment YoY — LAG
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_18_az_employment_yoy AS
SELECT sector, year_key,
    ROUND(employment_thsd, 2) AS employment_thsd,
    ROUND(LAG(employment_thsd) OVER (PARTITION BY sector ORDER BY year_key), 2) AS prev_year,
    CASE WHEN LAG(employment_thsd) OVER (PARTITION BY sector ORDER BY year_key) > 0
         THEN ROUND((employment_thsd - LAG(employment_thsd) OVER (
             PARTITION BY sector ORDER BY year_key
         )) / ABS(LAG(employment_thsd) OVER (
             PARTITION BY sector ORDER BY year_key)) * 100, 2)
         ELSE NULL END AS yoy_growth_pct
FROM az_employment_by_sector
WHERE employment_thsd IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 19: AZ Wages YoY — LAG
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_19_az_wages_yoy AS
SELECT sector, year_key,
    ROUND(wage_total, 2) AS wage_total,
    ROUND(LAG(wage_total) OVER (PARTITION BY sector ORDER BY year_key), 2) AS prev_year_wage,
    CASE WHEN LAG(wage_total) OVER (PARTITION BY sector ORDER BY year_key) > 0
         THEN ROUND((wage_total - LAG(wage_total) OVER (
             PARTITION BY sector ORDER BY year_key
         )) / ABS(LAG(wage_total) OVER (
             PARTITION BY sector ORDER BY year_key)) * 100, 2)
         ELSE NULL END AS yoy_growth_pct
FROM vw_fact_az_wages
WHERE wage_total IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 20: Occupation Skill Gap Analysis — AI Skills vs Median
-- AI Focus: Identifies occupations with above/below median AI skill needs
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_20_occ_ai_skill_gap AS
SELECT
    fs.ONET_SOC_CODE,
    o.SOC_TITLE,
    ROUND(AVG(fs.VALUE_NUM), 3) AS occ_avg_ai_importance,
    ROUND(m.global_median, 3)   AS global_ai_median,
    ROUND(AVG(fs.VALUE_NUM) - m.global_median, 3) AS gap_from_median,
    NTILE(5) OVER (ORDER BY AVG(fs.VALUE_NUM) DESC) AS ai_quintile
FROM FACT_SKILLS fs
JOIN DIM_SKILL ds ON fs.SKILL_CODE = ds.SKILL_CODE
LEFT JOIN DIM_OCCUPATION o ON fs.ONET_SOC_CODE = o.ONET_SOC_CODE
CROSS JOIN (
    SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY fs2.VALUE_NUM) AS global_median
    FROM FACT_SKILLS fs2
    JOIN DIM_SKILL ds2 ON fs2.SKILL_CODE = ds2.SKILL_CODE
    WHERE ds2.TAXONOMY_CATEGORY = 'A' AND fs2.SCALE_ID = 'IM'
) m
WHERE ds.TAXONOMY_CATEGORY = 'A'
  AND fs.SCALE_ID = 'IM'
GROUP BY fs.ONET_SOC_CODE, o.SOC_TITLE, m.global_median;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 21: Country Employment Concentration by Occupation — RATIO_TO_REPORT
-- AI Focus: How concentrated is each country's employment in specific occupations?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_21_employment_concentration AS
SELECT
    fe.REF_AREA,
    fe.ISCO_CODE,
    fe.ISCO_LABEL,
    fe.YEAR_KEY,
    fe.EMPLOYMENT_THOUSANDS,
    ROUND(RATIO_TO_REPORT(fe.EMPLOYMENT_THOUSANDS) OVER (
        PARTITION BY fe.REF_AREA, fe.YEAR_KEY
    ) * 100, 2) AS pct_of_country_total
FROM FACT_EMPLOYMENT fe
WHERE fe.ISCO_CODE NOT IN ('TOTAL', 'X')
  AND fe.YEAR_KEY = (SELECT MAX(YEAR_KEY) FROM FACT_EMPLOYMENT)
  AND fe.EMPLOYMENT_THOUSANDS > 0;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 22: OECD Skill Taxonomy Coverage by Country — ROLLUP
-- AI Focus: Which OECD countries have most AI&Data skill coverage?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_22_oecd_skill_coverage AS
SELECT
    NVL(fsd.ISO3, '(ALL)')              AS iso3,
    NVL(fsd.TAXONOMY_CATEGORY, '(ALL)') AS taxonomy_category,
    COUNT(DISTINCT fsd.SKILL_NAME)       AS skill_count,
    COUNT(*)                             AS total_records
FROM FACT_SKILL_DEMAND fsd
GROUP BY ROLLUP(fsd.ISO3, fsd.TAXONOMY_CATEGORY);

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 23: CORR — AI Exposure × Employment Volume (ISCO bridged)
-- AI Focus: Do high-AI-exposure occupations employ more or fewer people?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_23_corr_aioe_employment AS
SELECT
    'Global' AS scope,
    COUNT(*) AS n_pairs,
    ROUND(CORR(aioe_val, emp_thsd), 4) AS corr_aioe_employment,
    ROUND(REGR_SLOPE(emp_thsd, aioe_val), 2) AS slope,
    ROUND(REGR_R2(emp_thsd, aioe_val), 4) AS r_squared
FROM (
    SELECT
        CAST(a.AIOE AS NUMBER) AS aioe_val,
        SUM(NVL(fe.EMPLOYMENT_THOUSANDS, 0)) AS emp_thsd
    FROM AI_EXPOSURE_BY_OCCUPATIONS__APPENDIX_A a
    JOIN DIM_OCCUPATION_CROSSWALK xw
        ON TRIM(a.SOC_CODE) = TRIM(SUBSTR(xw.SOC_CODE, 1, 7))
    LEFT JOIN (
        SELECT ISCO_CODE, EMPLOYMENT_THOUSANDS
        FROM FACT_EMPLOYMENT
        WHERE YEAR_KEY = (SELECT MAX(YEAR_KEY) FROM FACT_EMPLOYMENT)
    ) fe ON SUBSTR(xw.ISCO08_CODE, 1, 1) = fe.ISCO_CODE
    WHERE a.AIOE IS NOT NULL
    GROUP BY a.SOC_CODE, a.OCCUPATION_TITLE, CAST(a.AIOE AS NUMBER)
);

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 24: Macro Indicator YoY Growth — Azerbaijan Focus — LAG
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_24_macro_yoy_az AS
SELECT economy, indicator_name AS metric, year_key,
    ROUND(value_num, 2) AS value_num,
    ROUND(LAG(value_num) OVER (PARTITION BY economy, indicator_name ORDER BY year_key), 2) AS prev_value,
    CASE WHEN LAG(value_num) OVER (PARTITION BY economy, indicator_name ORDER BY year_key) IS NOT NULL
          AND LAG(value_num) OVER (PARTITION BY economy, indicator_name ORDER BY year_key) != 0
         THEN ROUND((value_num - LAG(value_num) OVER (
             PARTITION BY economy, indicator_name ORDER BY year_key
         )) / ABS(LAG(value_num) OVER (
             PARTITION BY economy, indicator_name ORDER BY year_key)) * 100, 2)
         ELSE NULL END AS yoy_growth_pct
FROM vw_fact_macro_long
WHERE value_num IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 25: Industry AIIE vs Global Average — Deviation Analysis
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_25_industry_aiie_deviation AS
SELECT
    b.industry_title,
    ROUND(CAST(b.aiie AS NUMBER), 4) AS aiie,
    ROUND(g.global_avg, 4) AS global_avg_aiie,
    ROUND(CAST(b.aiie AS NUMBER) - g.global_avg, 4) AS deviation,
    DENSE_RANK() OVER (ORDER BY CAST(b.aiie AS NUMBER) DESC) AS aiie_rank,
    CASE WHEN g.global_avg != 0
         THEN ROUND((CAST(b.aiie AS NUMBER) - g.global_avg) / g.global_avg * 100, 2)
         ELSE NULL END AS deviation_pct
FROM ai_exposure_by_occupations__appendix_b b
CROSS JOIN (
    SELECT AVG(CAST(aiie AS NUMBER)) AS global_avg
    FROM ai_exposure_by_occupations__appendix_b WHERE aiie IS NOT NULL
) g
WHERE b.aiie IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 26: Economy Quartile Segmentation per WEF Metric — NTILE(4)
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_26_economy_quartile AS
SELECT economy, region, metric_label AS metric,
    ROUND(value_num, 4) AS value_num,
    NTILE(4) OVER (PARTITION BY metric_label ORDER BY value_num DESC) AS quartile,
    CASE NTILE(4) OVER (PARTITION BY metric_label ORDER BY value_num DESC)
        WHEN 1 THEN 'Top Quartile' WHEN 2 THEN 'Above Average'
        WHEN 3 THEN 'Below Average' WHEN 4 THEN 'Bottom Quartile'
    END AS quartile_label
FROM vw_fact_economy_metric WHERE value_num IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 27: Region Ranking per Metric — DENSE_RANK
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_27_region_metric_rank AS
SELECT
    DENSE_RANK() OVER (PARTITION BY metric_label ORDER BY value_num DESC) AS metric_rank,
    region, section, metric_label AS metric, ROUND(value_num, 4) AS value_num
FROM vw_fact_region_metric WHERE value_num IS NOT NULL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 28: AZ Vacancy Demand Volatility — CV Analysis
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_28_az_vacancy_volatility AS
SELECT sector, COUNT(*) AS n_years,
    ROUND(MIN(vacancies), 0) AS min_vac, ROUND(MAX(vacancies), 0) AS max_vac,
    ROUND(AVG(vacancies), 0) AS avg_vac,
    CASE WHEN AVG(vacancies) != 0
         THEN ROUND(STDDEV(vacancies) / ABS(AVG(vacancies)) * 100, 2)
         ELSE NULL END AS coeff_of_variation
FROM az_vacancies_by_sector
WHERE vacancies IS NOT NULL
GROUP BY sector HAVING COUNT(*) >= 2;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 29: Cross-Dataset Skill Alignment — O*NET × OECD
-- AI Focus: How well do O*NET skill names align with OECD skill categories?
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_29_onet_oecd_alignment AS
SELECT
    ds.TAXONOMY_CATEGORY,
    ds.TAXONOMY_LABEL,
    SUM(CASE WHEN ds.SOURCE LIKE 'ONET%' THEN 1 ELSE 0 END) AS onet_skill_count,
    SUM(CASE WHEN ds.SOURCE LIKE 'OECD%' THEN 1 ELSE 0 END) AS oecd_skill_count,
    COUNT(*) AS total_skills
FROM DIM_SKILL ds
GROUP BY ds.TAXONOMY_CATEGORY, ds.TAXONOMY_LABEL;

-- ═══════════════════════════════════════════════════════════════════════
-- INSIGHT 30: AI Impact Decile — Job Distribution — NTILE(10)
-- ═══════════════════════════════════════════════════════════════════════
CREATE OR REPLACE VIEW vw_insight_30_ai_impact_decile AS
SELECT
    job_titiles AS job_title, domain,
    ROUND(CAST(ai_impact AS NUMBER), 4) AS ai_impact,
    NTILE(10) OVER (ORDER BY CAST(ai_impact AS NUMBER) DESC) AS impact_decile,
    RANK() OVER (ORDER BY CAST(ai_impact AS NUMBER) DESC)    AS impact_rank
FROM ai_impact_by_domain__sheet1
WHERE ai_impact IS NOT NULL;


/******************************************************************************
 * END OF INSIGHTS SCRIPT
 * Total: 30 insight views
 * Analytics used: RANK, DENSE_RANK, LAG, NTILE, PERCENTILE_CONT,
 *                 RATIO_TO_REPORT, CORR, REGR_SLOPE, REGR_R2, REGR_INTERCEPT,
 *                 GROUP BY ROLLUP, GROUP BY CUBE
 ******************************************************************************/
