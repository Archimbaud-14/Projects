/*******************************************************************************
 * RUN_INSIGHTS.SQL — Oracle SQL Developer-de F5 basin, neticeleri gorun!
 * ============================================================================
 * Addimlar:
 *   1. load_to_oracle.py + load_new_data.py run edin (table-lar yaranir)
 *   2. sql_insights.sql run edin (30 view yaranir)
 *   3. BU fayli run edin (F5) — 30 insight neticesi gorunecek!
 ******************************************************************************/

ALTER SESSION SET CURRENT_SCHEMA = SYSTEM;

-- ═══════════════════════════════════════════════════════════════════════
-- PART A: NEW CANONICAL INSIGHTS (dim_*/fact_* tables)
-- ═══════════════════════════════════════════════════════════════════════

-- Insight 01: Skill Taxonomy Distribution (A–F)
SELECT * FROM vw_insight_01_skill_taxonomy_distribution
ORDER BY taxonomy_category;

-- Insight 02: Top 30 AI-Critical Occupations
SELECT * FROM vw_insight_02_top_ai_occupations
WHERE ai_rank <= 30
ORDER BY ai_rank;

-- Insight 03: AIOE vs Skill Profile (top 20 by exposure)
SELECT * FROM vw_insight_03_aioe_vs_skill_profile
WHERE exposure_quintile = 1
ORDER BY aioe DESC
FETCH FIRST 20 ROWS ONLY;

-- Insight 04: Employment by ISCO Occupation — latest year ranking
SELECT * FROM vw_insight_04_employment_occupation_rank
WHERE year_key = (SELECT MAX(year_key) FROM fact_employment)
ORDER BY emp_rank;

-- Insight 05: Employment YoY Growth by Occupation
SELECT * FROM vw_insight_05_employment_yoy_by_occupation
WHERE yoy_growth_pct IS NOT NULL
  AND year_key >= 2020
ORDER BY year_key DESC, ABS(yoy_growth_pct) DESC
FETCH FIRST 30 ROWS ONLY;

-- Insight 06: Skill Importance Percentiles by Taxonomy (A–F)
SELECT * FROM vw_insight_06_skill_percentiles
ORDER BY taxonomy_category;

-- Insight 07: Occupation Skill Profile Matrix — top 20 occupations x taxonomy %
SELECT * FROM vw_insight_07_occ_skill_profile_matrix
WHERE onet_soc_code IN (
    SELECT onet_soc_code FROM vw_insight_02_top_ai_occupations WHERE ai_rank <= 5
)
ORDER BY onet_soc_code, taxonomy_category;

-- Insight 08: AIOE → ISCO → Global Employment bridge (top 20)
SELECT * FROM vw_insight_08_aioe_global_employment
ORDER BY aioe DESC
FETCH FIRST 20 ROWS ONLY;

-- Insight 09: CORR — Skill Importance vs AIOE Score (per taxonomy)
SELECT * FROM vw_insight_09_corr_skill_vs_aioe
ORDER BY ABS(pearson_corr) DESC;

-- Insight 10: CORR — AI Impact vs Workload by Domain
SELECT * FROM vw_insight_10_corr_domain_ai_impact
ORDER BY avg_ai_impact DESC;

-- Insight 11: Employment Trend Regression — GROWING vs DECLINING
SELECT * FROM vw_insight_11_employment_trend_regression
ORDER BY annual_slope_thsd DESC;

-- Insight 12: Skill ROLLUP — Taxonomy × Data Type subtotals
SELECT * FROM vw_insight_12_skill_rollup
ORDER BY taxonomy_category, data_type;

-- Insight 13: Employment CUBE — ISCO × Sex × Year (2023 only, partial)
SELECT * FROM vw_insight_13_employment_cube
WHERE year_key = 2023 OR year_key IS NULL
ORDER BY isco_code, sex
FETCH FIRST 50 ROWS ONLY;

-- ═══════════════════════════════════════════════════════════════════════
-- PART B: WEF / AI EXPOSURE / EXISTING TABLE INSIGHTS
-- ═══════════════════════════════════════════════════════════════════════

-- Insight 14: Economy WEF Metric Ranking — top 5 per metric
SELECT * FROM (
    SELECT m.*, ROW_NUMBER() OVER (PARTITION BY metric ORDER BY metric_rank) rn
    FROM vw_insight_14_economy_metric_rank m
    WHERE metric_rank <= 5
) WHERE rn <= 30
ORDER BY metric, metric_rank;

-- Insight 15: Economy vs Regional Median Gap
SELECT * FROM vw_insight_15_economy_vs_region_gap
WHERE gap_pct IS NOT NULL
ORDER BY ABS(gap_pct) DESC
FETCH FIRST 20 ROWS ONLY;

-- Insight 16: Top AI-Exposed Occupations (AIOE Rank)
SELECT * FROM vw_insight_16_top_occupations_aioe
WHERE aioe_rank <= 20
ORDER BY aioe_rank;

-- Insight 17: Domain AI Impact Scorecard (NTILE composite)
SELECT * FROM vw_insight_17_domain_scorecard
ORDER BY composite_score;

-- Insight 18: AZ Employment YoY
SELECT * FROM vw_insight_18_az_employment_yoy
WHERE yoy_growth_pct IS NOT NULL
ORDER BY sector, year_key;

-- Insight 19: AZ Wages YoY
SELECT * FROM vw_insight_19_az_wages_yoy
WHERE yoy_growth_pct IS NOT NULL
ORDER BY sector, year_key;

-- Insight 20: Occupation AI Skill Gap — top/bottom by quintile
SELECT * FROM vw_insight_20_occ_ai_skill_gap
WHERE ai_quintile IN (1, 5)
ORDER BY ai_quintile, gap_from_median DESC
FETCH FIRST 30 ROWS ONLY;

-- Insight 21: Employment Concentration (RATIO_TO_REPORT)
SELECT * FROM vw_insight_21_employment_concentration
WHERE pct_of_country_total > 15
ORDER BY pct_of_country_total DESC
FETCH FIRST 30 ROWS ONLY;

-- Insight 22: OECD Skill Coverage ROLLUP
SELECT * FROM vw_insight_22_oecd_skill_coverage
ORDER BY iso3, taxonomy_category;

-- Insight 23: CORR — AIOE × Global Employment
SELECT * FROM vw_insight_23_corr_aioe_employment;

-- Insight 24: Macro YoY — Azerbaijan
SELECT * FROM vw_insight_24_macro_yoy_az
WHERE LOWER(economy) LIKE '%azerbaijan%'
  AND yoy_growth_pct IS NOT NULL
ORDER BY metric, year_key
FETCH FIRST 30 ROWS ONLY;

-- Insight 25: Industry AIIE Deviation from Global Average
SELECT * FROM vw_insight_25_industry_aiie_deviation
ORDER BY aiie_rank;

-- Insight 26: Economy Quartile Segmentation (NTILE)
SELECT * FROM vw_insight_26_economy_quartile
ORDER BY metric, quartile, economy
FETCH FIRST 40 ROWS ONLY;

-- Insight 27: Region Ranking per Metric
SELECT * FROM vw_insight_27_region_metric_rank
ORDER BY metric, metric_rank;

-- Insight 28: AZ Vacancy Demand Volatility
SELECT * FROM vw_insight_28_az_vacancy_volatility
ORDER BY coeff_of_variation DESC;

-- Insight 29: O*NET × OECD Skill Alignment
SELECT * FROM vw_insight_29_onet_oecd_alignment
ORDER BY taxonomy_category;

-- Insight 30: AI Impact Decile — 3 jobs per decile
SELECT * FROM (
    SELECT d.*, ROW_NUMBER() OVER (PARTITION BY impact_decile ORDER BY impact_rank) rn
    FROM vw_insight_30_ai_impact_decile d
) WHERE rn <= 3
ORDER BY impact_decile, rn;


-- ═══════════════════════════════════════════════════════════════════════
-- SUMMARY: Row Counts
-- ═══════════════════════════════════════════════════════════════════════
SELECT '--- CANONICAL ---' AS category, NULL AS total_rows FROM DUAL
UNION ALL SELECT 'DIM_GEO',         COUNT(*) FROM dim_geo
UNION ALL SELECT 'DIM_TIME',        COUNT(*) FROM dim_time
UNION ALL SELECT 'DIM_SKILL',       COUNT(*) FROM dim_skill
UNION ALL SELECT 'DIM_OCCUPATION',  COUNT(*) FROM dim_occupation
UNION ALL SELECT 'DIM_OCC_XWALK',   COUNT(*) FROM dim_occupation_crosswalk
UNION ALL SELECT 'FACT_SKILLS',     COUNT(*) FROM fact_skills
UNION ALL SELECT 'FACT_EMPLOYMENT', COUNT(*) FROM fact_employment
UNION ALL SELECT 'FACT_SKILL_DEMAND', COUNT(*) FROM fact_skill_demand
UNION ALL SELECT '--- WEF/MACRO ---', NULL FROM DUAL
UNION ALL SELECT 'Economy Metrics',  COUNT(*) FROM vw_fact_economy_metric
UNION ALL SELECT 'Region Metrics',   COUNT(*) FROM vw_fact_region_metric
UNION ALL SELECT 'Industry Metrics', COUNT(*) FROM vw_fact_industry_metric
UNION ALL SELECT 'AZ Wages',        COUNT(*) FROM vw_fact_az_wages;
