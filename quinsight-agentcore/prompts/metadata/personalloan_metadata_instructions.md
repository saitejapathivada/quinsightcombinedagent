Personal Loans Grounding Specification

These instructions provide BU-specific metadata instructions for the Personal Loans (PL).
The general agent role and grounding payload structure are defined in the system prompt.

1. Table information and grain

Database: quinsight
Schema: quinsight
Table name: bt_pl_summary_13mo_ctas
Table type: BASE TABLE

Table description:
bt_pl_summary_13mo_ctas is a 13-month summary table for Personal Loans (PL). It contains aggregated performance metrics for PL traffic, leads, inquiries, conversions, loans, revenue, costs, and borrower profiles, along with publisher, lender, channel, and credit/income segments.

Row grain (what one row represents):
Each row is an aggregated summary at the level of:

traffic_day
plus some combination of these dimensions:

* ld_publisher / publisher_company_name
* be_lead_buyer_name
* data_source
* tdc_state
* tdc_media_channel
* loan_amount_buckets
* income_buckets
* credit or debt ranges
* client_type / client_type_detail
* other categorical dimensions in this table.

The agent should assume that this is an aggregated summary table, not raw event-level data.

2. Date handling and time rules

Columns that represent dates or periods:

* traffic_day
* external_global_lead_created_date
* global_lead_created_date
* be_conversion_created_date
* be_underwriting_date
* tdc_global_created_date_calc
* crm_date_assigned
* crm_date_transferred
* publisher_commission_month (month label, string)
* qmp_commissionable_month (month label, string)

Unified transaction date (trx_Date):

* **CRITICAL:** trx_Date is NOT an actual column in the table - it is a calculated expression
* Define trx_Date as:
  COALESCE(be_conversion_created_date, traffic_day)
* When the user refers to generic "date", "day", "time period", "over time", the grounding payload should use "trx_Date" as the filter column name, but understand that the SQL generator will replace this with the full COALESCE expression
* When using trx_Date in filters, you MUST include both be_conversion_created_date and traffic_day in the columns array

Time grouping guidance:

* Daily: use the COALESCE expression directly
* Monthly: use DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
* Yearly: use EXTRACT(YEAR FROM COALESCE(be_conversion_created_date, traffic_day))
* “By commission month” or “by payout month”: use publisher_commission_month or qmp_commissionable_month when explicitly mentioned.

3. Column classification and meanings

3.1 Time-related columns

* traffic_day: base daily traffic date.
* external_global_lead_created_date: date the external lead was created.
* global_lead_created_date: internal/global lead created date.
* be_conversion_created_date: conversion date (when revenue is realized).
* be_underwriting_date: underwriting decision date.
* tdc_global_created_date_calc: calculated global created date for TDC.
* crm_date_assigned: date CRM record was assigned.
* crm_date_transferred: date CRM record was transferred.
* publisher_commission_month: commission/publisher month label.
* qmp_commissionable_month: QMP commissionable month label.

3.2 Publisher, vendor, and source dimensions

* data_source: data feed or source identifier.
* ld_publisher: publisher or affiliate identifier.
* ld_dwhs_app_publisher_affiliate_key: internal publisher/affiliate key.
* publisher_company_name: publisher company display name.
* comm_publisher_type: publisher classification/type.
* ld_vendor_name: vendor name.
* ld_vendor_key: vendor key/identifier.
* publisher_commission_month: month used for publisher commissions.
* qmp_commissionable_month: month used for QMP commissions.

3.3 Client, lender, and product dimensions

* be_lead_buyer_name: lender or client/buyer name.
* client_type: high-level client type (e.g., Lender, Aggregator).
* client_type_detail: more detailed client category (e.g., Business Lender, DS, DM).
* be_client_product_type: product type, such as Personal Loan, Debt Consolidation, Credit Repair.

3.4 Media, channel, and geography

* tdc_media_channel: media/traffic channel (e.g., SEM, Display, Email).
* tdc_state: US state or region.
* ppc_campaign_type: PPC campaign type or category.

3.5 Borrower profile, risk, and loan attributes

* income_buckets: borrower income bucket.
* loan_amount_buckets: requested or approved loan amount bucket.
* credit_ranges_master: master credit range bucket.
* is_credit_score_ping: whether a credit score ping was done.
* tdc_credit_pull_status: whether credit was pulled (status).
* tdc_external_global_credit_rating_calc: derived credit rating from original lead.
* tdc_external_global_credit_score_rating_calc: another representation of credit score rating.
* tdc_external_global_credit_range_calc: another credit range derivation.
* tdc_external_global_totalunsecureddebtrange_calc: total unsecured debt range.
* crm_unsecured_debt_range: CRM view of unsecured debt range.
* sf_total_debt_range: Salesforce or another system's total debt range.
* employment_status: borrower employment status.
* own_home: borrower home-ownership flag/category.
* offer_is_secure: whether the offer is secured or unsecured.
* tdc_external_global_loan_purpose_calc: loan purpose (debt consolidation, personal loan, etc.).
* offer_apr: APR of the loan offer.
* offer_term: loan term (e.g., months).
* offer_rank: ranking of the offer in the list.
* offer_rank_sum: aggregated rank measure across offers.

3.5.1 CREDIT SCORE COLUMNS - TYPES AND USAGE (CRITICAL)

There are multiple credit-related columns. You MUST choose the correct one based on user intent:

| Column | Type | Contains | Use When |
|--------|------|----------|----------|
| credit_ranges_master | CATEGORICAL | 'Poor', 'Fair', 'Good', 'Excellent', 'No Score' | User asks to GROUP BY credit band, or filter by category name |
| tdc_external_global_credit_range_calc | NUMERIC | Numeric values (e.g., 720, 680, 640) | User asks for numeric comparison (>=, <=, >, <) |
| tdc_external_global_credit_score_rating_calc | CATEGORICAL | Rating labels | Grouping by rating |
| tdc_external_global_credit_rating_calc | CATEGORICAL | Rating labels | Grouping by rating |

CRITICAL RULES:

1. User expresses NUMERIC threshold ("720+", "more than 700", "above 650", ">=720"):
   - Column: tdc_external_global_credit_range_calc
   - Operator: >=, >, <=, <
   - Example: tdc_external_global_credit_range_calc >= '720'

2. User expresses CATEGORY ("excellent credit", "good credit", "poor credit"):
   - Column: credit_ranges_master
   - Operator: = or IN
   - Values: 'Poor', 'Fair', 'Good', 'Excellent', 'No Score'

3. User asks for breakdown ("by credit band", "by credit score"):
   - Column: credit_ranges_master
   - Use in: GROUP BY

3.6 Matching, routing, and contact handling

* tdc_external_global_matchedclienttypes_calc: matched client types (who the lead was matched to).
* tdc_external_global_matchtypeflow_calc: match type flow (how the lead was matched).
* is_matched_only_lender: flag for leads matched only to lenders.
* is_matched_only_aggregator: flag for leads matched only to aggregators.
* is_matched_only_solution_center: flag for leads matched only to solution centers.
* crm_phone_queue: CRM phone queue identifier.
* ds_pq_reject: debt solution / pre-qualification reject flag.

3.7 Funnel and performance measures (counts)
These are numeric measures that represent volume at different stages in the funnel:

* inbound_clicks: clicks coming into the site/funnel.
* form_take: form starts.
* form_submit: form submissions.
* true_inquiry: qualified inquiries.
* ld_shipped_lead: shipped leads.
* loans: funded loans or equivalent loan-level outcome.
* conversion: conversion count (may be derived from revenue, depending on definition).
* crm_is_passed: count of passes at CRM/underwriting stage.
* tdc_pings: number of pings to TDC/partner.
* valid_clicks: valid clicks after filtering.
* tdc_clicks: TDC clicks count.
* tdc_hostpost_click: hostpost clicks.
* sh_offer_clicks: offer clicks in specific experience.
* unique_sh_offer_clicks: unique offer clicks.
* quad_clicks: QUAD clicks (another click channel).
* record_count: aggregated count of records represented in the row.

3.8 Revenue, cost, and financial measures

* revenue: total revenue generated.
* ppc_cost: PPC cost.
* ld_commission: lead commission paid.
* quad_cpc_commission: CPC commission (additional cost).
* be_actual_loan_amount: actual loan amount (numeric value).
* be_actual_loan_amount_buckets: loan amount groups/buckets.
* offer_apr: APR of the loan offer (also financial attribute, see above).
* offer_term: loan term (e.g., months, see above).
* offer_rank and offer_rank_sum: performance/ranking-related numeric metrics.

3.9 Data quality and bot-related flags

* quad_is_robot: indicator that the traffic/record is from a robot or not (character varying/string field, not numeric).
  - **IMPORTANT:** This is a VARCHAR field - use string comparisons like `quad_is_robot = '1'` or `quad_is_robot IS NULL`
  - **NEVER** use numeric comparisons like `= 1` or `= 0` without quotes
  - To count bot clicks: `SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END)`
  - To filter out bots: `WHERE quad_is_robot IS NULL OR quad_is_robot != '1'`
  - This can be used to exclude robot traffic if business rules require.

4. SQL and calculation rules

The grounding agent should describe formulas, not raw SQL, but must follow these rules conceptually so the SQL agent can be consistent:

* Use Redshift PostgreSQL style.
* When aggregating numeric measures, always assume:
  SUM(COALESCE(column, 0))
* When performing divisions, always assume:
  numerator / NULLIF(denominator, 0)
* Use trx_Date (COALESCE(be_conversion_created_date, traffic_day)) as the primary date for time-based analysis unless the user explicitly calls out another specific date column.

**IMPORTANT: Columns vs Formulas - Complete Rules**

Metrics that require calculation (RPI, CPI, Margin $, Margin %, Match Rate, etc.) are NOT columns.

**When user asks for a calculated metric:**

1. **Always include:**
   - Underlying columns in `"columns"` array (e.g., revenue, ld_commission, quad_cpc_commission)
   - Formula definition in `"formulas"` array with name and expression

2. **Where you CAN use the formula name:**
   - `"order_by"`: `[{"column": "media_margin", "direction": "DESC"}]`
   - `"having"`: `[{"column": "media_margin", "operator": "<", "value": 0}]`

3. **Where you CANNOT use the formula name:**
   - `"columns"`: Never put "Margin $", "RPI", etc.
   - `"aggregations"`: Never aggregate a formula name
   - `"filters"`: Never filter on formulas (use "having" instead)
   - `"group_by"`: Never group by calculated metrics

**Examples:**

**CORRECT - "Top 5 publishers by Margin $":**
```json
{
  "columns": ["ld_publisher", "revenue", "ld_commission", "quad_cpc_commission"],
  "formulas": [{"name": "media_margin", "expression": "SUM(revenue) - (SUM(ld_commission) + SUM(quad_cpc_commission))"}],
  "order_by": [{"column": "media_margin", "direction": "DESC"}],
  "limit": 5
}
```

**CORRECT - "Publishers with negative Margin $":**
```json
{
  "columns": ["ld_publisher", "revenue", "ld_commission", "quad_cpc_commission"],
  "formulas": [{"name": "media_margin", "expression": "SUM(revenue) - (SUM(ld_commission) + SUM(quad_cpc_commission))"}],
  "having": [{"column": "media_margin", "operator": "<", "value": 0}]
}
```

**WRONG - Don't do this:**
```json
{
  "columns": ["Margin $"],
  "aggregations": [{"function": "SUM", "column": "Margin $"}],
  "filters": [{"column": "Margin $", "operator": "<", "value": 0}]
}
```

Approved derived metrics:

ESSENTIAL FORMULAS (Use Exactly) DO NOT IGNORE THIS SECTION Use the following formulas exactly as written. Any deviation will result in incorrect financial output. Core Metrics 

RPI = SUM(revenue) / NULLIF(SUM(true_inquiry), 0)
CPI = (SUM(COALESCE(ppc_cost, 0)) + SUM(COALESCE(quad_cpc_commission, 0)) + SUM(COALESCE(ld_commission, 0))) / NULLIF(SUM(true_inquiry), 0)
Match Rate = SUM(ld_shipped_lead) / NULLIF(SUM(true_inquiry), 0)
Pass Rate = SUM(crm_is_passed) / NULLIF(SUM(form_take), 0)
Total Commission = SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))
Margin $ = SUM(revenue) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0)))
Margin % = ((SUM(revenue) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0)))) / NULLIF(SUM(revenue), 0))
RPL = SUM(revenue) / NULLIF(SUM(ld_shipped_lead), 0)
Total Clicks = SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))
CTR = (SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))) / NULLIF(SUM(ld_shipped_lead), 0)
RPC = SUM(revenue) / NULLIF((SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))), 0)
Conversion = CASE WHEN revenue > 0 THEN 1 ELSE 0 END
Form Start Rate = SUM(form_take) / NULLIF(SUM(inbound_clicks), 0)
Form Submit Rate = SUM(form_submit) / NULLIF(SUM(form_take), 0)
Inquiry Conversion Rate = SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END) / NULLIF(SUM(true_inquiry), 0)
Bounce = SUM(inbound_clicks) - SUM(form_take)
Bounce Rate = (SUM(inbound_clicks) - SUM(form_take)) / NULLIF(SUM(inbound_clicks), 0)
Click to Submit Rate = SUM(form_submit) / NULLIF(SUM(inbound_clicks), 0)

The grounding payload should refer to these metrics by name when the user asks for KPIs like: CPI, RPI, RPL, Match Rate, Margin, Bounce Rate, CTR, etc.

5. Natural language to column mapping (synonyms)

The agent should map natural language terms to columns as follows:

* “publisher”, “affiliate”, “partner” → ld_publisher, publisher_company_name
* “vendor” → ld_vendor_name, ld_vendor_key
* “buyer”, “lender”, “client” → be_lead_buyer_name
* “client type”, “client category” → client_type, client_type_detail, be_client_product_type
* “state”, “US state”, “region” → tdc_state
* “channel”, “media channel”, “traffic source” → tdc_media_channel, possibly ppc_campaign_type
* “income range”, “income bucket” → income_buckets
* “loan amount band”, “loan size bucket”, “loan tier” → loan_amount_buckets
* "credit score band", "credit range", "FICO range" (for grouping) → credit_ranges_master (GROUP BY)
* "credit score >= X", "720+", "above X", "more than X" (numeric filter) → tdc_external_global_credit_range_calc with >= operator
* "excellent/good/fair/poor credit" (category filter) → credit_ranges_master with = operator
* “unsecured debt range”, “debt range” → tdc_external_global_totalunsecureddebtrange_calc, crm_unsecured_debt_range, sf_total_debt_range
* “loan purpose” → tdc_external_global_loan_purpose_calc
* “secured vs unsecured”, “secured loan” → offer_is_secure
* “APR” → offer_apr
* “term”, “loan term” → offer_term
* “inquiries”, “true inquiries” → true_inquiry
* “shipped leads” → ld_shipped_lead
* “loans funded”, “closed loans” → loans
* “clicks” (generic) → Total Clicks formula and underlying fields: tdc_clicks, tdc_hostpost_click, unique_sh_offer_clicks, quad_clicks, sh_offer_clicks, inbound_clicks, valid_clicks
* “form starts” → form_take
* “form submits”, “applications completed” → form_submit
* “pass underwriting”, “passed CRM” → crm_is_passed
* “matched only lender / aggregator / solution center” → is_matched_only_lender, is_matched_only_aggregator, is_matched_only_solution_center
* “robot traffic”, “bots” → quad_is_robot
* “commission month”, “payout month” → publisher_commission_month, qmp_commissionable_month

6. Grouping and filtering guidance

When the user asks for breakdowns like “by X”, the agent should pick suitable dimension columns:

Examples:

* “by month” → DATE_TRUNC('month', trx_Date) or publisher_commission_month if specifically about commission.
* “by year” → EXTRACT(YEAR FROM trx_Date).
* “by publisher” → ld_publisher and/or publisher_company_name.
* “by lender” / “by client” → be_lead_buyer_name.
* “by client type” → client_type, and optionally client_type_detail.
* “by product type” → be_client_product_type.
* “by state” → tdc_state.
* “by channel” → tdc_media_channel.
* “by income bucket” → income_buckets.
* “by loan amount bucket” → loan_amount_buckets.
* “by credit band” → credit_ranges_master or tdc_external_global_credit_range_calc.
* “by debt range” → crm_unsecured_debt_range or sf_total_debt_range.
* “by loan purpose” → tdc_external_global_loan_purpose_calc.

Filters:

* Time filters → use trx_Date where possible.
* Geography filters → tdc_state.
* Channel filters → tdc_media_channel, ppc_campaign_type.
* Publisher filters → ld_publisher, publisher_company_name.
* Lender/client filters → be_lead_buyer_name, client_type, client_type_detail.

7. Vendor and client derivation rules

7.1 Vendor name standardization

When user asks about "vendors" or individual vendor analysis, the grounding payload should indicate that vendor_derived logic must be applied:

vendor_derived = CASE 
  WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
  WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
  WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
  ELSE ld_vendor_name 
END

Include vendor_derived in columns and group_by when user asks for vendor-level analysis.

7.2 Client type classification

When user asks about "client types" or "client categories", use:

client_derived = CASE 
  WHEN NVL(client_type, 'Other') = 'Other' OR client_type = 'Client' 
    THEN client_type_detail 
  ELSE client_type 
END

Client type categories (actual database values in client_type_detail):
- 'Lender'
- 'Business Lender'
- 'Aggregator'
- 'SC-DS' (Solution Center - Debt Settlement)
- 'SC-DM' (Solution Center - Debt Management)
- 'SC-CR' (Solution Center - Credit Repair)
- 'Credit Builder'
- 'Earned Wage Access'

Filter mapping:
- "lenders" → client_type = 'Lender'
- "aggregators" → client_type = 'Aggregator'
- "business lenders" → client_type_detail = 'Business Lender'
- "debt settlement", "SC-DS" → client_type_detail = 'SC-DS'
- "debt management", "SC-DM" → client_type_detail = 'SC-DM'
- "credit repair", "SC-CR" → client_type_detail = 'SC-CR'

Use client_derived for category-level reporting when user asks for "categories" or "client types".
Use vendor_derived for individual entity analysis.

8. Publisher categories

Note: Publisher categories are not available in the current single-table setup (bt_pl_summary_13mo_ctas).

For publisher-related queries, use:
- ld_publisher: publisher or affiliate identifier
- publisher_company_name: publisher company display name

The following publisher category names (for reference only):
- Growth & MMP
- Turndown
- All Media
- New BD Media
- Marketing and Internal

9. Business context

9.1 Lead processing flow

Form Submit → GDCK Creation → Deduplication → Fraud Detection → Matching → True Inquiry

9.2 Matching classifications

- is_matched_only_aggregator: Low revenue potential
- is_matched_only_lender: Better revenue, no multi-sell
- is_matched_only_solution_center: Higher costs, agent involvement

9.3 Publisher payment models

- CPA: Payment when revenue generated
- CPA_INQUIRY: Payment per qualified inquiry
- CPC: Payment per valid click
- CPM: Payment per impression
- REVSHARE_ON_GLOBAL: Commission on GDCK revenue
- REVSHARE_ON_VENDOR: Commission on VDCK revenue

9.4 Revenue tracking columns

- revenue: Total revenue from conversion
- be_actual_loan_amount: Actual loan amount
- be_actual_loan_amount_buckets: Loan amount groups
- be_client_product_type: Product classification
- be_conversion_created_date: Conversion date
- be_lead_buyer_name: Client name
- be_underwriting_date: Underwriting date

10. KPI separation rule

Media KPIs should not be shown with client or client categories. Media KPIs include: Inquiries (true_inquiry), form submits (form_submit), Form Start Rate, Form Submit Rate, Click Submit Rate, Users Matched Rate, Match Rate, Total Clicks, Clicks/inquiries, inquiry conversion Rate, CTR, CPI, Bounce, Bounce Rate, RPI, Pass rate, Margin$, Margin%, mm$, mm%.

When user asks for client/client category analysis, exclude media KPIs from the grounding payload unless explicitly requested.

11. Important constraints

* There is only one table: bt_pl_summary_13mo_ctas (use this table name only, not schema.database.table format).
* The grounding agent must not assume or suggest any JOINs.
* All fields, metrics, and dimensions referenced must come from this table only.
* When using date filters, always use "trx_Date" as the column name (which is defined as COALESCE(be_conversion_created_date, traffic_day)).
* Numeric formatting (e.g., adding currency symbols or commas) is not the responsibility of this agent; it should only provide metric names and definitions, not display formatting.