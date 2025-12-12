# SQL Generation Few-Shot Examples

These examples demonstrate how to convert grounding payloads into SQL queries following Redshift best practices.

## Example 1: Simple Revenue Aggregation with Date Filter (Data-Aware)

**Input:**
```
User Question: Revenue this month

Allowed Tables: bt_pl_summary_13mo_ctas

Allowed Columns: be_conversion_created_date, traffic_day, revenue

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": {"relative": "current", "unit": "months", "count": 0}
    }
  ],
  "group_by": ["week"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}
```

**Output:**
```sql
WITH current_month AS (
    SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM current_month)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
```

## Example 2: Revenue with Relative Date Range (Data-Aware)

**Input:**
```
User Question: Revenue past 3 months

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": {"relative": "last", "unit": "months", "count": 3}
    }
  ],
  "group_by": ["month"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}
```

**Output:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
LIMIT 5000
```

## Example 3: Multi-Metric with Formula (RPI) - Data-Aware

**Input:**
```
User Question: Show inquiries, revenue and RPI for past 13 months

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "true_inquiry", "revenue"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": {"relative": "last", "unit": "months", "count": 13}
    }
  ],
  "group_by": ["month"],
  "aggregations": [
    {"function": "SUM", "column": "true_inquiry"},
    {"function": "SUM", "column": "revenue"}
  ],
  "formulas": [
    {
      "name": "rpi",
      "expression": "SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0)"
    }
  ]
}
```

**Output:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,
    SUM(COALESCE(true_inquiry, 0)) AS inquiries,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
LIMIT 5000
```

## Example 4: Top N with Vendor Derived Formula (Real Production SQL - faq_007)

**Input:**
```
User Question: Top 5 clients by Revenue (last 3 months)

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "ld_vendor_name", "ld_vendor_key", "be_lead_buyer_name", "revenue"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": {"relative": "last", "unit": "months", "count": 3}
    }
  ],
  "group_by": ["vendor_derived"],
  "aggregations": [{"function": "SUM", "column": "revenue"}],
  "formulas": [
    {
      "name": "vendor_derived",
      "expression": "CASE WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name ELSE ld_vendor_name END"
    }
  ],
  "order_by": [{"column": "revenue", "direction": "DESC"}],
  "limit": 5,
  "having": [{"column": "revenue", "operator": ">", "value": 0}]
}
```

**Output:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    CASE 
        WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
        ELSE ld_vendor_name 
    END AS vendor_derived,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) > 0
ORDER BY 2 DESC
LIMIT 5
```

## Example 5: Complex Multi-Column Formula - Media Margin (Real Production SQL - faq_008)

**Input:**
```
User Question: Top 5 publishers by Media Margin$

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "ld_publisher", "revenue", "ppc_cost", "quad_cpc_commission", "ld_commission"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": {"relative": "last", "unit": "months", "count": 3}
    }
  ],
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
```

**Output:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost,
    SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5
```

## Example 6: Revenue Past 4 Weeks (Real Production SQL - faq_004)

**Input:**
```
User Question: Revenue past 4 weeks

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": {"relative": "last", "unit": "weeks", "count": 4}
    }
  ],
  "group_by": ["week"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}
```

**Output:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week,
        DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY 1
ORDER BY 1
```

## Key Patterns to Follow

1. **Column names are CASE-SENSITIVE**: Use column names exactly as provided in grounding payload (e.g., `be_conversion_created_date` not `BE_CONVERSION_CREATED_DATE`)
2. **Always use COALESCE**: Every aggregation must wrap the column in COALESCE
3. **Always use NULLIF**: Every division must use NULLIF for denominator
4. **Date handling**: Use `COALESCE(be_conversion_created_date, traffic_day)` for all date operations
5. **Data-aware dates**: Use CTE with `MAX(date)` from data for relative date filters (not CURRENT_DATE)
6. **Formulas**: Use exact formula expressions from grounding payload
7. **Table names**: Use table name only, no schema prefix
8. **Column aliases**: Simple names, no spaces, no quotes
9. **Order**: Include ORDER BY for consistent results (especially for time series)
10. **Limit**: Only include LIMIT when user asks for Top N queries (Top 5, Top 10, etc.)
   - For general queries, do NOT include LIMIT clause - return all data
   - For Top N queries, include LIMIT N matching user request

## When to Use Data-Aware vs Absolute Dates

**Use Data-Aware (WITH CTE):**
- Relative dates: "last 3 months", "this month", "past 13 months"
- "Current" time periods: "this week", "this year"
- When user doesn't specify exact dates

**Use Absolute Dates:**
- User specifies exact dates: "January 2025", "Q1 2025"
- Grounding payload has absolute date values: "2025-01-01"

## Common Mistakes to Avoid

❌ **Don't change column name casing:**
```sql
WHERE BE_CONVERSION_CREATED_DATE >= ...  -- WRONG (changed casing)
WHERE be_conversion_created_date >= ...  -- CORRECT (exact casing from grounding payload)
```

❌ **Don't use CURRENT_DATE for relative dates:**
```sql
WHERE date >= DATEADD(month, -3, CURRENT_DATE)  -- WRONG (not data-aware)

-- CORRECT (data-aware - finds max date in data)
WITH data_range AS (
    SELECT MAX(COALESCE(be_conversion_created_date, traffic_day)) AS max_date
    FROM bt_pl_summary_13mo_ctas
)
WHERE date >= DATEADD(month, -3, (SELECT max_date FROM data_range))
```

**Always use schema prefix:**
```sql
SELECT * FROM bt_pl_summary_13mo_ctas  -- WRONG
SELECT * FROM quinsight.bt_pl_summary_13mo_ctas  -- CORRECT
```

**Don't forget COALESCE in aggregations:**
```sql
SUM(revenue)  -- WRONG
SUM(COALESCE(revenue, 0))  -- CORRECT
```

**Don't forget NULLIF in divisions:**
```sql
SUM(revenue) / SUM(inquiries)  -- WRONG
SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0)  -- CORRECT
```

**Don't use unsupported functions:**
```sql
FORMAT('$%,.2f', revenue)  -- WRONG (not supported in Redshift)
CAST(revenue AS DECIMAL(18,2))  -- CORRECT
```

**Don't add measures to WHERE clause:**
```sql
WHERE revenue > 0  -- WRONG (measure in WHERE)
HAVING SUM(COALESCE(revenue, 0)) > 0  -- CORRECT (use HAVING for aggregates)
```

Remember: Return ONLY the SQL query - nothing else!

