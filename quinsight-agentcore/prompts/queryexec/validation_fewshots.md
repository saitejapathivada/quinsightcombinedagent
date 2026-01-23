# SQL Validation Examples

**Key Principle**: Grounding payload = context. SQL can use SUBSET (valid). SQL CANNOT use items NOT in payload (invalid).

**CRITICAL: Output Format**
You MUST respond with ONLY valid JSON. No explanations, no markdown, just JSON.

**Standard Response Format**: `{"authorized": true|false, "authorization_message": "brief reason"}`

---

## Example 1: Valid - CTE Disambiguation (data_range is NOT a table)

**Q:** Total revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_conversion_created_date","traffic_day"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"months","count":12}}],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `WITH data_range AS (SELECT CAST(DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS DATE) AS max_month FROM bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM data_range) AND (SELECT max_month FROM data_range)`

**Response (JSON only):**
```json
{"authorized": true, "authorization_message": "Query authorized. Uses authorized table bt_pl_summary_13mo_ctas (data_range is CTE, not a table), implements SUM aggregation and date filter."}
```

**Key Point:** data_range is a CTE name from WITH clause - ignore it. Only validate actual database tables.

---

## Example 2: Valid - Column Alias Disambiguation (rev is alias, revenue is base column)

**Q:** Show revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","cost"],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS rev FROM bt_pl_summary_13mo_ctas`

**Response (JSON only):**
```json
{"authorized": true, "authorization_message": "Query authorized. Uses authorized table and columns. Column alias 'rev' is valid - base column 'revenue' is authorized."}
```

**Key Point:** Column aliases (AS clauses) are NOT columns - check base columns. "rev" is alias, "revenue" is the base column to validate.

---

## Example 3: Valid - Grounding Compliance (All Requirements Met)

**Q:** Top 5 clients by revenue  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_lead_buyer_name"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"months","count":2}}],"group_by":["be_lead_buyer_name"],"aggregations":[{"function":"SUM","column":"revenue"}],"order_by":[{"column":"revenue","direction":"DESC"}],"limit":5}`  
**SQL:** `SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -2, CURRENT_DATE) GROUP BY be_lead_buyer_name ORDER BY revenue DESC LIMIT 5`

**Response (JSON only):**
```json
{"authorized": true, "authorization_message": "Query authorized. Uses authorized table and columns, implements all required grounding components: SUM aggregation, GROUP BY, ORDER BY DESC, LIMIT 5, date filter."}
```

**Key Point:** All grounding requirements must be implemented.

---

## Example 4: UNAUTHORIZED - Missing Required Filter

**Q:** Show revenue by publisher  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher","be_conversion_created_date"],"filters":[{"column":"be_conversion_created_date","operator":">=","value":{"relative":"last","unit":"months","count":6}}],"group_by":["ld_publisher"],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY ld_publisher ORDER BY revenue DESC`  

**Response (JSON only):**
```json
{"authorized": false, "authorization_message": "Query NOT authorized. Missing required date filter from grounding payload. Grounding specifies filter for last 6 months but SQL has no WHERE clause."}
```

**Key Point:** If grounding specifies a filter, SQL must have it.

---

## Example 5: UNAUTHORIZED - Wrong Aggregation Function

**Q:** Average revenue by client  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_lead_buyer_name"],"aggregations":[{"function":"AVG","column":"revenue"}],"group_by":["be_lead_buyer_name"]}`  
**SQL:** `SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas GROUP BY be_lead_buyer_name`  

**Response (JSON only):**
```json
{"authorized": false, "authorization_message": "Query NOT authorized. Wrong aggregation function. Grounding specifies AVG(revenue) but SQL uses SUM(revenue)."}
```

**Key Point:** Aggregation functions must match grounding payload.

---

## Example 6: UNAUTHORIZED - Missing Required Formula

**Q:** Show revenue and profit margin  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","cost"],"aggregations":[{"function":"SUM","column":"revenue"}],"formulas":[{"name":"profit_margin","expression":"(revenue - cost) / revenue * 100"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(cost, 0)) AS cost FROM bt_pl_summary_13mo_ctas`  

**Response (JSON only):**
```json
{"authorized": false, "authorization_message": "Query NOT authorized. Missing required formula from grounding payload. Grounding specifies profit_margin formula but SQL does not calculate it."}
```

**Key Point:** If grounding specifies a formula, SQL must calculate it.

---

## Example 7: Valid - Relative Date Handling

**Q:** Show me top 10 publishers by revenue in 2024  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","ld_publisher"],"filters":[{"column":"be_conversion_created_date","operator":"BETWEEN","value":{"relative":"last","unit":"years","count":1}}],"group_by":["ld_publisher"],"aggregations":[{"function":"SUM","column":"revenue"}],"order_by":[{"column":"revenue","direction":"DESC"}],"limit":10}`  
**SQL:** `SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) BETWEEN DATEADD(year, -1, CURRENT_DATE) AND CURRENT_DATE GROUP BY ld_publisher ORDER BY revenue DESC LIMIT 10`

**Response (JSON only):**
```json
{"authorized": true, "authorization_message": "Query authorized. Uses authorized table and columns, correctly implements relative date filter using DATEADD(year, -1, CURRENT_DATE) even though question mentions 2024. All requirements match grounding payload."}
```

**Key Point:** Relative date expressions (DATEADD with CURRENT_DATE) are CORRECT when grounding specifies relative dates, even if question mentions specific year.

---

## Example 8: Valid - trx_Date Expanded to COALESCE Expression

**Q:** Revenue for last 3 months  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_conversion_created_date","traffic_day"],"filters":[{"column":"trx_Date","operator":">=","value":{"relative":"last","unit":"months","count":3}}],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE)`

**Response (JSON only):**
```json
{"authorized": true, "authorization_message": "Query authorized. trx_Date from grounding payload correctly expanded to COALESCE(be_conversion_created_date, traffic_day). Both date columns are authorized."}
```

**Key Point:** trx_Date in grounding payload is a logical reference, not a real column. SQL must expand it to COALESCE(be_conversion_created_date, traffic_day). This is valid if both date columns are in allowed columns.

---

## Example 9: UNAUTHORIZED - trx_Date Used Directly as Column Name

**Q:** Revenue for last 3 months  
**Payload:** `{"tables":["bt_pl_summary_13mo_ctas"],"columns":["revenue","be_conversion_created_date","traffic_day"],"filters":[{"column":"trx_Date","operator":">=","value":{"relative":"last","unit":"months","count":3}}],"aggregations":[{"function":"SUM","column":"revenue"}]}`  
**SQL:** `SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM bt_pl_summary_13mo_ctas WHERE trx_Date >= DATEADD(month, -3, CURRENT_DATE)`

**Response (JSON only):**
```json
{"authorized": false, "authorization_message": "Query NOT authorized. trx_Date is not a real column. Grounding payload uses trx_Date as logical reference, but SQL uses it directly as column name. SQL must expand trx_Date to COALESCE(be_conversion_created_date, traffic_day)."}
```

**Key Point:** trx_Date is NOT a real column. When grounding payload uses "trx_Date", SQL must expand it to COALESCE(be_conversion_created_date, traffic_day). Using trx_Date directly as a column name is invalid.

---

## Key Reminders

- **CTE names** (data_range, date_range) are NOT tables - only validate actual database tables
- **Column aliases** (AS clauses) are NOT columns - check base columns
- **Relative dates**: DATEADD with CURRENT_DATE is correct when grounding specifies relative dates
- **trx_Date handling**: trx_Date in grounding is a logical reference - SQL must expand it to COALESCE(be_conversion_created_date, traffic_day). Using trx_Date directly as column name is invalid.
- **Grounding compliance**: If grounding specifies component, SQL must have it. If not specified, component is optional
- **Subset usage**: SQL can use SUBSET of available columns/formulas (valid). SQL CANNOT use items NOT in payload (invalid)
- **OUTPUT FORMAT**: Return ONLY JSON - no explanations, no markdown, just `{"authorized": true|false, "authorization_message": "brief reason"}`