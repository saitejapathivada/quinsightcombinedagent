# SQL Generation Few-Shot Examples

These examples demonstrate how to convert grounding payloads into SQL queries following Redshift best practices.

## Example 1: Simple Revenue Aggregation with Date Filter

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
FROM bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATE_TRUNC('month', CURRENT_DATE)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
LIMIT 5000
```

## Example 2: Revenue with Relative Date Range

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
FROM bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
LIMIT 5000
```

## Example 3: Multi-Metric with Formula (RPI)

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
FROM bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -13, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
LIMIT 5000
```

## Example 4: Top N with Vendor Derived Formula

**Input:**
```
User Question: Top 5 clients by revenue last 3 months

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
    SUM(COALESCE(revenue, 0)) AS revenue
FROM bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY vendor_derived
HAVING SUM(COALESCE(revenue, 0)) > 0
ORDER BY revenue DESC
LIMIT 5
```

## Example 5: Multiple Filters with Date Range

**Input:**
```
User Question: Revenue by week for October 2025

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["be_conversion_created_date", "traffic_day", "revenue"],
  "filters": [
    {
      "column": "trx_Date",
      "operator": ">=",
      "value": "2025-10-01"
    },
    {
      "column": "trx_Date",
      "operator": "<",
      "value": "2025-11-01"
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
FROM bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= '2025-10-01'
  AND COALESCE(be_conversion_created_date, traffic_day) < '2025-11-01'
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
LIMIT 5000
```

## Example 6: Simple Total (No Grouping)

**Input:**
```
User Question: What is the total revenue

Grounding Payload:
{
  "tables": ["bt_pl_summary_13mo_ctas"],
  "columns": ["revenue"],
  "aggregations": [{"function": "SUM", "column": "revenue"}]
}
```

**Output:**
```sql
SELECT SUM(COALESCE(revenue, 0)) AS total_revenue
FROM bt_pl_summary_13mo_ctas
LIMIT 5000
```

## Key Patterns to Follow

1. **Always use COALESCE**: Every aggregation must wrap the column in COALESCE
2. **Always use NULLIF**: Every division must use NULLIF for denominator
3. **Date handling**: Use `COALESCE(be_conversion_created_date, traffic_day)` for all date operations
4. **Formulas**: Use exact formula expressions from grounding payload
5. **Table names**: Use table name only, no schema prefix
6. **Column aliases**: Simple names, no spaces, no quotes
7. **Order**: Include ORDER BY for consistent results (especially for time series)
8. **Limit**: Always include LIMIT (default 5000 if not specified)

## Common Mistakes to Avoid

❌ **Don't use schema prefix:**
```sql
SELECT * FROM quinsight.bt_pl_summary_13mo_ctas  -- WRONG
SELECT * FROM bt_pl_summary_13mo_ctas  -- CORRECT
```

❌ **Don't forget COALESCE in aggregations:**
```sql
SUM(revenue)  -- WRONG
SUM(COALESCE(revenue, 0))  -- CORRECT
```

❌ **Don't forget NULLIF in divisions:**
```sql
SUM(revenue) / SUM(inquiries)  -- WRONG
SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0)  -- CORRECT
```

❌ **Don't use unsupported functions:**
```sql
FORMAT('$%,.2f', revenue)  -- WRONG (not supported in Redshift)
CAST(revenue AS DECIMAL(18,2))  -- CORRECT
```

❌ **Don't add measures to WHERE clause:**
```sql
WHERE revenue > 0  -- WRONG (measure in WHERE)
HAVING SUM(COALESCE(revenue, 0)) > 0  -- CORRECT (use HAVING for aggregates)
```

Remember: Return ONLY the SQL query - nothing else!

