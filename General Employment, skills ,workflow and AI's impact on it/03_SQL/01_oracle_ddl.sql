/*******************************************************************************
 * 01_oracle_ddl.sql — Canonical Star Schema DDL (CREATE-IF-MISSING)
 * ============================================================================
 * Schema : SYSTEM
 * Purpose: Create dim_*/fact_* tables if they don't exist.
 *          No DROP. ALTER TABLE ADD COLUMN only when needed.
 *
 * Run: Oracle SQL Developer → F5
 ******************************************************************************/

ALTER SESSION SET CURRENT_SCHEMA = SYSTEM;

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_GEO
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE DIM_GEO (
      ISO3_OR_CODE  VARCHAR2(50)  NOT NULL,
      COUNTRY_NAME  VARCHAR2(200),
      REGION        VARCHAR2(200),
      SOURCE        VARCHAR2(100),
      CONSTRAINT PK_DIM_GEO PRIMARY KEY (ISO3_OR_CODE)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF; -- ORA-00955: name already used
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_TIME
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE DIM_TIME (
      YEAR_KEY      NUMBER(4)     NOT NULL,
      DECADE        VARCHAR2(10),
      PERIOD_LABEL  VARCHAR2(20),
      CONSTRAINT PK_DIM_TIME PRIMARY KEY (YEAR_KEY)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_SKILL
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE DIM_SKILL (
      SKILL_CODE         VARCHAR2(100) NOT NULL,
      SKILL_NAME         VARCHAR2(500),
      SKILL_TYPE         VARCHAR2(50),
      TAXONOMY_CATEGORY  VARCHAR2(5),
      TAXONOMY_LABEL     VARCHAR2(100),
      SOURCE             VARCHAR2(100),
      CONSTRAINT PK_DIM_SKILL PRIMARY KEY (SKILL_CODE)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_OCCUPATION
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE DIM_OCCUPATION (
      ONET_SOC_CODE  VARCHAR2(20)  NOT NULL,
      SOC_TITLE      VARCHAR2(500),
      SOURCE         VARCHAR2(100),
      CONSTRAINT PK_DIM_OCCUPATION PRIMARY KEY (ONET_SOC_CODE)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- DIM_OCCUPATION_CROSSWALK
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE DIM_OCCUPATION_CROSSWALK (
      SOC_CODE      VARCHAR2(20)  NOT NULL,
      SOC_TITLE     VARCHAR2(500),
      ISCO08_CODE   VARCHAR2(20)  NOT NULL,
      ISCO08_TITLE  VARCHAR2(500),
      SOURCE        VARCHAR2(100),
      CONSTRAINT PK_DIM_OCC_XWALK PRIMARY KEY (SOC_CODE, ISCO08_CODE)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- FACT_SKILLS
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE FACT_SKILLS (
      ONET_SOC_CODE      VARCHAR2(20)  NOT NULL,
      SKILL_CODE         VARCHAR2(100) NOT NULL,
      SKILL_NAME         VARCHAR2(500),
      SCALE_ID           VARCHAR2(10)  NOT NULL,
      VALUE_NUM          NUMBER,
      TAXONOMY_CATEGORY  VARCHAR2(5),
      DATA_TYPE          VARCHAR2(20),
      SOURCE             VARCHAR2(100),
      CONSTRAINT PK_FACT_SKILLS PRIMARY KEY (ONET_SOC_CODE, SKILL_CODE, SCALE_ID)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- FACT_EMPLOYMENT
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE FACT_EMPLOYMENT (
      REF_AREA               VARCHAR2(200) NOT NULL,
      ISCO_CODE              VARCHAR2(20),
      ISCO_LABEL             VARCHAR2(500),
      SEX                    VARCHAR2(50),
      YEAR_KEY               NUMBER(4)     NOT NULL,
      EMPLOYMENT_THOUSANDS   NUMBER,
      SOURCE                 VARCHAR2(100),
      CONSTRAINT PK_FACT_EMPLOYMENT PRIMARY KEY (REF_AREA, ISCO_CODE, SEX, YEAR_KEY)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

-- ═══════════════════════════════════════════════════════════════════════
-- FACT_SKILL_DEMAND
-- ═══════════════════════════════════════════════════════════════════════
BEGIN
  EXECUTE IMMEDIATE '
    CREATE TABLE FACT_SKILL_DEMAND (
      ISO3               VARCHAR2(10)  NOT NULL,
      COUNTRY_NAME       VARCHAR2(200),
      SKILL_NAME         VARCHAR2(200) NOT NULL,
      SKILL_TYPE         VARCHAR2(50),
      TAXONOMY_CATEGORY  VARCHAR2(5),
      VALUE_RAW          VARCHAR2(200),
      VALUE_NUM          NUMBER,
      VALUE_TYPE         VARCHAR2(20),
      SOURCE_NAME        VARCHAR2(100),
      SOURCE_URL         VARCHAR2(500),
      EXTRACTION_DATE    VARCHAR2(20),
      LICENSE_NOTE       VARCHAR2(200),
      CONSTRAINT PK_FACT_SKILL_DEMAND PRIMARY KEY (ISO3, SKILL_NAME)
    )';
EXCEPTION WHEN OTHERS THEN
  IF SQLCODE != -955 THEN RAISE; END IF;
END;
/

/*******************************************************************************
 * END OF DDL
 ******************************************************************************/
