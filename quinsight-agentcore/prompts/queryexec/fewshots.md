# SQL Generation Few-Shot Examples

**CRITICAL: Date Handling (MANDATORY FOR ALL QUERIES)**
- **ALWAYS** use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
- **IMPORTANT:** trx_Date is NOT a column in the table - it must always be written as the full COALESCE expression
- **NEVER** write `trx_Date` as a column name in SQL - always use `COALESCE(be_conversion_created_date, traffic_day)`
- **NEVER** use individual date columns directly - always use COALESCE calculation
- Applies to: SELECT, WHERE, GROUP BY, ORDER BY clauses

---

## Example 1: Simple Revenue Aggregation (Current Month)

**Input:**
```
User Question: Revenue this month

Allowed Tables: bt_pl_summary_13mo_ctas
Allowed Columns: be_conversion_created_date, traffic_day, revenue

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "current", "unit": "months", "count": 0}}],
  "group_by": ["week"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**Output:**
```sql
SELECT 
    CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
```

**Key Points:**
- Uses CURRENT_DATE for "this month" filter
- COALESCE for date operations
- No LIMIT (general query, not Top N)

---

## Example 2: Revenue with Relative Date Range (Last 3 Months)

**Input:**
```
User Question: Revenue past 3 months

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}],
  "group_by": ["month"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**Output:**
```sql
WITH base_data AS (
    SELECT 
        CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month,
        COALESCE(revenue, 0) AS revenue
    FROM quinsight.bt_pl_summary_13mo_ctas
    WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
)
SELECT month, SUM(revenue) AS revenue
FROM base_data
GROUP BY month
ORDER BY month ASC
```

**Key Points:**
- Uses WITH (CTE) for structure and readability (base_data)
- Uses DATEADD with CURRENT_DATE for relative dates
- COALESCE in WHERE clause for date filter
- No LIMIT (general query)

---

## Example 3: Multi-Metric with Formula (RPI)

**Input:**
```
User Question: Show inquiries, revenue and RPI for past 13 months

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "true_inquiry", "revenue"],
  "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 13}}],
  "group_by": ["month"],
  "aggregations": [
    {"function": "SUM", "column": "true_inquiry"},
    {"function": "SUM", "column": "revenue"}
  ],
  "formulas": [{
    "name": "rpi",
    "expression": "SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0)"
  }]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**Output:**
```sql
WITH base_data AS (
    SELECT 
        DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month_key,
        COALESCE(true_inquiry, 0) AS true_inquiry,
        COALESCE(revenue, 0) AS revenue
    FROM quinsight.bt_pl_summary_13mo_ctas
    WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -13, CURRENT_DATE)
)
SELECT 
    CAST(month_key AS DATE) AS month,
    SUM(true_inquiry) AS inquiries,
    SUM(revenue) AS revenue,
    SUM(revenue) / NULLIF(SUM(true_inquiry), 0) AS rpi
FROM base_data
GROUP BY month_key
ORDER BY month ASC
```

**Key Points:**
- Uses WITH (CTE) for readability; base_data holds pre-aggregation logic
- RPI formula uses NULLIF for division
- All aggregations use COALESCE
- Formula matches grounding payload exactly

---

## Example 4: Top N with Vendor Derived (Production Pattern)

**Input:**
```
User Question: Top 5 clients by Revenue (last 3 months)

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "ld_vendor_name", "ld_vendor_key", "be_lead_buyer_name", "revenue"],
  "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}],
  "group_by": ["vendor_derived"],
  "aggregations": [{"function": "SUM", "column": "revenue"}],
  "formulas": [{
    "name": "vendor_derived",
    "expression": "CASE WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name ELSE ld_vendor_name END"
  }],
  "order_by": [{"column": "revenue", "direction": "DESC"}],
  "limit": 5,
  "having": [{"column": "revenue", "operator": ">", "value": 0}]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**Output:**
```sql
WITH base_data AS (
    SELECT 
        CASE 
            WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
            WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
            WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
            ELSE ld_vendor_name 
        END AS vendor_derived,
        COALESCE(revenue, 0) AS revenue
    FROM quinsight.bt_pl_summary_13mo_ctas
    WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
)
SELECT vendor_derived, SUM(revenue) AS revenue
FROM base_data
GROUP BY 1
HAVING SUM(revenue) > 0
ORDER BY 2 DESC
LIMIT 5
```

**Key Points:**
- Uses WITH (CTE) to isolate vendor_derived logic; final SELECT aggregates and applies Top N
- Uses numeric GROUP BY (production pattern)
- Includes LIMIT for Top N query
- HAVING clause filters aggregated results
- ORDER BY uses column position (2 = revenue)

---

## Example 5: Complex Formula - Media Margin (Production Pattern)

**Input:**
```
User Question: Top 5 publishers by Media Margin$

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "ld_publisher", "revenue", "ppc_cost", "quad_cpc_commission", "ld_commission"],
  "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}],
  "group_by": ["ld_publisher"],
  "aggregations": [
    {"function": "SUM", "column": "revenue"},
    {"function": "SUM", "column": "ppc_cost"},
    {"function": "SUM", "column": "quad_cpc_commission"},
    {"function": "SUM", "column": "ld_commission"}
  ],
  "formulas": [
    {
      "name": "media_cost",
      "expression": "SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0))"
    },
    {
      "name": "media_margin",
      "expression": "SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0))"
    }
  ],
  "order_by": [{"column": "media_margin", "direction": "DESC"}],
  "limit": 5,
  "having": [{"column": "media_margin", "operator": ">", "value": 0}]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**Output:**
```sql
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost,
    SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5
```

**Key Points:**
- Multiple formulas (media_cost and media_margin)
- Media margin formula matches production exactly
- ORDER BY uses column position (4 = media_margin)

---

## Example 6: Weekly Grouping - Drill-Down Data (CRITICAL)

**Input:**
```
User Question: Revenue past 12 weeks

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [{"column": "trx_Date", "operator": "BETWEEN", "value": {"relative": "last", "unit": "weeks", "count": 12}}],
  "group_by": ["week"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**WRONG (Single Total - DO NOT DO THIS):**
```sql
SELECT SUM(COALESCE(revenue, 0)) AS revenue 
FROM quinsight.bt_pl_summary_13mo_ctas 
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
-- Returns: Single row with total revenue (WRONG - user wants drill-down)
```

**CORRECT (Weekly Drill-Down):**
```sql
SELECT 
    CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week ASC
-- Returns: 12 rows, one per week (CORRECT - drill-down data)
```

**Key Points:**
- **CRITICAL**: For time-based queries, ALWAYS include date grouping in SELECT and GROUP BY
- Weekly grouping with DATE_TRUNC('week', ...)
- Returns drill-down data (12 rows), NOT a single total
- Uses BETWEEN for date range filter
- ORDER BY week ASC for chronological order

**Decision Rule:**
- If user asks for metrics "past N weeks/months" → MUST return time-series drill-down
- If user explicitly asks for "total" or "sum" without time context → Can return single value
- When in doubt, return drill-down data for time-based queries

---

## Example 7: Bot Traffic Analysis (String Field Handling)

**Input:**
```
User Question: Show bot clicks ratio by media channel

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "tdc_media_channel", "quad_is_robot", "tdc_clicks", "tdc_hostpost_click", "unique_sh_offer_clicks"],
  "filters": [{"column": "trx_Date", "operator": ">=", "value": {"relative": "last", "unit": "months", "count": 3}}],
  "group_by": ["tdc_media_channel"],
  "aggregations": [
    {"function": "SUM", "column": "tdc_clicks"},
    {"function": "SUM", "column": "tdc_hostpost_click"},
    {"function": "SUM", "column": "unique_sh_offer_clicks"}
  ]
}

NOTE: "trx_Date" in the filter is a logical reference that you must expand to COALESCE(be_conversion_created_date, traffic_day) in your SQL
```

**Output:**
```sql
SELECT 
    tdc_media_channel,
    SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END) AS bot_clicks,
    SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0)) AS total_clicks,
    SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END) / NULLIF(SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0)), 0) AS bot_ratio
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
ORDER BY 1 ASC
```

**Key Points:**
- **CRITICAL:** `quad_is_robot` is a VARCHAR field - uses string comparison `= '1'` with quotes
- NEVER use `COALESCE(quad_is_robot, 0) = 1` - this causes type mismatch errors
- Total clicks formula uses proper aggregation of click fields
- Bot ratio uses NULLIF to avoid division by zero
- Uses CASE WHEN to count bot records

---

## Quick Reference Patterns

### **Date Operations**
```sql
-- SELECT clause (CAST to DATE to remove time portion)
CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month

-- WHERE clause (relative dates)
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)

-- WHERE clause (current period)
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE)

-- GROUP BY
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
-- OR numeric (production pattern)
GROUP BY 1
```

### **Aggregations**
```sql
SUM(COALESCE(revenue, 0))  -- Always use COALESCE
COUNT(DISTINCT COALESCE(customer_id, ''))  -- For distinct counts
AVG(COALESCE(amount, 0))  -- For averages
```

### **Divisions**
```sql
SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0)  -- Always use NULLIF
```

### **Top N Queries**
```sql
ORDER BY 2 DESC  -- Use column position
LIMIT 5  -- Include LIMIT for Top N
```

### **General Queries**
```sql
-- No LIMIT clause - return all data
ORDER BY month ASC  -- Default ordering
```

---
