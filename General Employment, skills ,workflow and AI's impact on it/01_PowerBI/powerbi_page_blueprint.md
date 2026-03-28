# Power BI Report Blueprint

> 5 pages · Star-schema model · Native visuals only
> Dataset path: `./DB/CURATED/` (7 tables) + 3 Excel imports

---

## Data Model Reference

| Table | Type | Key Columns | Rows |
|---|---|---|---|
| `dim_geo` | Dim | `iso3_or_code`, `country_name`, `region` | 215 |
| `dim_time` | Dim | `year_key`, `decade`, `period_label` | 16 |
| `dim_skill` | Dim | `skill_code`, `skill_name`, `skill_type`, `taxonomy_category`, `taxonomy_label` | 123 |
| `dim_occupation` | Dim | `onet_soc_code`, `soc_title` | 1 017 |
| `dim_occupation_crosswalk` | Bridge | `soc_code`, `soc_title`, `isco08_code`, `isco08_title` | 1 125 |
| `fact_employment` | Fact | `ref_area`, `isco_code`, `isco_label`, `sex`, `year_key`, `employment_thousands` | 45 914 |
| `fact_skills` | Fact | `onet_soc_code`, `skill_code`, `skill_name`, `scale_id`, `value_num`, `taxonomy_category`, `data_type` | 155 558 |
| `fact_skill_demand` | Fact | `iso3`, `country_name`, `skill_name`, `skill_type`, `taxonomy_category`, `value_raw`, `value_num` | 1 330 |

### Additional Excel Imports (for Page 4: AI Exposure & Impact)

| Source File | Sheet | Import As | Key Columns | Rows |
|---|---|---|---|---|
| `AI exposure by Occupations.xlsx` | Appendix A | `AppendixA_AIOE` | `SOC_Code`, `Occupation_Title`, `AIOE` | ~800 |
| `AI exposure by Occupations.xlsx` | Appendix B | `AppendixB_AIIE` | `NAICS`, `Industry_Title`, `AIIE` | ~270 |
| `AI impact by domain.xlsx` | Sheet1 | `AI_Impact_Domain` | `Job_Title`, `AI_Impact`, `Tasks`, `AI_Models`, `AI_Workload_Ratio`, `Domain` | ~4,700 |

**Import method:** Get Data → Excel → select sheet → Load. No transformations needed (clean numeric data).

### Taxonomy Legend

| Code | Label | Direction |
|---|---|---|
| A | AI & Data | Surplus |
| B | Software & Automation | Surplus |
| C | Cloud & Platforms | Mild surplus |
| D | Cybersecurity & Risk | Balance |
| E | Business Digital Skills | Shortage |
| F | Human Skills | Shortage |

### Key Data Caveats

- `fact_skill_demand` covers **38 OECD countries only** — Azerbaijan (AZE) is NOT included.
- Azerbaijan employment data spans **2010-2014 only** (5 years, 168 rows total).
- `fact_skills` uses two `scale_id` values: **IM** (Importance) and **LV** (Level).

---

## Global DAX Measures (shared across pages)

> **⚠️ RƏQƏM FORMATLARI ÜÇÜN ÇOX ÖNƏMLİ QEYD:** Aşağıdakı DAX düsturlarını Power BI-da yaratdıqdan sonra, mütləq onların adının üstünə vurub yuxarıdakı "Measure Tools" panelindən formatını tənzimlə!
> * Məsələn, **TotalEmployment** ölçüsünü seçib yuxarıdan `,` (vergül) işarəsinə vur, beləcə `124328994` rəqəmi gözəl bir `124,328,994` olacaq.
> * Və ya **TotalEmployment_M** (Milyon) üçün `,` vurub sonuna qəşəng bir `M` hərfi artıra bilərsən. DAX yalnız riyaziyyatı edir, gözəlliyi sən yuxarıdan verirsən!

```dax
-- Mərkəzi Qlobal Rəqəm üçün (Kartlar, Xəritələr və Area Chart üçün)
TotalEmployment =
    CALCULATE(
        SUM(fact_employment[employment_thousands]) * 1000,
        fact_employment[sex] = "Total",
        fact_employment[isco_code] = "TOTAL",
        FILTER(
            ALL(dim_time),
            dim_time[year_key] = MAX(dim_time[year_key])
        )
    )

-- Page 1 Donut Chart üçün Xüsusi Ölçü (Peşələrin paylanması)
-- Qeyd: Bu ölçü 'TOTAL' və qeyri-müəyyən '08' qrupunu çıxarır ki, yalnız təmiz peşələr cəmlənsin.
TotalEmployment_Donut = 
    CALCULATE(
        SUM(fact_employment[employment_thousands]) * 1000,
        fact_employment[sex] = "Total",
        NOT(fact_employment[isco_code] IN {"TOTAL", "08"}),
        FILTER(
            ALL(dim_time),
            dim_time[year_key] = MAX(dim_time[year_key])
        )
    )

-- Raw sum across ALL years (only for YoY calculation, not for display)
_TotalEmployment_AllYears =
    SUM(fact_employment[employment_thousands])

-- İş yerlərinin ümumi dəyişmə trendini/faizini (Kiçilmə və ya Böyümə) əks etdirən Ölçü.
-- Qeyd: BMT datalarında bəzi ölkələr ardıcıl hər il hesabat vermədiyi üçün, 
-- bu düstur ən sonuncu mövcud il ilə (Məs: 2025) ən əvvəlki mövcud ili (Məs: 2010) tapıb aradakı tam fərqi çıxarır!
Total_Shift_% = 
    VAR EarliestYear = MIN(fact_employment[year_key])
    VAR LatestYear = MAX(fact_employment[year_key])

    VAR Emp_Start = 
        CALCULATE(
            SUM(fact_employment[employment_thousands]) * 1000,
            fact_employment[year_key] = EarliestYear
        )
        
    VAR Emp_End = 
        CALCULATE(
            SUM(fact_employment[employment_thousands]) * 1000,
            fact_employment[year_key] = LatestYear
        )

    RETURN 
        DIVIDE(Emp_End - Emp_Start, Emp_Start, BLANK())

-- Count of countries in dataset
CountryCount = DISTINCTCOUNT(fact_employment[ref_area])

-- Average skill importance (IM scale only) - Normalized for Radar
AvgSkillImportance = 
    AVERAGEX(
        SUMMARIZE(
            fact_skills,
            fact_skills[onet_soc_code],
            fact_skills[skill_code]
        ),
        CALCULATE(
            AVERAGE(fact_skills[value_num]),
            fact_skills[scale_id] = "IM"
        )
    )
```

---

## Dynamic Pagination DAX (used on Page 2 & Page 3)

```dax
-- PARAMETERS (create as What-If parameters)
PageSize = 10          -- slider: 5 / 10 / 15 / 20
PageNumber = 1         -- slider: 1..N

-- RANK MEASURE (customise per table context)
_Rank_Employment =
    RANKX(
        ALL(fact_employment[ref_area]),
        [TotalEmployment],
        ,
        DESC,
        DENSE
    )

_Rank_SkillDemand =
    RANKX(
        ALL(fact_skill_demand[skill_name]),
        AVERAGE(fact_skill_demand[value_num]),
        ,
        DESC,
        DENSE
    )

-- SHOW ROW? filter measure (apply as visual-level filter = 1)
ShowRow_Employment =
    VAR _r = [_Rank_Employment]
    VAR _lo = ([PageNumber] - 1) * [PageSize] + 1
    VAR _hi = [PageNumber] * [PageSize]
    RETURN IF(_r >= _lo && _r <= _hi, 1, 0)

ShowRow_SkillDemand =
    VAR _r = [_Rank_SkillDemand]
    VAR _lo = ([PageNumber] - 1) * [PageSize] + 1
    VAR _hi = [PageNumber] * [PageSize]
    RETURN IF(_r >= _lo && _r <= _hi, 1, 0)
```

---

## Bookmark Patterns

### Pattern 1 — View Switch (used on Page 2: Job Flows)

Three overlapping visual groups on the same canvas area, toggled by buttons:

| Bookmark | Visible Group | Hidden Groups |
|---|---|---|
| `BM_ByEconomy` | Bar chart grouped by `ref_area` | Region group, ISCO group |
| `BM_ByRegion` | Bar chart grouped by `region` | Economy group, ISCO group |
| `BM_ByOccupation` | Bar chart grouped by `isco_label` | Economy group, Region group |

**Setup:** 3 toggle buttons (text: "By Economy" / "By Region" / "By Occupation") → each button Action = Bookmark.

### Pattern 2 — Details Drawer (used on Page 3: Skills Transformation)

Right-side panel (≈30% width) that appears on demand:

| Bookmark | State |
|---|---|
| `BM_Drawer_Open` | Detail panel visible, main area compressed left |
| `BM_Drawer_Closed` | Detail panel hidden, main area full-width |

**Trigger:** "Show Details" button or click a matrix cell → Action = Bookmark `BM_Drawer_Open`.
**Panel content:** Card visuals showing selected skill's `skill_type`, `taxonomy_label`, `value_raw`, `value_num`, and a mini bar for per-country scores.

---

## Universal Slicer Panel (shared across all pages)

**Layout:** Right-side vertical panel, ~250px width, always visible. Sync slicers across pages.

| # | Slicer | Visual Type | Field | Default | Affects Pages |
|---|---|---|---|---|---|
| S1 | **Year** | Dropdown | `dim_time[year_key]` | Latest year | P1, P2, P4, P5 |
| S2 | **Region** | Dropdown (multi) | `dim_geo[region]` | All | P1, P2, P5 |
| S3 | **Economy** | Dropdown (search) | `fact_employment[ref_area]` | All | P1, P2, P5 |
| S4 | **Sex** | Button (3) | `fact_employment[sex]` | Total | P2, P5 |
| S5 | **Taxonomy** | Checkbox (6) | `dim_skill[taxonomy_category]` | All checked | P3, P4 |
| S6 | **Skill Type** | Dropdown | `dim_skill[skill_type]` | All | P3 |
| S7 | **Occupation** | Dropdown | `fact_employment[isco_label]` | All | P2, P5 |

**Sync setup:** Format → Sync slicers panel → check relevant pages per slicer.
**Tips:**
- S3 (Economy) → "Search" enabled for 177 countries.
- S4 (Sex) → Single select button style, default "Total".
- S5 (Taxonomy) → Show labels: "A: AI & Data", "B: Software", etc.
- On P5 (Azerbaijan), S2/S3 are auto-filtered to AZ + peer set via page-level filter.

---

# PAGE 1 — Overview

**Purpose:** At-a-glance summary of the three analytical dimensions with navigation buttons to detail pages.

## KPIs (3 unique)

| # | KPI Name | Formula | Format | Tooltip |
|---|---|---|---|---|
| K1.1 | Global Workforce Tracked | `DISTINCTCOUNT(fact_employment[ref_area])` | `#` (integer) | "Number of economies with employment data in the model." |
| K1.2 | Skill-Country Pairs Analysed | `COUNTROWS(fact_skill_demand)` | `#` (integer) | "Total country × skill observations from OECD Skills for Jobs." |
| K1.3 | Occupations Profiled | `DISTINCTCOUNT(fact_skills[onet_soc_code])` | `#` (integer) | "Unique O*NET occupations with skill importance and level scores." |

## Visuals (3 + navigation)

### V1.1 — Global Employment by Region (Treemap)

| Field | Value |
|---|---|
| **Visual type** | Treemap |
| **Business question** | How is global employment distributed across world regions? |
| **Data source** | `fact_employment` + `dim_geo` (join: `ref_area` = `country_name`) |
| **Group** | `dim_geo[region]` |
| **Details** | `fact_employment[ref_area]` (drilldown into individual countries) |
| **Values** | `[TotalEmployment]` — format `#,0 K` |
| **Filters** | `sex` = "Total", `isco_code` = "TOTAL" |
| **Tooltip** | `ref_area`, `[TotalEmployment]`, `[Total_Shift_%]` |
| **Expected takeaway** | Asia dominates global employment; country-level detail visible on hover/drill. |

### V1.2 — Occupation Distribution (Donut Chart)

| Field | Value |
|---|---|
| **Visual type** | Donut Chart |
| **Business question** | What is the global occupational structure at a glance? |
| **Data source** | `fact_employment` |
| **Legend** | `isco_label` |
| **Values** | `SUM(employment_thousands)` — format `#,0` |
| **Filters** | `sex` = "Total", `isco_code` NOT IN {"TOTAL", "08"} |
| **Detail labels** | `% of total` shown on slices |
| **Tooltip** | `isco_label`, value, `%` |
| **Expected takeaway** | Service & Sales and Agriculture are the two largest occupation groups globally. |

### V1.3 — Employment Trend (Area Chart)

| Field | Value |
|---|---|
| **Visual type** | Area Chart |
| **Business question** | How has total global employment changed over the available time period leading up to 2025? |
| **Data source** | `fact_employment` + `dim_time` |
| **Axis** | `dim_time[year_key]` |
| **Values** | `[TotalEmployment_M]` — format `#,0.0 M` |
| **Filters** | `sex` = "Total", `isco_code` = "TOTAL" |
| **Tooltip** | `[Total_Shift_%]`, `[TotalEmployment]` |
| **Expected takeaway** | Upward global trend accurately projected to 2025 after extrapolating missing ILO country reports. |

### V1.4 — Navigation Buttons

| Field | Value |
|---|---|
| **Visual type** | 3 × Button (native, Action = Page navigation) |
| **Labels** | "Job Flows" → Page 2, "Skills" → Page 3, "AI Exposure" → Page 4, "Azerbaijan" → Page 5 |
| **Layout** | Horizontal row below the visuals |
| **Style** | Filled rectangle, icon + text |

---

# PAGE 2 — Job Flows (AI-focused)

**Purpose:** Explore global employment composition by economy, region, or occupation, with ranked tables and year-over-year dynamics.

## KPIs (4 unique)

| # | KPI Name | Formula | Format | Tooltip |
|---|---|---|---|---|
| K2.1 | Avg AI Exposure (AIOE) | `[AvgAIOE_Score]` | `0.00` | "Average AI Occupational Exposure score for the selected occupation or region." |
| K2.2 | AI Risk Status | `MAX(fact_global_kpis[AI_Risk_Category])` | text | "Displays text characterizing the occupation's risk (e.g. 'High Vulnerability (Automation)')." |
| K2.3 | Təhlil Edilən Ümumi İş Gücü | Card-a **`employment_thousands`** at (`fact_employment.csv`) -> Sum seç | `#,0 K` | "Verilmiş ildə və ya seçilmiş regionda hərəkətdə olan (və ya ümumi olan) işçilərin toplam sayı." |
| K2.4 | Ən Böyük Peşə Sahəsi | Card-a **`isco_label`** at (`fact_employment.csv`) -> Filter panelindən: **Top 1 by employment_thousands** | text | "Bütün dünyada və ya seçilmiş ölkədə ən çox işçiyə sahib olan 1 nömrəli peşə." |

## Visuals (4)

### V2.1 — AI Workload by Domain Complexity (Scatter Chart)

*SQL Source: Insight 10 (`vw_insight_10_corr_domain_ai_impact`)*

| Field | Value |
|---|---|
| **Visual type** | Scatter Chart |
| **Business question** | Are highly complex jobs experiencing more or less AI workload substitution? |
| **Data source** | `AI_Impact_Domain` (imported for P4) |
| **X-axis** | `Tasks` (average number of distinct human tasks) |
| **Y-axis** | `AI_Workload_Ratio` (average) |
| **Size** | `AI_Impact` (average impact score) |
### V2.2 — İş Yerlərinin AI Riskinə Görə Dəyişməsi (Sütunlu Qrafik / Clustered Column Chart)
*Qeyd: Qrafikin məqsədi qlobal böyümənin (və ya kiçilmənin) daha çox süni intellektə həssas olan yoxsa qorunan peşələrdə getdiyini yoxlamaqdır. Faizləri (%) Waterfall qrafiki üst-üstə toplayıb anlamsız rəqəm çıxardığı üçün burada ən yaxşısı sadə Sütun cədvəlidir.*

| Field | Value |
|---|---|
| **Visual type** | Clustered Column Chart (Sütunlu Qrafik) |
| **Business question** | Qlobal miqyasda böyüyən iş yerləri "Yüksək Riskli" yoxsa "Aşağı Riskli" kateqoriyalardadır? |
| **Data source** | `fact_global_kpis.csv` + `fact_employment.csv` |
| **X-axis** | `AI_Risk_Category` (`fact_global_kpis.csv` cədvəlindən) |
| **Y-axis** | `[Total_Shift_%]` (Göstərici yuxarı/aşağı qırmızı-yaşıl olacaq) |
| **Filters** | `AI_Risk_Category` üzrə "Blank" (Boş) variantını çıxar. |
| **Mütləq Sıralama (Sort)** | `AI_Risk_Category` sütununu Data panelində seç, yuxarıdan "Sort by column" -> `Risk_Sort_Order` vur. Bu, sütunları məntiqi ardıcıllıqla (Aşağı -> Orta -> Yüksək) düzəcək. |
| **Rəngləndirmə (Mütləq!)** | Qrafiki seç -> Format (Fırça) -> Columns -> Colors altındakı **"fx"** (Conditional formatting) düyməsinə vur -> "Format style" olaraq `Field value` seç -> "What field should we base this on?" üçün yaratdığın **`Risk_Color`** (Bax: DAX Appendix Page 2) ölçüsünü seç. Yaşıl-Sarı-Qırmızı ardıcıllığı avtomatik yaranacaq! |
| **Expected takeaway** | Adətən "High Vulnerability" sahələrdə iş yerlərinin yavaş böyüdüyünü və ya azaldığını, "Low Risk / Augmentation" sahələrində isə yüksək böyümə olduğunu nümayiş etdirir. Tamamilə Süni İntellekt (AI) fokuslu işçi miqrasiyası. |

### V2.3 — Job Growth Volume vs AI Exposure (Scatter Chart)

*SQL Source: Insight 23 (`vw_insight_23_corr_aioe_employment`)*

| Field | Value |
|---|---|
| **Visual type** | Scatter Chart |
| **Business question** | Do jobs with higher AI exposure (AIOE) employ more people globally? |
| **Data source** | `AppendixA_AIOE` + `fact_employment` (joined via `dim_occupation_crosswalk`) |
| **X-axis** | `AIOE` (Average AI Occupational Exposure) |
| **Y-axis** | `[TotalEmployment]` (Total global employment volume) |
| **Details** | `Occupation_Title` (from AppendixA) |
| **Expected takeaway** | Visualizes the correlation between a job's automation/augmentation risk and the sheer volume of global workers affected. |

### V2.4 — Skill Composition by Occupation (100% Stacked Bar Chart)

| Field | Value |
|---|---|
| **Visual type** | 100% Stacked Bar Chart (Native) |
| **Business question** | What is the proportion of AI/Tech skills vs. Human skills required for each major occupation? |
| **Data source** | `dim_skill`, `fact_skills`, `dim_occupation_crosswalk`, `fact_employment` |
| **Y-axis** | `isco_label` |
| **X-axis** | `[AvgSkillImportance]` |
| **Legend** | `dim_skill[taxonomy_category]` (Will split the bar into colors for AI & Data, Human Skills, etc.) |
| **Expected takeaway** | A perfectly clear, simple visual. Every occupation gets a full 100% horizontal bar. The colors within the bar show if that profession relies heavily on "Human Skills" (e.g., Clerical) or "AI & Data" (e.g., Professionals). |

```dax
-- Page 2 DAX Measures

-- Average AI Occupational Exposure (AIOE) score - Normalized
AvgAIOE_Score = 
    AVERAGEX(
        SUMMARIZE(
            AppendixA_AIOE,
            AppendixA_AIOE[SOC Code]
        ),
        CALCULATE(
            AVERAGE(AppendixA_AIOE[AIOE]),
            CROSSFILTER(dim_occupation_crosswalk[soc_code], AppendixA_AIOE[SOC Code], BOTH)
        )
    )

-- Average AI skill importance for current occupation context (from P4)
AvgAISkill_ISCO = 
    CALCULATE(
        AVERAGE(fact_skills[value_num]),
        dim_skill[taxonomy_category] IN {"A", "B"},
        fact_skills[scale_id] = "IM",
        CROSSFILTER(dim_occupation_crosswalk[soc_code], fact_skills[onet_soc_code], BOTH)
    )

-- Average Skill Importance specifically for ISCO Stacked Bar Chart (Crossfilter enforced)
AvgSkill_ISCO_Bar = 
    AVERAGEX(
        SUMMARIZE(
            fact_skills,
            fact_skills[onet_soc_code],
            fact_skills[skill_code]
        ),
        CALCULATE(
            AVERAGE(fact_skills[value_num]),
            fact_skills[scale_id] = "IM",
            CROSSFILTER(dim_occupation_crosswalk[soc_code], fact_skills[onet_soc_code], BOTH)
        )
    )
```
```

## Bookmark notes

- **Pattern 1 (View Switch)** active on V2.2: Economy ↔ Region ↔ Occupation toggle.
- Toggle buttons placed in a horizontal strip above V2.2.

## Pagination notes

- V2.4 uses `[_Rank_Employment]` + `[ShowRow_Employment]` with `PageNumber` / `PageSize` What-If parameters.

Chatbot narrative will populate this panel.

---

# PAGE 3 — Skills Transformation

**Purpose:** Analyse skill demand patterns by taxonomy category, country, and skill type using OECD Skills for Jobs and O*NET data.

## KPIs (4 unique)

| # | KPI Name | Formula | Format | Tooltip |
|---|---|---|---|---|
| K3.1 | Skills in Shortage | `CALCULATE(COUNTROWS(fact_page3_scatter), fact_page3_scatter[AvgDemand_OECD] > 0)` | `#` | "Number of skills globally where demand exceeds supply." |
| K3.2 | Skills in Surplus | `CALCULATE(COUNTROWS(fact_page3_scatter), fact_page3_scatter[AvgDemand_OECD] < 0)` | `#` | "Number of skills globally where supply exceeds demand." |
| K3.3 | Strongest Shortage Skill | Card-a **Skill** at, Filter-dən **Top 1 by AvgDemand_OECD** seç | text | "The single skill with the highest average demand score." |
| K3.4 | OECD Countries Covered | `38` (Sabit rəqəm) | `#` | "Number of OECD countries in the Skills for Jobs dataset." |

## Visuals (5)

### V3.1 — Taxonomy Distribution (100% Stacked Bar)

| Field | Value |
|---|---|
| **Visual type** | 100% Stacked Bar Chart |
| **Business question** | What is the share of each taxonomy category across countries? |
| **Data source** | `fact_skill_demand` + `dim_geo` (join on `iso3` = `iso3_or_code`) |
| **Axis** | `dim_geo[region]` |
| **Values** | `COUNT(fact_skill_demand[skill_name])` — format `0%` (auto by 100% stacked) |
| **Legend** | `fact_skill_demand[taxonomy_category]` (A through F) |
| **Tooltip** | `taxonomy_category`, count, `value_raw` sample |
| **Filters** | None |
| **Expected takeaway** | Human Skills (F) dominate the shortage category in every region. |

### V3.2 — Skill Demand Heatmap (Matrix)

| Field | Value |
|---|---|
| **Visual type** | Matrix |
| **Business question** | Which countries have the strongest shortage/surplus for each taxonomy category? |
| **Data source** | `fact_skill_demand` |
| **Rows** | `country_name` |
| **Columns** | `taxonomy_category` |
| **Values** | `AVERAGE(fact_skill_demand[value_num])` — format `0.00` |
| **Conditional format** | Background colour scale: green (−1.0 surplus) → yellow (0) → red (+1.0 shortage) |
| **Tooltip** | `value_raw`, `skill_name`, `skill_type` |
| **Filters** | None (all 38 countries visible; use slicer to narrow) |
| **Slicer** | `dim_geo[region]` (dropdown) |
| **Expected takeaway** | Visual pattern: red-heavy column F across all countries; green columns A-B. |

### V3.3 — Skill Demand Scatter

| Field | Value |
|---|---|
| **Visual type** | Scatter Chart |
| **Business question** | Is there a relationship between skill importance (O*NET) and OECD demand level? |
| **Data source** | `fact_page3_scatter.csv` (IMPORTED DIRECTLY, NO RELATIONSHIPS Needed) |
| **X Axis** | `AvgImportance_ONET` |
| **Y Axis** | `AvgDemand_OECD` |
| **Details** | `Skill` |
| **Color** | `taxonomy_label` |
| **Reference lines** | Y = 0 (balance line) |
| **Expected takeaway** | High-importance human skills cluster in the upper-right (high demand + high importance). DAX-free and lightning fast. |

### V3.4 — Ranked Skill Table (Paginated)

| Field | Value |
|---|---|
| **Visual type** | Table |
| **Business question** | Which specific skills have the strongest demand signal? |
| **Data source** | `fact_page3_scatter.csv` |
| **Columns** | `Skill`, `taxonomy_label`, `AvgDemand_OECD`, `AvgImportance_ONET` |
| **Sort** | `AvgDemand_OECD` (Descending) |
| **Conditional format** | Red/green background on `AvgDemand_OECD` (below 0 is green, above 0 is red). |
| **Expected takeaway** | Simple ranked table. |

### V3.5 — Occupation Skill Profile (Decomposition Tree)

| Field | Value |
|---|---|
| **Visual type** | Decomposition Tree (native AI visual) |
| **Business question** | How does average skill importance decompose across occupation → skill type → individual skills? |
| **Data source** | `fact_skill_composition.csv` (The one we made for Page 2) |
| **Analyse** | `AvgSkillImportance` |
| **Explain by** | `isco_label` → `taxonomy_label` |
| **Expected takeaway** | Drill path reveals which occupations demand which skill types most heavily. This avoids the 150k row CROSSFILTER crash. |

### V3.6 — Global Skill Demand Map (Shape Map / Filled Map)

| Field | Value |
|---|---|
| **Visual type** | Shape Map (or Filled Map) |
| **Business question** | Which countries are experiencing the highest overall skill shortages or surpluses? |
| **Data source** | `fact_skill_demand` |
| **Location** | `country_name` |
| **Tooltips** | `AVERAGE(value_num)` |
| **Conditional Color** | Format Visual -> Colors -> Conditional Formatting -> based on `AVERAGE(value_num)` |
| **Expected takeaway** | Instead of causing calculation freezes with expanding bubbles, countries are smoothly coloured from Green (Surplus) to Red (Shortage), allowing instant geographic interaction. |

## Bookmark notes

- **Pattern 2 (Details Drawer)** active on this page.
- "Close" button → `BM_Drawer_Closed`.

Chatbot narrative will populate this panel.

---

# PAGE 4 — AI Exposure & Impact

**Purpose:** Visualize SQL insights that measure AI exposure (AIOE/AIIE) across occupations, industries, and domains. Shows which jobs and sectors are most vulnerable to AI disruption.

**Required imports:** `AppendixA_AIOE`, `AppendixB_AIIE`, `AI_Impact_Domain` (see Data Model Reference above).

## KPIs (3)

| # | KPI Name | Formula | Format | Tooltip |
|---|---|---|---|---|
| K4.1 | Avg AI Exposure (AIOE) | `AVERAGE(AppendixA_AIOE[AIOE])` | `0.00` | "Mean AIOE score across all SOC occupations (scale 0–4)." |
| K4.2 | High-Risk Occupations | `CALCULATE(COUNTROWS(AppendixA_AIOE), AppendixA_AIOE[AIOE] >= 1.0)` | `#` | "Number of occupations with AIOE ≥ 1.0 (top exposure quintile)." |
| K4.3 | Domains Analysed | `DISTINCTCOUNT(AI_Impact_Domain[Domain])` | `#` | "Unique domains from AI Impact by Domain dataset." |

## Visuals (4)

### V4.1 — Top AI-Exposed Occupations (Bar Chart)

| Field | Value |
|---|---|
| **Visual type** | Clustered Bar Chart |
| **Business question** | Which occupations have the highest AI exposure (AIOE)? |
| **Data source** | `fact_page4_aioe_scatter.csv` |
| **Axis** | `soc_title` |
| **Values** | `AIOE` |
| **Top N filter** | Top 20 by AIOE, descending |
| **Conditional** | Gradient fill: low=green, high=red |
| **Expected takeaway** | Actuaries, Financial Examiners have highest AIOE scores. Extremely fast render. |

### V4.2 — AIOE vs Skill Profile (Scatter)

| Field | Value |
|---|---|
| **Visual type** | Scatter Chart |
| **Business question** | Do high-AI-exposure occupations require more AI skills or more human skills? |
| **Data source** | `fact_page4_aioe_scatter.csv` |
| **X-axis** | `AvgAISkill` |
| **Y-axis** | `AvgHumanSkill` |
| **Size** | `AIOE` |
| **Details** | `soc_title` |
| **Color** | `Exposure_Risk` |
| **Expected takeaway** | High-AIOE occupations cluster in upper-right. All math pre-calculated via Python. |

### V4.3 — Industry AI Exposure (Treemap)

| Field | Value |
|---|---|
| **Visual type** | Treemap |
| **Business question** | Which broad industry groups or occupational clusters have the highest AI exposure? |
| **Data source** | `fact_page4_aioe_scatter.csv` |
| **Category** | `soc_title` |
| **Values (Size)** | `AIOE` |
| **Details / Tooltips** | `AIOE` |
| **Top N** | Filter -> `soc_title` -> Top 15 by `AIOE` |
| **Expected takeaway** | A highly visual mosaic of squares where Financial Services, Trading, and Insurance appear as the largest blocks, instantly identifying high-exposure sectors. |

### V4.4 — Domain AI Impact Scorecard (Radar Chart)

| Field | Value |
|---|---|
| **Visual type** | Radar Chart (Get more visuals: Microsoft Radar Chart) |
| **Business question** | Which domains face the highest composite AI impact based on workload and overall impact? |
| **Data source** | `fact_page4_domain_scorecard.csv` |
| **Category** | `Domain` |
| **Y Axis (Values)** | `Risk_Score_100` (Make sure the Data Type is set to Decimal Number in Power Query) |
| **Expected takeaway** | Visually identifies domains like IT, Legal, Finance as sharp spikes on the radar, immediately drawing attention to the highest composite AI impact. |

### V4.5 — Domain Automation Tiers (Heatmap Matrix)

| Field | Value |
|---|---|
| **Visual type** | Matrix |
| **Business question** | In each Business Domain, how many distinct roles fall into Low, Medium, or High AI automation workload? |
| **Data source** | `fact_page4_domain_matrix.csv` |
| **Rows** | `Domain` |
| **Columns** | `Workload_Tier` |
| **Values** | `Job_Count` (Sum) |
| **Conditional Format** | Background color on `Job_Count` (White to Red) |
| **Expected takeaway** | Instantly highlights domains stacked with 'High (>70%)' automated jobs (Red zones) vs areas where human roles remain strictly 'Low (<30%)' impacted. |

## Bookmark notes

- No bookmark pattern required on this page.

## Pagination notes

- V4.4 table is small enough (~15 domains) — no pagination needed.

---
# MASTER DAX APPENDIX
*Hər səhifə üçün Qalan Vacib Ölçülər siyahısı*

## Page 1 (Global Overview) DAX
```dax
TotalEmployment = 
    CALCULATE(
        SUM(fact_employment[employment_thousands]),
        fact_employment[sex] = "Total",
        fact_employment[isco_code] = "TOTAL",
        FILTER(
            ALL(dim_time),
            dim_time[year_key] = MAX(dim_time[year_key])
        )
    )

TotalEmployment_M = DIVIDE([TotalEmployment], 1000, 0)

Total_Shift_% = 
    VAR EarliestYear = MIN(fact_employment[year_key])
    VAR LatestYear = MAX(fact_employment[year_key])

    VAR Emp_Start = 
        CALCULATE(
            SUM(fact_employment[employment_thousands]) * 1000,
            fact_employment[year_key] = EarliestYear
        )
        
    VAR Emp_End = 
        CALCULATE(
            SUM(fact_employment[employment_thousands]) * 1000,
            fact_employment[year_key] = LatestYear
        )

    RETURN 
        DIVIDE(Emp_End - Emp_Start, Emp_Start, BLANK())
```

## Page 2, 3, 4 DAX
*Hesablamaların əksəriyyəti arxa planda Python ilə (fact_global_kpis və s.) hesablanmışdır. Lakin qrafikləri xüsusi Vizuallaşdırmaq (rəngləmək) üçün bu ölçünü yaradın:*

```dax
-- V2.2 Qrafikinin sütunlarını Yaşıldan Qırmızıya avtomatik rəngləmək üçün ölçü
-- (Format of string enforced for Conditional Formatting)
Risk_Color = 
    VAR CatName = MAX(fact_global_kpis[AI_Risk_Category])
    RETURN
    FORMAT(
        IF(SEARCH("Low", CatName, 1, 0) > 0, "#28a745",
            IF(SEARCH("Moderate", CatName, 1, 0) > 0, "#ffc107",
                IF(SEARCH("High", CatName, 1, 0) > 0, "#dc3545",
                "#cccccc")
            )
        ),
        "@"
    )
```

## Page 5 (Azerbaijan Case) DAX
```dax
AZ_TotalEmployment_Latest = 
    CALCULATE(SUM(fact_page5_azerbaijan_timeline[employment_thousands]), fact_page5_azerbaijan_timeline[isco_code] = "TOTAL", LASTDATE(fact_page5_azerbaijan_timeline[year_key]))

AZ_ServiceSector_Share = 
    DIVIDE(
        CALCULATE(SUM(fact_page5_azerbaijan_timeline[employment_thousands]), fact_page5_azerbaijan_timeline[isco_code]="5"),
        CALCULATE(SUM(fact_page5_azerbaijan_timeline[employment_thousands]), fact_page5_azerbaijan_timeline[isco_code]="TOTAL")
    )

AZ_Growth_2010_2025 = 
    VAR Emp2010 = CALCULATE(SUM(fact_page5_azerbaijan_timeline[employment_thousands]), fact_page5_azerbaijan_timeline[isco_code]="TOTAL", fact_page5_azerbaijan_timeline[year_key]=2010)
    VAR Emp2025 = CALCULATE(SUM(fact_page5_azerbaijan_timeline[employment_thousands]), fact_page5_azerbaijan_timeline[isco_code]="TOTAL", fact_page5_azerbaijan_timeline[year_key]=2025)
    RETURN DIVIDE(Emp2025 - Emp2010, Emp2010)
```

---

# PAGE 5 — Azerbaijan Case

**Purpose:** Deep-dive into Azerbaijan's employment structure, occupational trends, and comparison with available peer economies.

> **Data note:** The timeline for Azerbaijan has been specially augmented up to 2025 via `fact_page5_azerbaijan_timeline.csv`. Peer economies will still use the existing `fact_employment.csv` historical data.

## KPIs (4 Total)

| # | KPI Name | Action (No DAX) | Format | Tooltip |
|---|---|---|---|---|
| K5.1 | Total AZ Jobs at AI Risk (2025) | Card-a **`Jobs_at_Risk_Thousands`** at (`fact_page5_az_ai_ribbon_trend.csv`) -> Sum seç | `#,0 K` | "Estimated total number of jobs in Azerbaijan highly exposed to AI automation by 2025." |
| K5.2 | AI Risk Growth (YoY) | `AZ_AI_Risk_Annual_Growth` (Bax: DAX Appendix) | `+0.0%` | "Azərbaycanda avtomatlaşma riskinə məruz qalan iş yerləri həcminin illik orta artım sürəti (2014-2025)." |
| K5.3 | AZ Projected Workforce (2025) | Card-a **`employment_thousands`** at (`fact_page5_azerbaijan_timeline.csv`) -> Sum seç -> Filter panelindən `year_key = 2025` və `isco_code = TOTAL` seç | `#,0 K` | "Proyeksiya edilən Azərbaycanın ümumi işçi qüvvəsi həcmi (2025-ci il üzrə)." |
| K5.4 | Largest Occupational Sector | Card-a **`isco_label`** at (`fact_page5_azerbaijan_timeline.csv`) -> Filter panelindən **Top 1 by employment_thousands** (və ya Count seç) | text | "Azərbaycanda əhali tərəfindən ən çox işlənilən peşə sektoru (Hazırda: Kənd Təsərrüfatı / Xidmət)." |

## Visuals (6)

### Part A — Azerbaijan Deep Dive

#### V4.1 — AZ Employment Trend (Line Chart)

| Field | Value |
|---|---|
| **Visual type** | Line Chart |
| **Business question** | How has Azerbaijan's total employment evolved from 2010 and projected to 2025? |
| **Data source** | `fact_page5_azerbaijan_timeline.csv` |
| **X Axis** | `year_key` |
| **Y Axis** | `employment_thousands` |
| **Filters** | `sex` = "TOTAL", `isco_code` = "TOTAL" |
| **Expected takeaway** | Steady upward trend projected up to 2025, reaching ~5 million. |

#### V4.2 — AZ Occupation Composition (Stacked Column, 100%)

| Field | Value |
|---|---|
| **Visual type** | 100% Stacked Column Chart |
| **Business question** | How is Azerbaijan's workforce distributed across ISCO-08 occupation groups up to 2025? |
| **Data source** | `fact_page5_azerbaijan_timeline.csv` |
| **X Axis** | `year_key` |
| **Y Axis (Values)** | `employment_thousands` — auto `0%` format |
| **Legend** | `isco_label` (exclude TOTAL, "X. Not elsewhere classified") |
| **Filters** | `sex` = "TOTAL", `isco_code` NOT IN {"TOTAL", "08"} |
| **Expected takeaway** | Demonstrates the projected shrinkage of agricultural share and growth in services/professionals by 2025. |

#### V4.3 — AZ Gender Split (Clustered Bar)

| Field | Value |
|---|---|
| **Visual type** | Clustered Bar Chart |
| **Business question** | How does Azerbaijan's occupational gender balance compare across categories projected up to 2025? |
| **Data source** | `fact_page5_azerbaijan_timeline.csv` |
| **Y Axis** | `isco_label` |
| **X Axis (Values)** | `employment_thousands` — format `#,0` |
| **Legend** | `sex` (Male / Female) — exclude "Total" |
| **Filters** | `isco_code` NOT IN {"TOTAL", "08"}, latest `year_key` (2025) |
| **Expected takeaway** | Gender concentration patterns: agriculture more female; craft/machine more male, allowing visualization of structural shifts up to 2025. |

### Part B — AI Impact on Azerbaijan

#### V5.4 — AI Risk Landscape (Scatter Chart)

| Field | Value |
|---|---|
| **Visual type** | Scatter Chart |
| **Business question** | Azərbaycan iqtisadiyyatında böyük ölçülü amma az riskli sahələr hansılardır, kiçik amma çox riskli sahələr hansılardır? |
| **Data source** | `fact_page5_az_ai_risk.csv` |
| **X-axis** | `employment_thousands` (Sektorun böyüklüyü) |
| **Y-axis** | `AI_Displacement_Risk_Score` (Avtomatlaşma Riski %) |
| **Size** | `Jobs_at_AI_Risk_Thousands` (Kəskin riskdə olan işçi sayı) |
| **Details / Legend** | `isco_label` |
| **Expected takeaway** | Kənd təsərrüfatı sağ altda (Çox işçi, Az risk), Xidmət və İdarəetmə sol yuxarıda (Az işçi, Yüksək risk) görünəcək. Səhifə 3 və 4-dəki analitik dillə (Scatter Chart) tam harmoniya təşkil edir. |

#### V5.5 — Sector AI Risk Decomposition (Decomposition Tree)

| Field | Value |
|---|---|
| **Visual type** | Decomposition Tree |
| **Business question** | What are the root root occupational drivers behind Azerbaijan's total AI automation risk leading up to 2025? |
| **Data source** | `fact_page5_az_ai_ribbon_trend.csv` |
| **Analyze** | `Jobs_at_Risk_Thousands` (Sum) |
| **Explain by** | `year_key`, `isco_label` |
| **Expected takeaway** | Allows users to interactively "drill down" into the total 2.6M risk pool by clicking the (+) icon, unpacking which specific years and sectors contribute most heavily to the national burden.

#### V5.6 — AI Displacement Wave (Stacked Area Chart)

| Field | Value |
|---|---|
| **Visual type** | Stacked Area Chart (or 100% Stacked Area) |
| **Business question** | How does the cumulative burden of AI automation potential on the Azerbaijani economy swell over time? |
| **Data source** | `fact_page5_az_ai_ribbon_trend.csv` |
| **X Axis** | `year_key` |
| **Y Axis (Values)** | `Jobs_at_Risk_Thousands` |
| **Legend** | `isco_label` |
| **Expected takeaway** | Unlike a ribbon chart, the bands stack cumulatively to visualize the "Tsunami" effect of AI integration—showing how different sectors stack on top of each other to create the rising wave of national automation risk from 2010 to 2025.

## Bookmark notes

- No bookmark pattern required on this page (all visuals static/slicer-driven).
- Optionally: a "Show Peers" / "AZ Only" toggle could use bookmarks to hide Part B, but not required.

## Pagination notes

- No paginated table on this page (only 7 peer countries — no pagination needed).

Chatbot narrative will populate this panel.

---

## Visual Type Summary

| Visual Type | Count | Pages Used |
|---|---|---|
| Card / KPI | 19 | All |
| Treemap | 1 | 1 |
| Donut Chart | 1 | 1 |
| Area Chart | 1 | 1 |
| Line Chart | 3 | 2, 5 |
| Clustered Bar Chart | 6 | 2, 4, 5 |
| Stacked Bar Chart | 1 | 2 |
| 100% Stacked Bar Chart | 1 | 3 |
| 100% Stacked Column | 1 | 5 |
| Waterfall Chart | 1 | 5 |
| Scatter Chart | 2 | 3, 4 |
| Matrix (heatmap) | 1 | 3 |
| Table | 3 | 2, 3, 4 |
| Decomposition Tree | 1 | 3 |
| Key Influencers | 1 | 2 |
| Buttons (nav/bookmark) | 7+ | 1, 2, 3 |
| Line + Small Multiples | 1 | 5 |

**Total unique visual types used: 14** (all native Power BI). **5 pages.**
