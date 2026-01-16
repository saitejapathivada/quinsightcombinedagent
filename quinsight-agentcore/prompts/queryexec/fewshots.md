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
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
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
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
```

**Key Points:**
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
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,
    SUM(COALESCE(true_inquiry, 0)) AS inquiries,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -13, CURRENT_DATE)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
```

**Key Points:**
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

**Key Points:**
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
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week,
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
-- SELECT clause
DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month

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

## Common Mistakes to Avoid

**Using trx_Date as a column name (WRONG):**
```sql
WHERE trx_Date >= DATEADD(month, -3, CURRENT_DATE)  -- WRONG - trx_Date is not a column
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)  -- CORRECT
```

**Using individual date columns (WRONG):**
```sql
WHERE be_conversion_created_date >= DATEADD(month, -3, CURRENT_DATE)  -- WRONG
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)  -- CORRECT
```

**Treating quad_is_robot as numeric (WRONG):**
```sql
-- WRONG: Numeric comparison without quotes
SUM(CASE WHEN COALESCE(quad_is_robot, 0) = 1 THEN 1 ELSE 0 END)  -- WRONG - it's a string field

-- CORRECT: String comparison with quotes
SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END)  -- CORRECT
```

**Missing COALESCE in aggregations (WRONG):**
```sql
SUM(revenue)  -- WRONG
SUM(COALESCE(revenue, 0))  -- CORRECT
```

**Missing NULLIF in divisions (WRONG):**
```sql
SUM(revenue) / SUM(inquiries)  -- WRONG
SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(inquiries, 0)), 0)  -- CORRECT
```

**Missing schema prefix (WRONG):**
```sql
FROM bt_pl_summary_13mo_ctas  -- WRONG
FROM quinsight.bt_pl_summary_13mo_ctas  -- CORRECT
```

**Using MAX date for relative dates (WRONG):**
```sql
WHERE date >= DATEADD(month, -3, (SELECT MAX(date) FROM table))  -- WRONG
WHERE date >= DATEADD(month, -3, CURRENT_DATE)  -- CORRECT
```

**Adding LIMIT to general queries (WRONG):**
```sql
SELECT ... LIMIT 5000  -- WRONG (unless Top N)
SELECT ...  -- CORRECT (no LIMIT for general queries)
```

**Returning single totals for time-based queries (WRONG):**
```sql
-- User asks: "revenue past 12 weeks"
SELECT SUM(COALESCE(revenue, 0)) AS revenue 
FROM quinsight.bt_pl_summary_13mo_ctas 
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
-- WRONG: Returns single row with total (user wants drill-down)
```

**CORRECT (Time-series drill-down):**
```sql
-- User asks: "revenue past 12 weeks"
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas 
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week ASC
-- CORRECT: Returns 12 rows, one per week (drill-down data)
```

**Measures in WHERE clause (WRONG):**
```sql
WHERE revenue > 0  -- WRONG
HAVING SUM(COALESCE(revenue, 0)) > 0  -- CORRECT
```

---

## Key Reminders

1. **Column names are CASE-SENSITIVE** - Use exactly as provided
2. **Always use COALESCE** - Every numeric aggregation must wrap column in COALESCE (not for string fields)
3. **Always use NULLIF** - Every division must use NULLIF for denominator
4. **Date handling (MANDATORY)** - ALWAYS use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
5. **"trx_Date" is NOT a column** - When grounding payload mentions "trx_Date", replace it with `COALESCE(be_conversion_created_date, traffic_day)` in SQL
6. **NEVER write trx_Date in SQL** - It's a logical reference, not a real column. Always expand to full COALESCE expression
7. **quad_is_robot is a VARCHAR** - Use string comparisons: `quad_is_robot = '1'` (with quotes), NOT numeric comparisons
8. **Time-based queries (CRITICAL)** - When user asks for metrics over a time period (past N weeks/months), ALWAYS return drill-down data with date grouping, NOT a single total
9. **Relative dates** - Always use CURRENT_DATE with DATEADD (not MAX date from data)
10. **Formulas** - Use exact formula expressions from grounding payload
11. **Table names** - Always include schema prefix `quinsight.`
12. **Column aliases** - Simple names, no spaces, no quotes
13. **ORDER BY** - Include for consistent results (especially time series)
14. **LIMIT** - Only for Top N queries (Top 5, Top 10, etc.), NOT for general queries

**Remember: Return ONLY the SQL query - nothing else!**