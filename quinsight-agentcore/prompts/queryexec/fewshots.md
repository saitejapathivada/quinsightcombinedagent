# SQL Generation Few-Shot Examples

**CRITICAL: Date Handling (MANDATORY FOR ALL QUERIES)**
- **ALWAYS** use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
- **IMPORTANT:** trx_Date is NOT a column - always write full COALESCE expression
- **NEVER** write `trx_Date` as column name - always use `COALESCE(be_conversion_created_date, traffic_day)`
- Applies to: SELECT, WHERE, GROUP BY, ORDER BY clauses

---

## Example 1: Simple Revenue Aggregation (Current Month)

**Input:** `User Question: Revenue this month | Grounding: {"filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "current", "unit": "months", "count": 0}}], "group_by": ["week"], "aggregations": [{"function": "SUM", "column": "revenue"}]}`

**Output:**
```sql
SELECT 
    CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week_start,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
```

**Key Points:** CURRENT_DATE for "this month", COALESCE for dates, no LIMIT (general query)

---

## Example 2: Revenue with Relative Date Range (Last 3 Months)

**Input:** `User Question: Revenue past 3 months | Grounding: {"filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}], "group_by": ["month"], "aggregations": [{"function": "SUM", "column": "revenue"}]}`

**Output:**
```sql
SELECT 
    CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
```

**Key Points:** DATEADD with CURRENT_DATE for relative dates, COALESCE in WHERE, no LIMIT

---

## Example 3: Multi-Metric with Formula (RPI)

**Input:** `User Question: Show inquiries, revenue and RPI for past 13 months | Grounding: {"filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 13}}], "group_by": ["month"], "aggregations": [{"function": "SUM", "column": "true_inquiry"}, {"function": "SUM", "column": "revenue"}], "formulas": [{"name": "rpi", "expression": "SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0)"}]}`

**Output:**
```sql
SELECT 
    CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month,
    CAST(SUM(COALESCE(true_inquiry, 0)) AS INTEGER) AS inquiries,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue,
    CAST(ROUND(SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0), 2) AS DECIMAL(18,2)) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -13, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
```

**Key Points:** RPI uses NULLIF, all aggregations use COALESCE, formula matches grounding payload

---

## Example 4: Top N with Vendor Derived

**Input:** `User Question: Top 5 clients by Revenue (last 3 months) | Grounding: {"filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}], "group_by": ["vendor_derived"], "aggregations": [{"function": "SUM", "column": "revenue"}], "formulas": [{"name": "vendor_derived", "expression": "CASE WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name ELSE ld_vendor_name END"}], "order_by": [{"column": "revenue", "direction": "DESC"}], "limit": 5, "having": [{"column": "revenue", "operator": ">", "value": 0}]}`

**Output:**
```sql
SELECT 
    CASE 
        WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
        ELSE ld_vendor_name 
    END AS vendor_derived,
    CAST(ROUND(SUM(COALESCE(revenue,0)), 2) AS DECIMAL(18,2)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) > 0
ORDER BY 2 DESC
LIMIT 5
```

**Key Points:** Numeric GROUP BY, LIMIT for Top N, HAVING filters aggregated results, ORDER BY uses column position

---

## Example 5: Complex Formula - Media Margin

**Input:** `User Question: Top 5 publishers by Media Margin$ | Grounding: {"filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}], "group_by": ["ld_publisher"], "aggregations": [{"function": "SUM", "column": "revenue"}, {"function": "SUM", "column": "ppc_cost"}, {"function": "SUM", "column": "quad_cpc_commission"}, {"function": "SUM", "column": "ld_commission"}], "formulas": [{"name": "media_cost", "expression": "SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0))"}, {"name": "media_margin", "expression": "SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0))"}], "order_by": [{"column": "media_margin", "direction": "DESC"}], "limit": 5}`

**Output:**
```sql
SELECT 
    ld_publisher,
    CAST(ROUND(SUM(COALESCE(revenue,0)), 2) AS DECIMAL(18,2)) as revenue,
    CAST(ROUND(SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)), 2) AS DECIMAL(18,2)) as media_cost,
    CAST(ROUND(SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)), 2) AS DECIMAL(18,2)) as media_margin
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5
```

**Key Points:** Multiple formulas, ORDER BY uses column position (4 = media_margin)

---

## Example 6: Weekly Grouping - Drill-Down Data (CRITICAL)

**Input:** `User Question: Revenue past 12 weeks | Grounding: {"filters": [{"column": "trx_Date", "operator": "BETWEEN", "value": {"relative": "last", "unit": "weeks", "count": 12}}], "group_by": ["week"], "aggregations": [{"function": "SUM", "column": "revenue"}]}`

**WRONG (Single Total - DO NOT DO THIS):**
```sql
SELECT CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue 
FROM quinsight.bt_pl_summary_13mo_ctas 
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
-- WRONG: Returns single row with total (user wants drill-down)
```

**CORRECT (Weekly Drill-Down):**
```sql
SELECT 
    CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas 
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week ASC
-- CORRECT: Returns 12 rows, one per week (date format: 2025-09-29, not 2025-09-29 00:00:00)
```

**Key Points:** **CRITICAL**: For time-based queries, ALWAYS include date grouping in SELECT and GROUP BY. Returns drill-down data (12 rows), NOT a single total. Decision: "past N weeks/months" → MUST return time-series drill-down.

---

## Example 7: Bot Traffic Analysis (String Field Handling)

**Input:** `User Question: Show bot clicks ratio by media channel | Grounding: {"filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}], "group_by": ["tdc_media_channel"], "aggregations": [{"function": "SUM", "column": "tdc_clicks"}, {"function": "SUM", "column": "tdc_hostpost_click"}, {"function": "SUM", "column": "unique_sh_offer_clicks"}]}`

**Output:**
```sql
SELECT 
    tdc_media_channel,
    SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END) AS bot_clicks,
    SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0)) AS total_clicks,
    CAST(ROUND(SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END) / NULLIF(SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0)), 0), 4) AS DECIMAL(18,4)) AS bot_ratio
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
ORDER BY 1 ASC
```

**Key Points:** **CRITICAL:** `quad_is_robot` is VARCHAR - uses string comparison `= '1'` with quotes. NEVER use `COALESCE(quad_is_robot, 0) = 1` (type mismatch). Bot ratio uses NULLIF and DECIMAL cast.

---

## Example 8: Minimal Column Selection (RPI by Publisher Key)

**Input:** `User Question: RPI by publisher key? | Grounding: {"columns": ["ld_dwhs_app_publisher_affiliate_key", "ld_publisher", "publisher_company_name", "revenue", "true_inquiry"], "aggregations": [{"function": "SUM", "column": "revenue"}, {"function": "SUM", "column": "true_inquiry"}], "formulas": [{"name": "rpi", "expression": "SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0)"}], "group_by": ["ld_dwhs_app_publisher_affiliate_key"]}`

**WRONG (Including Unnecessary Columns):**
```sql
-- WRONG: Includes ld_publisher, publisher_company_name, revenue, inquiries (not requested)
SELECT 
    ld_publisher,
    publisher_company_name,
    ld_dwhs_app_publisher_affiliate_key,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue,
    CAST(SUM(COALESCE(true_inquiry, 0)) AS INTEGER) AS inquiries,
    CAST(ROUND(SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0), 2) AS DECIMAL(18,2)) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
GROUP BY 1, 2, 3
ORDER BY 6 DESC
-- WRONG: Question only asked for "publisher key" and "RPI", but includes many extra columns
```

**CORRECT (Minimal Column Selection):**
```sql
SELECT 
    ld_dwhs_app_publisher_affiliate_key,
    CAST(ROUND(SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0), 2) AS DECIMAL(18,2)) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
GROUP BY 1
ORDER BY 2 DESC
```

**Key Points:** **CRITICAL:** Grounding payload lists authorized columns (what you CAN use), NOT required columns (what you MUST use). Only include columns explicitly mentioned: "by publisher key" → only `ld_dwhs_app_publisher_affiliate_key`. Only include requested metric: "RPI" → only RPI calculation. **DO NOT** include related columns or intermediate calculations unless explicitly requested. **Rule:** When question asks for "X by Y", SELECT only Y (grouping column) + X (metric/calculation).

---

## Example 9: Revenue by State (Minimal Columns)

**Input:** `User Question: Revenue by state | Grounding: {"columns": ["tdc_state", "ld_publisher", "revenue", "be_conversion_created_date", "traffic_day"], "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}], "group_by": ["tdc_state"], "aggregations": [{"function": "SUM", "column": "revenue"}]}`

**WRONG (Including Unnecessary Columns):**
```sql
-- WRONG: Includes ld_publisher, month (not requested)
SELECT 
    ld_publisher,
    tdc_state,
    CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1, 2, 3
ORDER BY 4 DESC
-- WRONG: Question only asked for "by state", but includes publisher and month grouping
```

**CORRECT (Minimal Column Selection):**
```sql
SELECT 
    tdc_state,
    CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
ORDER BY 2 DESC
```

**Key Points:** Question asks "by state" → only include `tdc_state`. Question asks for "revenue" → only include revenue calculation. Date filter used in WHERE (not in SELECT unless time grouping requested). **DO NOT** include date grouping in SELECT unless user asks for time-series data. **DO NOT** include other grouping columns unless explicitly requested.

---

## Quick Reference Patterns

### **Date Operations**
```sql
-- SELECT (cast to DATE to remove time component)
CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month
-- WHERE (relative dates)
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
-- WHERE (current period)
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE)
-- GROUP BY (no CAST needed, or use numeric)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))  -- OR GROUP BY 1
```

### **Aggregations & Formatting**
```sql
-- Aggregation (always COALESCE)
SUM(COALESCE(revenue, 0))

-- Currency (2 decimals, cast to DECIMAL to avoid floating-point issues)
CAST(ROUND(SUM(COALESCE(revenue, 0)), 2) AS DECIMAL(18,2)) AS revenue

-- Average (2 decimals, cast to DECIMAL)
CAST(ROUND(AVG(COALESCE(be_actual_loan_amount, 0)), 2) AS DECIMAL(18,2)) AS avg_loan_amount

-- Percentage (2-4 decimals, cast to DECIMAL)
CAST(ROUND(SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0), 2) AS DECIMAL(18,2)) AS rpi

-- Counts (integers)
CAST(SUM(COALESCE(inquiries, 0)) AS INTEGER) AS inquiries

-- Division (always NULLIF)
SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0)
```

### **Top N vs General Queries**
```sql
-- Top N: ORDER BY position DESC, include LIMIT
ORDER BY 2 DESC
LIMIT 5

-- General: ORDER BY column ASC, no LIMIT
ORDER BY month ASC
-- (omit LIMIT)
```

---

## Common Mistakes to Avoid

**Using trx_Date as column name**: `WHERE trx_Date >= ...` ❌ → `WHERE COALESCE(be_conversion_created_date, traffic_day) >= ...` ✅

**Using individual date columns**: `WHERE be_conversion_created_date >= ...` ❌ → `WHERE COALESCE(...) >= ...` ✅

**Not casting DATE_TRUNC to DATE in SELECT**: `SELECT DATE_TRUNC(...) AS month` → outputs `2025-09-29 00:00:00` ❌ → `SELECT CAST(DATE_TRUNC(...) AS DATE) AS month` → outputs `2025-09-29` ✅

**ROUND without DECIMAL cast**: `ROUND(AVG(...), 2)` → outputs `13.319999999999999` ❌ → `CAST(ROUND(AVG(...), 2) AS DECIMAL(18,2))` → outputs `13.32` ✅

**Rounding in wrong place**: `WHERE ROUND(...) > 1000` ❌ or `ROUND(SUM(...) / SUM(...), 2)` ❌ → Round ONLY in SELECT for display ✅

**Treating quad_is_robot as numeric**: `COALESCE(quad_is_robot, 0) = 1` ❌ → `quad_is_robot = '1'` ✅

**Missing COALESCE**: `SUM(revenue)` ❌ → `SUM(COALESCE(revenue, 0))` ✅

**Missing NULLIF**: `SUM(revenue) / SUM(inquiries)` ❌ → `SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0)` ✅

**Missing schema prefix**: `FROM bt_pl_summary_13mo_ctas` ❌ → `FROM quinsight.bt_pl_summary_13mo_ctas` ✅

**Using MAX date for relative dates**: `DATEADD(month, -3, (SELECT MAX(date) FROM table))` ❌ → `DATEADD(month, -3, CURRENT_DATE)` ✅

**Adding LIMIT to general queries**: `SELECT ... LIMIT 5000` ❌ (unless Top N) → `SELECT ...` ✅ (no LIMIT)

**Returning single totals for time-based queries**: `SELECT SUM(...)` for "revenue past 12 weeks" ❌ → `SELECT CAST(DATE_TRUNC('week', ...) AS DATE) AS week, SUM(...) ... GROUP BY ...` ✅

**Including unnecessary columns**: Including `ld_publisher`, `publisher_company_name` when only `ld_dwhs_app_publisher_affiliate_key` requested ❌ → Only include explicitly requested columns ✅

**Measures in WHERE**: `WHERE revenue > 0` ❌ → `HAVING SUM(COALESCE(revenue, 0)) > 0` ✅

---

## Key Reminders

1. **Column names are CASE-SENSITIVE** - Use exactly as provided
2. **Always use COALESCE** - Every numeric aggregation must wrap column in COALESCE (not for string fields)
3. **Always use NULLIF** - Every division must use NULLIF for denominator
4. **Date handling (MANDATORY)** - ALWAYS use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
5. **"trx_Date" is NOT a column** - When grounding payload mentions "trx_Date", replace with `COALESCE(be_conversion_created_date, traffic_day)`
6. **NEVER write trx_Date in SQL** - It's a logical reference, always expand to full COALESCE expression
7. **quad_is_robot is a VARCHAR** - Use string comparisons: `quad_is_robot = '1'` (with quotes), NOT numeric
8. **Time-based queries (CRITICAL)** - When user asks for metrics over time period, ALWAYS return drill-down data with date grouping, NOT single total
9. **Relative dates** - Always use CURRENT_DATE with DATEADD (not MAX date from data)
10. **Formulas** - Use exact formula expressions from grounding payload
11. **Column selection (CRITICAL)** - Only include columns explicitly requested, NOT all authorized columns from grounding payload
12. **Table names** - Always include schema prefix `quinsight.`
13. **Column aliases** - Simple names, no spaces, no quotes
14. **ORDER BY** - Include for consistent results (especially time series)
15. **LIMIT** - Only for Top N queries (Top 5, Top 10, etc.), NOT for general queries

**Remember: Return ONLY the SQL query - nothing else!**
