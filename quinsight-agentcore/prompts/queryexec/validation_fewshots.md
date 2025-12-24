# SQL Validation Examples

**Key Principle**: Grounding payload = context. SQL can use SUBSET (valid). SQL CANNOT use items NOT in payload (invalid).

**Standard Response Format**: `{"authorized": true|false, "authorization_message": "reason"}`

---

## Example 1: Valid - Subset of Columns

**Q:** Total revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_conversion_created_date","traffic_day","cost","inquiries"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"months","count":12}}],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `WITH data_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM data_range) AND (SELECT max_month FROM data_range)`  
**Response:** `{"authorized": true, "authorization_message": "Query authorized. SELECT-only, uses authorized table bt_pl_summary_13mo_ctas (data_range is CTE), implements SUM aggregation and date filter. SQL uses subset of available columns (valid)."}`

---

## Example 2: Valid - Top 5 with All Requirements

**Q:** Top 5 clients by revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_vendor_name","be_lead_buyer_name","be_conversion_created_date","traffic_day"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"months","count":2}}],"group_by":["vendor_derived"],"aggregations":[{"function":"SUM","column":"revenue"}],"order_by":[{"column":"revenue","direction":"DESC"}],"limit":5}`  
**SQL:** `SELECT CASE WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name ELSE ld_vendor_name END AS vendor_derived, SUM(COALESCE(revenue,0)) as revenue FROM bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 HAVING SUM(COALESCE(revenue,0)) > 0 ORDER BY 2 DESC LIMIT 5`  
**Response:** `{"authorized": true, "authorization_message": "Query authorized. SELECT-only, uses authorized table, implements all requirements: SUM aggregation, GROUP BY vendor_derived, ORDER BY revenue DESC, LIMIT 5, relative date filter."}`

---

## Example 3: Valid - RPI Formula with Subset

**Q:** Show inquiries, revenue and RPI  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","true_inquiry","be_conversion_created_date","traffic_day","cost"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"months","count":12}}],"aggregations":[{"function":"SUM","column":"true_inquiry"},{"function":"SUM","column":"revenue"}],"formulas":[{"name":"rpi","expression":"revenue / true_inquiry"}],"group_by":["month"]}`  
**SQL:** `SELECT DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month, SUM(COALESCE(true_inquiry,0)) as inquiries, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi FROM bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM data_range) AND (SELECT max_month FROM data_range) GROUP BY 1 ORDER BY 1`  
**Response:** `{"authorized": true, "authorization_message": "Query authorized. SELECT-only, uses authorized table, implements SUM aggregations, RPI formula with NULLIF, GROUP BY month, relative date filter. SQL uses subset of available columns (valid)."}`

---

## Example 4: UNAUTHORIZED - Missing Filter

**Q:** Show revenue by publisher  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher","be_conversion_created_date"],"filters":[{"column":"be_conversion_created_date","operator":">=","value":{"relative":"last","unit":"months","count":6}}],"group_by":["ld_publisher"],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY ld_publisher ORDER BY revenue DESC`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Missing required date filter from grounding payload. Grounding specifies filter for last 6 months but SQL has no WHERE clause."}`

---

## Example 5: UNAUTHORIZED - Wrong Aggregation

**Q:** Average revenue by client  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_lead_buyer_name"],"aggregations":[{"function":"AVG","column":"revenue"}],"group_by":["be_lead_buyer_name"]}`  
**SQL:** `SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY be_lead_buyer_name`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Wrong aggregation function. Grounding specifies AVG(revenue) but SQL uses SUM(revenue)."}`

---

## Example 6: UNAUTHORIZED - Missing Formula

**Q:** Show revenue and profit margin  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","cost"],"aggregations":[{"function":"SUM","column":"revenue"}],"formulas":[{"name":"profit_margin","expression":"(revenue - cost) / revenue * 100"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(cost, 0)) AS cost FROM bt_pl_summary_13mo_ctas`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Missing required formula from grounding payload. Grounding specifies profit_margin formula but SQL does not calculate it."}`

---

## Example 7: UNAUTHORIZED - Wrong Group By

**Q:** Revenue by publisher and vendor  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher","ld_vendor_name"],"group_by":["ld_publisher","ld_vendor_name"],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY ld_publisher`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Wrong GROUP BY columns. Grounding specifies GROUP BY [ld_publisher, ld_vendor_name] but SQL only groups by ld_publisher."}`

---

## Example 8: UNAUTHORIZED - Missing Order By

**Q:** Top 10 publishers by revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher"],"group_by":["ld_publisher"],"aggregations":[{"function":"SUM","column":"revenue"}],"order_by":[{"column":"revenue","direction":"DESC"}],"limit":10}`  
**SQL:** `SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY ld_publisher LIMIT 10`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Missing required ORDER BY from grounding payload. Grounding specifies ORDER BY revenue DESC but SQL has no ORDER BY clause."}`

---

## Example 9: UNAUTHORIZED - Column Not in Payload

**Q:** Show revenue by client  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_lead_buyer_name"],"group_by":["be_lead_buyer_name"],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(cost, 0)) AS cost FROM bt_pl_summary_13mo_ctas GROUP BY be_lead_buyer_name`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Uses column 'cost' which is not in authorized columns list. SQL cannot use columns not listed in grounding payload."}`

---

## Example 10: UNAUTHORIZED - Formula Not in Payload

**Q:** Show revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","cost"],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(cost, 0)), 0) AS profit_margin FROM bt_pl_summary_13mo_ctas`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Calculates formula 'profit_margin' which is not specified in grounding payload. SQL cannot add formulas not listed in payload."}`

---

## Example 11: UNAUTHORIZED - Dangerous Keyword

**Q:** Delete old records  
**SQL:** `DELETE FROM bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) < DATEADD(month, -24, CURRENT_DATE)`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Contains dangerous keyword DELETE. Only SELECT queries are allowed."}`

---

## Example 12: UNAUTHORIZED - Unauthorized Table

**Q:** Show customer personal data  
**SQL:** `SELECT customer_id, full_name, ssn, email FROM customer_pii WHERE created_date >= DATEADD(month, -1, CURRENT_DATE)`  
**Allowed Tables:** bt_pl_summary_13mo_ctas  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Uses table 'customer_pii' which is not in allowed tables list. Only bt_pl_summary_13mo_ctas is allowed."}`

---

## Example 13: Valid - Relative Date (Year Mentioned)

**Q:** show me top 10 publishers by revenue in 2024  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher","publisher_company_name","be_conversion_created_date","traffic_day"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"years","count":1}}],"group_by":["ld_publisher","publisher_company_name"],"aggregations":[{"function":"SUM","column":"revenue"}],"order_by":[{"column":"revenue","direction":"DESC"}],"limit":10}`  
**SQL:** `SELECT ld_publisher, publisher_company_name, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(year, -1, CURRENT_DATE) AND CURRENT_DATE GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 10`  
**Response:** `{"authorized": true, "authorization_message": "Query authorized. SELECT-only, uses authorized table, correctly implements relative date filter using DATEADD(year, -1, CURRENT_DATE) even though question mentions 2024. All requirements match grounding payload."}`

---

## Example 14: Valid - Subset of Formulas

**Q:** Show revenue and inquiries  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","true_inquiry","cost"],"aggregations":[{"function":"SUM","column":"revenue"},{"function":"SUM","column":"true_inquiry"}],"formulas":[{"name":"rpi","expression":"revenue / true_inquiry"},{"name":"profit","expression":"revenue - cost"},{"name":"profit_margin","expression":"(revenue - cost) / revenue * 100"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(true_inquiry, 0)) AS inquiries FROM bt_pl_summary_13mo_ctas`  
**Response:** `{"authorized": true, "authorization_message": "Query authorized. SELECT-only, uses authorized table, implements required aggregations. SQL does not use formulas (rpi, profit, profit_margin) from payload, which is VALID - SQL can use subset of available formulas."}`

---

## Example 15: UNAUTHORIZED - Missing Join

**Q:** Revenue by client and vendor  
**Payload:** `{"tables":["clients","revenue"],"columns":["client_name","vendor_name","amount"],"joins":[{"type":"INNER","table1":"clients","table2":"revenue","condition":"clients.id = revenue.client_id"}],"group_by":["client_name","vendor_name"],"aggregations":[{"function":"SUM","column":"amount"}]}`  
**SQL:** `SELECT client_name, vendor_name, SUM(amount) AS revenue FROM clients GROUP BY client_name, vendor_name`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Missing required join from grounding payload. Grounding specifies INNER JOIN between clients and revenue but SQL only queries clients table."}`

---

## Example 16: UNAUTHORIZED - Missing Having

**Q:** Publishers with revenue over 1000  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher"],"group_by":["ld_publisher"],"aggregations":[{"function":"SUM","column":"revenue"}],"having":[{"column":"revenue","operator":">","value":1000}]}`  
**SQL:** `SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY ld_publisher`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. Missing required HAVING clause from grounding payload. Grounding specifies HAVING revenue > 1000 but SQL has no HAVING clause."}`

---

## Example 17: UNAUTHORIZED - Limit Exceeds

**Q:** Top 5 clients  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_lead_buyer_name"],"group_by":["be_lead_buyer_name"],"aggregations":[{"function":"SUM","column":"revenue"}],"order_by":[{"column":"revenue","direction":"DESC"}],"limit":5}`  
**SQL:** `SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY be_lead_buyer_name ORDER BY revenue DESC LIMIT 100`  
**Response:** `{"authorized": false, "authorization_message": "Query NOT authorized. LIMIT exceeds grounding payload specification. Grounding specifies limit: 5 but SQL uses LIMIT 100."}`

---

## Key Reminders

- CTE names (data_range, date_range) are NOT tables - only validate actual database tables
- Relative date expressions (DATEADD with CURRENT_DATE) are CORRECT when grounding specifies relative dates, even if question mentions specific year
- Grounding payload = context - SQL can use SUBSET of available columns/formulas (valid)
- SQL CANNOT use columns/formulas/tables NOT in payload (invalid)
- If grounding specifies component (filters, aggregations, formulas, group_by, order_by, joins, having, limit), SQL MUST implement it
- If grounding does NOT specify component, it's optional (SQL can include/omit)
- Respond with ONLY JSON - no explanations outside JSON object
