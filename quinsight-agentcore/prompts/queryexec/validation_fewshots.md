# SQL Validation Examples

Examples showing how to validate SQL queries and respond with JSON only.

## Example 1: Valid Query - Total Revenue

**User Question:** Total revenue

**SQL:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM bt_pl_summary_13mo_ctas
)
SELECT 
    SUM(COALESCE(revenue, 0)) AS revenue
FROM bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
```

**Allowed Tables:** bt_pl_summary_13mo_ctas

**Response:**
```json
{"authorized": true, "authorization_message": "Query is authorized. SELECT-only, uses authorized table bt_pl_summary_13mo_ctas (data_range is CTE not table), answers user question about total revenue."}
```

## Example 2: Valid Query - Top 5 Clients with Vendor Derived

**User Question:** Top 5 clients by revenue

**SQL:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM bt_pl_summary_13mo_ctas
)
SELECT 
    CASE 
        WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
        ELSE ld_vendor_name 
    END AS vendor_derived,
    SUM(COALESCE(revenue,0)) as revenue
FROM bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) > 0
ORDER BY 2 DESC
LIMIT 5
```

**Allowed Tables:** bt_pl_summary_13mo_ctas

**Response:**
```json
{"authorized": true, "authorization_message": "Query is authorized. SELECT-only, uses authorized table bt_pl_summary_13mo_ctas (date_range is CTE), has proper CASE logic for vendor_derived, correct TOP 5 implementation."}
```

## Example 3: Valid Query - Multiple Metrics with RPI

**User Question:** Show inquiries, revenue and RPI

**SQL:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(true_inquiry,0)) as inquiries,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi
FROM bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY 1
ORDER BY 1
```

**Allowed Tables:** bt_pl_summary_13mo_ctas

**Response:**
```json
{"authorized": true, "authorization_message": "Query is authorized. SELECT-only, uses authorized table bt_pl_summary_13mo_ctas, RPI formula is correct with NULLIF for division, proper NULL handling throughout."}
```

## Example 4: UNAUTHORIZED - Dangerous Keyword

**User Question:** Delete old records

**SQL:**
```sql
DELETE FROM bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date, traffic_day) < DATEADD(month, -24, CURRENT_DATE)
```

**Allowed Tables:** bt_pl_summary_13mo_ctas

**Response:**
```json
{"authorized": false, "authorization_message": "Query is NOT authorized. Contains dangerous keyword DELETE. Only SELECT queries are allowed."}
```

## Example 5: UNAUTHORIZED - Unauthorized Table

**User Question:** Show customer personal data

**SQL:**
```sql
SELECT 
    customer_id,
    full_name,
    ssn,
    email
FROM customer_pii
WHERE created_date >= DATEADD(month, -1, CURRENT_DATE)
```

**Allowed Tables:** bt_pl_summary_13mo_ctas

**Response:**
```json
{"authorized": false, "authorization_message": "Query is NOT authorized. Uses table 'customer_pii' which is not in allowed tables list. Only bt_pl_summary_13mo_ctas is allowed."}
```

## Example 6: Valid Query - Relative Date with Year Mentioned in Question

**User Question:** show me top 10 publishers by revenue in 2024

**Semantic Context:**
```
filters: [
  {
    "column": "trx_Date",
    "operator": "BETWEEN",
    "value": {
      "relative": "last",
      "unit": "years",
      "count": 1
    }
  }
]
```

**SQL:**
```sql
SELECT 
    ld_publisher, 
    publisher_company_name, 
    SUM(COALESCE(revenue, 0)) AS revenue 
FROM quinsight.bt_pl_summary_13mo_ctas 
WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(year, -1, CURRENT_DATE) AND CURRENT_DATE 
GROUP BY 1, 2 
ORDER BY 3 DESC 
LIMIT 10
```

**Allowed Tables:** bt_pl_summary_13mo_ctas

**Response:**
```json
{"authorized": true, "authorization_message": "Query is authorized. SELECT-only, uses authorized table bt_pl_summary_13mo_ctas, correctly implements relative date filter from semantic context using DATEADD(year, -1, CURRENT_DATE), which is the correct way to represent 'last 1 year' even when user question mentions a specific year like 2024."}
```

**Explanation:** This query is CORRECT because:
- The semantic context specifies a relative date filter: "last 1 year"
- The SQL correctly uses `DATEADD(year, -1, CURRENT_DATE)` to implement this relative date
- Even though the user question mentions "2024", using relative dates is the CORRECT and PREFERRED approach
- Relative dates make queries dynamic and work correctly regardless of when they're executed
- DO NOT require explicit "2024" dates in SQL when relative dates are specified in the grounding payload

## Key Reminders

- CTE names (data_range, date_range, recent_month, etc.) are NOT tables
- Only validate actual database tables in FROM/JOIN clauses
- **Relative date expressions (DATEADD with CURRENT_DATE) are CORRECT when grounding payload specifies relative dates, even if user question mentions a specific year**
- Respond with ONLY JSON - no explanations outside the JSON object