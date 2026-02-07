# SQL Generation Examples

**CRITICAL: Date Handling (MANDATORY FOR ALL QUERIES)**
- ALWAYS use `COALESCE(be_conversion_created_date, traffic_day)` for ALL date operations
- trx_Date is NOT a column - always use the full COALESCE expression
- Applies to: SELECT, WHERE, GROUP BY, ORDER BY clauses

---

## Example 1: Simple Revenue (Current Month)

**Question:** Revenue this month

**SQL:**
```sql
SELECT
    CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinstreet_financial_data_opt_v4
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week_start ASC
```

---

## Example 2: Revenue with Relative Date (Last 3 Months)

**Question:** Revenue past 3 months

**SQL:**
```sql
WITH base_data AS (
    SELECT
        CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month,
        COALESCE(revenue, 0) AS revenue
    FROM quinstreet_financial_data_opt_v4
    WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
)
SELECT month, SUM(revenue) AS revenue
FROM base_data
GROUP BY month
ORDER BY month ASC
```

---

## Example 3: Multi-Metric with Formula (RPI)

**Question:** Show inquiries, revenue and RPI for past 13 months

**SQL:**
```sql
WITH base_data AS (
    SELECT
        DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month_key,
        COALESCE(true_inquiry, 0) AS true_inquiry,
        COALESCE(revenue, 0) AS revenue
    FROM quinstreet_financial_data_opt_v4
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

**Key:** RPI formula uses NULLIF for division safety. All aggregations use COALESCE.

---

## Example 4: Top N with Vendor Derived

**Question:** Top 5 clients by Revenue (last 3 months)

**SQL:**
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
    FROM quinstreet_financial_data_opt_v4
    WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
)
SELECT vendor_derived, SUM(revenue) AS revenue
FROM base_data
GROUP BY 1
HAVING SUM(revenue) > 0
ORDER BY 2 DESC
LIMIT 5
```

**Key:** LIMIT for Top N. HAVING for filtering aggregated results. ORDER BY position.

---

## Example 5: Complex Formula (Media Margin)

**Question:** Top 5 publishers by Media Margin$

**SQL:**
```sql
SELECT
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost,
    SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin
FROM quinstreet_financial_data_opt_v4
WHERE COALESCE(be_conversion_created_date,traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5
```

---

## Example 6: Weekly Drill-Down (CRITICAL)

**Question:** Revenue past 12 weeks

**CORRECT (Drill-Down):**
```sql
SELECT
    CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinstreet_financial_data_opt_v4
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY week ASC
```

**WRONG (Single Total):**
```sql
SELECT SUM(COALESCE(revenue, 0)) AS revenue
FROM quinstreet_financial_data_opt_v4
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(week, -12, CURRENT_DATE) AND CURRENT_DATE
```

---

## Example 7: Bot Traffic (String Field)

**Question:** Show bot clicks ratio by media channel

**SQL:**
```sql
SELECT
    tdc_media_channel,
    SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END) AS bot_clicks,
    SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0)) AS total_clicks,
    SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END) / NULLIF(SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0)), 0) AS bot_ratio
FROM quinstreet_financial_data_opt_v4
WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)
GROUP BY 1
ORDER BY 1 ASC
```

**Key:** `quad_is_robot` is VARCHAR - use `= '1'` with quotes, NEVER numeric comparison.

---

## Example 8: Metric Bucketing (Multi-CTE)

**When to Use:** Question groups by ranges of a calculated ratio.

**Generic Pattern:**
```sql
WITH granular_metrics AS (
    SELECT
        date_column,
        SUM(numerator_column) AS total_numerator,
        SUM(denominator_column) AS total_denominator
    FROM table
    WHERE filters
    GROUP BY date_column
),
with_buckets AS (
    SELECT
        total_numerator / NULLIF(total_denominator, 0) AS derived_metric,
        CASE
            WHEN total_numerator / NULLIF(total_denominator, 0) < threshold_1 THEN 'Bucket 1'
            WHEN total_numerator / NULLIF(total_denominator, 0) < threshold_2 THEN 'Bucket 2'
            ELSE 'Bucket N'
        END AS metric_bucket
    FROM granular_metrics
)
SELECT metric_bucket, COUNT(*) AS row_count
FROM with_buckets
GROUP BY metric_bucket
ORDER BY CASE WHEN metric_bucket = 'Bucket 1' THEN 1 WHEN metric_bucket = 'Bucket 2' THEN 2 ELSE 999 END
```

---

## Example 9: Pivot Output

**When to Use:** Question asks for dimensions as columns.

```sql
SELECT
    grouping_dimension,
    SUM(CASE WHEN pivot_dimension = 'Value A' THEN measure END) AS value_a_total,
    SUM(CASE WHEN pivot_dimension = 'Value B' THEN measure END) AS value_b_total
FROM table_or_cte
GROUP BY grouping_dimension
```

---

## Quick Reference

| Pattern | SQL |
|---------|-----|
| Date filter (relative) | `COALESCE(...) >= DATEADD(unit, -N, CURRENT_DATE)` |
| Date filter (current) | `DATE_TRUNC('unit', COALESCE(...)) = DATE_TRUNC('unit', CURRENT_DATE)` |
| Aggregation | `SUM(COALESCE(column, 0))` |
| Division | `... / NULLIF(..., 0)` |
| Top N | `ORDER BY 2 DESC LIMIT 5` |
| GROUP BY | `GROUP BY 1` (numeric preferred) |
