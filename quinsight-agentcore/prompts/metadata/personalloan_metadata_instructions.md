Personal Loans Grounding Specification

These instructions provide BU-specific metadata instructions for the Personal Loans (PL).
The general agent role and grounding payload structure are defined in the system prompt.

1. Table information

**Primary Table:**
Database: dev
Schema: quinstreet_finance
Table name: quinstreet_financial_data_opt_v4
Table type: BASE TABLE

**Publisher Table (for joins):**
Database: dev
Schema: quinstreet_finance
Table name: quinstreet_publisher_data
Available columns: publisher_category, ld_publisher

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


2. Date handling and time rules

Date columns are detailed in Section 3.1 (Column Reference) below.

Unified transaction date (trx_Date):

* **CRITICAL:** trx_Date is NOT an actual column in the table - it is a calculated expression
* Define trx_Date as:
  COALESCE(be_conversion_created_date, traffic_day)
* When the user refers to generic "date", "day", "time period", "over time", the grounding payload should use "trx_Date" as the filter column name, but understand that the SQL generator will replace this with the full COALESCE expression

**Important Grounding Payload Rules for trx_Date:**

1. **Include ALL Required Columns**: When using date filters with trx_Date, you MUST include BOTH be_conversion_created_date AND traffic_day in the columns array (trx_Date is not a real column)
2. **Use trx_Date for Date Filters**: When filtering by date, use "trx_Date" as the logical column name in filters. The SQL agent will automatically expand this to COALESCE(be_conversion_created_date, traffic_day)

Time grouping guidance:

* Daily: use COALESCE(be_conversion_created_date, traffic_day)
* Monthly: use DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
* Yearly: use EXTRACT(YEAR FROM COALESCE(be_conversion_created_date, traffic_day))

3. Column Reference

**3.1 Primary Table: quinstreet_financial_data_opt_v4**

All columns in this table organized by category:

**Time/Dates:**
* traffic_day (date): traffic date
* external_global_lead_created_date (date): Call is an outcome of lead submitted, this date tells the lead created date
* global_lead_created_date (date): date on which lead was created
* be_conversion_created_date (date): Date on which lead converted
* be_underwriting_date (date): Loan underwriting date
* tdc_global_created_date_calc (date): global lead created date
* crm_date_assigned (date): date CRM record was assigned
* crm_date_transferred (date): date CRM record was transferred
* publisher_commission_month (varchar): commission/publisher month label
* qmp_commissionable_month (varchar): QMP commissionable month label

**Publisher/Vendor/Source:**
* data_source (varchar): Data got from this source
* ld_publisher (varchar): publisher or affiliate identifier
* ld_dwhs_app_publisher_affiliate_key (varchar): internal natural key to identify Publisher aka Publisher Key or Affiliate Key
* publisher_company_name (varchar): publisher company display name
* comm_publisher_type (varchar): Commission payout model
* ld_vendor_name (varchar): Client name captured in the lead, referred as Vendor, Vendor Name
* ld_vendor_key (bigint): Internal key for the Vendor

**Client/Lender/Product:**
* be_lead_buyer_name (varchar): used in calculated field
* client_type (varchar): high-level client type (e.g., Lender, Aggregator)
* client_type_detail (varchar): not much of use
* be_client_product_type (varchar): Debt type

**Media/Channel/Geography:**
* tdc_media_channel (varchar): Media channel
* tdc_state (varchar): Lead state
* ppc_campaign_type (varchar): PPC campaign type or category

**Borrower Profile/Risk/Loan Attributes:**
* income_buckets (varchar): Income buckets
* loan_amount_buckets (varchar): Loan amount buckets
* be_actual_loan_amount_buckets (varchar): Loan amount buckets
* be_actual_loan_amount (double): Actual loan amount
* credit_ranges_master (varchar): master credit range bucket
* is_credit_score_ping (varchar): did we ping TU to get the credit
* tdc_credit_pull_status (varchar): was credit pulled
* tdc_external_global_credit_rating_calc (varchar): Credit rating for call derived from original lead
* tdc_external_global_credit_score_rating_calc (varchar): another representation of credit score rating
* tdc_external_global_credit_range_calc (varchar): another credit range derivation
* tdc_external_global_totalunsecureddebtrange_calc (varchar): unsecured debt range for the call
* crm_unsecured_debt_range (varchar): Unsecured Debt range captured in AmOne also referred as CRM
* sf_total_debt_range (varchar): Salesforce or another system's total debt range
* employment_status (varchar): Employment Status
* own_home (varchar): Owns home
* offer_is_secure (varchar): Secured loan
* tdc_external_global_loan_purpose_calc (varchar): Loan purpose for call
* offer_apr (double): APR shown on offer page
* offer_term (bigint): Term of the offer shown
* offer_rank (bigint): Offer Rank
* offer_rank_sum (bigint): aggregated rank measure across offers

**Matching/Routing/Contact Handling:**
* tdc_external_global_matchedclienttypes_calc (varchar): Matched client type for call
* tdc_external_global_matchtypeflow_calc (varchar): Matched type flow for call
* is_matched_only_lender (boolean): Case when an inquiry is submitted only matched to client of type Lender
* is_matched_only_aggregator (boolean): Case when an inquiry is submitted only matched to client of type Aggregator
* is_matched_only_solution_center (boolean): Case when an inquiry is submitted only sent to solution center, that implies no web leads were created
* crm_phone_queue (varchar): CRM phone queue identifier
* ds_pq_reject (varchar): debt solution / pre-qualification reject flag

**Funnel Measures (Counts):**
* inbound_clicks (bigint): Consumer clicks
* form_take (bigint): deduped / scrubbed lead
* form_submit (bigint): Form submits -- user completed and submitted the lead form
* true_inquiry (bigint): an Inquiry with at least 1 match
* ld_shipped_lead (bigint): Lead was shipped to the client
* loans (bigint): Lead converted into a Loan
* conversion (bigint): lead converted
* crm_is_passed (integer): if the lead was sent to solution center / Amone / CRM
* tdc_pings (bigint): number of pings to TDC/partner
* valid_clicks (bigint): valid clicks after filtering
* tdc_clicks (bigint): Numbers of clicks for a lead
* tdc_hostpost_click (bigint): hostpost clicks
* sh_offer_clicks (bigint): number of offer clicks counted by Shurehits
* unique_sh_offer_clicks (bigint): unique offer clicks
* quad_clicks (bigint): number of clicks counted by Quad (adserver)
* record_count (bigint): aggregated count of records represented in the row

**Revenue/Cost/Financial Measures:**
* revenue (double): Revenue
* ppc_cost (double): SEM cost
* ld_commission (double): lead commission paid
* quad_cpc_commission (double): Commission paid out on quad click count

**Data Quality:**
* quad_is_robot (varchar): BOT click
  - **IMPORTANT:** This is a VARCHAR field - use string comparisons like `quad_is_robot = '1'` or `quad_is_robot IS NULL`
  - **NEVER** use numeric comparisons like `= 1` or `= 0` without quotes
  - To count bot clicks: `SUM(CASE WHEN quad_is_robot = '1' THEN 1 ELSE 0 END)`
  - To filter out bots: `WHERE quad_is_robot IS NULL OR quad_is_robot != '1'`
  - This can be used to exclude robot traffic if business rules require

**3.2 Publisher Table: quinstreet_publisher_data**

* ld_publisher (varchar): publisher identifier (join key to quinstreet_financial_data_opt_v4.ld_publisher) Identifies individual publishers
* publisher_category (varchar): publisher category classification, Defines the publisher type
  - Valid values: "Growth and MMP", "Turndown", "All Media", "New BD Media", "Marketing and Internal"
  - Use this column when user asks for publisher category or media type analysis
Note: Always use only the above names for the publishers category while generating the query. Even though the user gives you half name, consider full name of that category and use that in the query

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

Total Commission = SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))
Total Clicks = SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))
Total Leads = CASE WHEN ld_vendor_name = 'AmOne' THEN SUM(CASE WHEN ld_vendor_name = 'AmOne' THEN 1 ELSE 0 END) ELSE SUM(ld_shipped_lead) END
AmOne Leads = SUM(CASE WHEN ld_vendor_name = 'AmOne' THEN 1 ELSE 0 END)
Conversion = CASE WHEN revenue IS NOT NULL AND revenue > 0 THEN 1 ELSE 0 END

RPI = SUM(revenue) / NULLIF(SUM(true_inquiry), 0)
CPI = (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))) / NULLIF(SUM(true_inquiry), 0)
Match Rate = SUM(ld_shipped_lead) / NULLIF(SUM(true_inquiry), 0)
Pass Rate = SUM(crm_is_passed) / NULLIF(SUM(form_take), 0)
Margin $ = SUM(revenue) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0)))
Margin % = (SUM(revenue) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0)))) / NULLIF(SUM(revenue), 0)
Vendor Standarization = SUM(revenue) / NULLIF(CASE WHEN ld_vendor_name = 'AmOne' THEN SUM(CASE WHEN ld_vendor_name = 'AmOne' THEN 1 ELSE 0 END) ELSE SUM(ld_shipped_lead) END, 0)
RPL = SUM(revenue) / NULLIF(SUM(ld_shipped_lead), 0)
CTR = (SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))) / NULLIF(SUM(ld_shipped_lead), 0)
RPC = SUM(revenue) / NULLIF((SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))), 0)
RPFS = SUM(revenue) / NULLIF(SUM(form_submit), 0)
Form Start Rate = SUM(form_take) / NULLIF(SUM(inbound_clicks), 0)
Form Submit Rate = SUM(form_submit) / NULLIF(SUM(form_take), 0)
Users Matched Rate = SUM(true_inquiry) / NULLIF(SUM(form_submit), 0)
Inquiry Conversion Rate = SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END) / NULLIF(SUM(true_inquiry), 0)
Bounce = SUM(inbound_clicks) - SUM(form_take)
Bounce Rate = (SUM(inbound_clicks) - SUM(form_take)) / NULLIF(SUM(inbound_clicks), 0)
Click to Submit Rate = SUM(form_submit) / NULLIF(SUM(inbound_clicks), 0)
Click to Loan = SUM(loans) / NULLIF((SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))), 0)
Clicks to Shipped Lead Rate = (SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))) / NULLIF(SUM(ld_shipped_lead), 0)
Clicks to Inquiries = (SUM(COALESCE(tdc_clicks, 0)) + SUM(COALESCE(tdc_hostpost_click, 0)) + SUM(COALESCE(unique_sh_offer_clicks, 0))) / NULLIF(SUM(true_inquiry), 0)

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

6. Grouping and filtering guidance

When the user asks for breakdowns like “by X”, the agent should pick suitable dimension columns:

Examples:

* “by month” → DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) .
* “by year” → EXTRACT(YEAR FROM COALESCE(be_conversion_created_date, traffic_day)).
* “by publisher” → ld_publisher and/or publisher_company_name.
* “by lender” / “by client” → be_lead_buyer_name.
* “by client type” → client_type, and optionally client_type_detail.
* “by product type” → be_client_product_type.
* “by state” → tdc_state.
* “by channel” → tdc_media_channel.
* “by income bucket” → income_buckets.
* “by loan amount bucket” → loan_amount_buckets.
* “by credit band” → credit_ranges_master or tdc_external_global_credit_range_calc.
* "by debt range" → crm_unsecured_debt_range or sf_total_debt_range.
* "by loan purpose" → tdc_external_global_loan_purpose_calc.

Filters:
Apply column mappings from Section 5 (Natural language to column mapping) for all filter types.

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
- "Solution Center", "solution center" → client_type_detail LIKE 'SC-%'
Use client_derived for category-level reporting when user asks for "categories" or "client types".
Use vendor_derived for individual entity analysis.

8. Publisher categories and joins

**Publisher Table Join:**
When user asks for publisher_category or media type classification:
- Primary table: quinstreet_financial_data_opt_v4 (use table name only, not full path)
- Publisher table: quinstreet_publisher_data (use table name only, not full path)
- Join condition: `quinstreet_financial_data_opt_v4.ld_publisher = quinstreet_publisher_data.ld_publisher`
- Join type: LEFT (default)
**CRITICAL**: NEVER use INNER JOIN.

**Publisher Category Values (Exact Names Only):**
1. Growth and MMP
2. Turndown
3. All Media
4. New BD Media
5. Marketing and Internal

**Important:** If user provides partial or fuzzy category names (e.g., "growth", "turndown media"), normalize to the exact category name from the list above.

**When to use joins:**
- If question mentions "publisher category", "media type", or any of the category names above, include the publisher table in joins
- Use publisher_category column from quinstreet_publisher_data table
- Always join on ld_publisher field

**Grounding Payload Example for Publisher Category:**
```json
{
  "tables": ["quinstreet_financial_data_opt_v4", "quinstreet_publisher_data"],
  "joins": [
    {
      "type": "LEFT",
      "table1": "quinstreet_financial_data_opt_v4",
      "table2": "quinstreet_publisher_data",
      "condition": "quinstreet_financial_data_opt_v4.ld_publisher = quinstreet_publisher_data.ld_publisher"
    }
  ],
  "columns": ["ld_publisher", "publisher_category", "revenue", "true_inquiry"],
  "filters": [
    {
      "column": "publisher_category",
      "operator": "=",
      "value": "Growth & MMP"
    }
  ],
  "group_by": ["publisher_category"],
  "aggregations": [
    {"function": "SUM", "column": "revenue"},
    {"function": "SUM", "column": "true_inquiry"}
  ]
}
```

**Publisher-related queries without category:**
For basic publisher analysis (without category), use only the primary table:
- ld_publisher: publisher or affiliate identifier
- publisher_company_name: publisher company display name

No join needed unless publisher_category is specifically requested.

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

9.4 Revenue Tracking When user asks about revenue data, use these column names: 
- Revenue: Total revenue generated from lead conversion 
- be_actual_loan_amount_buckets**: Loan amounts grouped into reporting buckets 
- be_client_product_type**: Classification of the client product sold 
- be_conversion_created_date**: Date when conversion was recorded 
- be_lead_buyer_name**: Name of the client purchasing the lead 
- be_underwriting_date**: Date the loan was underwritten 
- be_actual_loan_amount**: Actual loan amount given to the consumer 

10. KPI separation rule

Media KPIs should not be shown with client or client categories. Media KPIs include: Inquiries (true_inquiry), form submits (form_submit), Form Start Rate, Form Submit Rate, Click Submit Rate, Users Matched Rate, Match Rate, Total Clicks, Clicks/inquiries, inquiry conversion Rate, CTR, CPI, Bounce, Bounce Rate, RPI, Pass rate, Margin$, Margin%, mm$, mm%.

When user asks for client/client category analysis, exclude media KPIs from the grounding payload unless explicitly requested.

11. Important constraints

* Use table names only, not full schema paths (e.g., "quinstreet_financial_data_opt_v4", not "quinsight.quinsight.quinstreet_financial_data_opt_v4")
* Only join with quinstreet_publisher_data for publisher_category queries (see Section 8 for join rules)
* This agent provides metric definitions only, not display formatting
