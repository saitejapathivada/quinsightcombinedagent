# SQL Generation Few-Shot Examples

These examples demonstrate how to convert grounding payloads into SQL queries following Redshift best practices.

**CRITICAL: Date Handling (MANDATORY FOR ALL QUERIES)**
- For ALL queries, you MUST always use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
- This is equivalent to `IFNULL(be_conversion_created_date, traffic_day)` (using Redshift's COALESCE syntax)
- Always include both `be_conversion_created_date` and `traffic_day` columns in your FROM clause if the table contains them
- Never use the individual date columns directly - always use the COALESCE calculation
- This applies to SELECT, WHERE, GROUP BY, and ORDER BY clauses

## Example 1: Simple Revenue Aggregation with Date Filter (CURRENT_DATE)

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
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
```

## Example 2: Revenue with Relative Date Range (CURRENT_DATE)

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
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
LIMIT 5000
```

## Example 3: Multi-Metric with Formula (RPI) - CURRENT_DATE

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
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,
    SUM(COALESCE(true_inquiry, 0)) AS inquiries,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -13, CURRENT_DATE)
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
SELECT 
    CASE 
        WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
        ELSE ld_vendor_name 
    END AS vendor_derived,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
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
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= DATEADD(week, -4, CURRENT_DATE)
GROUP BY 1
ORDER BY 1
```

## Key Patterns to Follow

1. **Column names are CASE-SENSITIVE**: Use column names exactly as provided in grounding payload (e.g., `be_conversion_created_date` not `BE_CONVERSION_CREATED_DATE`)
2. **Always use COALESCE**: Every aggregation must wrap the column in COALESCE
3. **Always use NULLIF**: Every division must use NULLIF for denominator
4. **Date handling (MANDATORY)**: ALWAYS use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations (SELECT, WHERE, GROUP BY, ORDER BY). This is equivalent to `IFNULL(be_conversion_created_date, traffic_day)`. Never use the individual date columns directly. Always include both columns in FROM clause if the table contains them, even if grounding payload doesn't explicitly mention both.
5. **Relative dates**: Always use CURRENT_DATE with DATEADD for relative date filters (not MAX date from data)
6. **Formulas**: Use exact formula expressions from grounding payload
7. **Table names**: Always include schema prefix `quinsight.` for table names
8. **Column aliases**: Simple names, no spaces, no quotes
9. **Order**: Include ORDER BY for consistent results (especially for time series)
10. **Limit**: Only include LIMIT when user asks for Top N queries (Top 5, Top 10, etc.)
   - For general queries, do NOT include LIMIT clause - return all data
   - For Top N queries, include LIMIT N matching user request

## Date Calculation Guidelines

**MANDATORY: trx_Date Calculation for ALL Queries**
- For ALL queries, you MUST use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
- This is equivalent to `IFNULL(be_conversion_created_date, traffic_day)` (using Redshift's COALESCE syntax)
- Always include both `be_conversion_created_date` and `traffic_day` columns in FROM clause if table contains them
- Never use `be_conversion_created_date` or `traffic_day` directly - always use the COALESCE calculation
- This applies to: SELECT (when showing dates), WHERE (date filters), GROUP BY (date grouping), ORDER BY (date ordering)

**Use CURRENT_DATE for Relative Dates:**
- Relative dates: "last 3 months", "this month", "past 13 months" → Use `DATEADD(month, -3, CURRENT_DATE)` with `COALESCE(be_conversion_created_date, traffic_day)`
- "Current" time periods: "this week", "this year" → Use `DATE_TRUNC('week', CURRENT_DATE)` or `DATE_TRUNC('year', CURRENT_DATE)` with `COALESCE(be_conversion_created_date, traffic_day)`
- Always calculate from CURRENT_DATE, not from MAX date in data

**Use Absolute Dates When Specified:**
- User specifies exact dates: "January 2025", "Q1 2025" → Use literal date values with `COALESCE(be_conversion_created_date, traffic_day)`
- Grounding payload has absolute date values: "2025-01-01" → Use as provided with `COALESCE(be_conversion_created_date, traffic_day)`

## Common Mistakes to Avoid

❌ **Don't use individual date columns directly:**
```sql
WHERE be_conversion_created_date >= DATEADD(month, -3, CURRENT_DATE)  -- WRONG (using individual column)
WHERE traffic_day >= DATEADD(month, -3, CURRENT_DATE)  -- WRONG (using individual column)
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)  -- CORRECT (always use COALESCE)
```

❌ **Don't change column name casing:**
```sql
WHERE BE_CONVERSION_CREATED_DATE >= ...  -- WRONG (changed casing)
WHERE be_conversion_created_date >= ...  -- WRONG (should use COALESCE, not individual column)
WHERE COALESCE(be_conversion_created_date, traffic_day) >= ...  -- CORRECT (exact casing + COALESCE)
```

❌ **Don't use MAX date from data for relative dates:**
```sql
-- WRONG (using data-aware approach with MAX date)
WITH data_range AS (
    SELECT MAX(COALESCE(be_conversion_created_date, traffic_day)) AS max_date
    FROM bt_pl_summary_13mo_ctas
)
WHERE date >= DATEADD(month, -3, (SELECT max_date FROM data_range))

-- CORRECT (use CURRENT_DATE)
WHERE date >= DATEADD(month, -3, CURRENT_DATE)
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

