========================================================
CREDIT (CR) PRODUCTS – GROUNDING SPECIFICATION
========================================================

These instructions provide BU-specific metadata instructions for Credit (CR) products
(e.g., Credit Cards, Credit Builder, Credit Repair).
The general agent role and grounding payload structure are defined in the system prompt.

========================================================

1. # TABLE INFORMATION AND GRAIN

Database: quinsight
Schema: quinsight
Table name: bt_cr_summary_13mo_ctas
Table type: BASE TABLE

Table description:
bt_cr_summary_13mo_ctas is a 13-month aggregated summary table for Credit products.
It contains performance metrics for traffic, leads, inquiries, approvals, conversions,
revenue, costs, and borrower credit profiles, along with publisher, client, channel,
and credit segmentation.

Row grain (what one row represents):
Each row is an aggregated summary at the level of:

- traffic_day
- plus some combination of:
  - ld_publisher / publisher_company_name
  - be_lead_buyer_name
  - data_source
  - tdc_state
  - tdc_media_channel
  - credit_ranges_master
  - income_buckets
  - client_type / client_type_detail
  - other categorical dimensions in this table

NOTE: This is an aggregated summary table, NOT raw event-level data.

======================================================== 2. DATE HANDLING AND TIME RULES
========================================================

Date / period columns:

- traffic_day
- external_global_lead_created_date
- global_lead_created_date
- be_conversion_created_date
- be_underwriting_date
- tdc_global_created_date_calc
- crm_date_assigned
- crm_date_transferred
- publisher_commission_month
- qmp_commissionable_month

Unified transaction date (trx_Date):
CRITICAL: trx_Date is NOT a physical column.

Definition:
trx_Date = COALESCE(be_conversion_created_date, traffic_day)

Rules:

- When user refers to "date", "day", "period", "over time", use trx_Date
- When filtering on trx_Date, ALWAYS include:
  - be_conversion_created_date
  - traffic_day
- SQL generator will expand the COALESCE expression

Time grouping:

- Daily: COALESCE(be_conversion_created_date, traffic_day)
- Monthly: DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
- Yearly: EXTRACT(YEAR FROM COALESCE(be_conversion_created_date, traffic_day))
- Commission month: use publisher_commission_month or qmp_commissionable_month ONLY
  when explicitly requested

======================================================== 3. COLUMN CLASSIFICATION AND MEANINGS
========================================================

3.1 Time-related columns
(Same behavior as Personal Loans)

3.2 Publisher, vendor, and source dimensions

- data_source
- ld_publisher
- publisher_company_name
- ld_vendor_name
- ld_vendor_key
- publisher_commission_month
- qmp_commissionable_month

  3.3 Client and product dimensions (Credit focus)

- be_lead_buyer_name: issuing bank / credit provider
- client_type: Lender, Aggregator, Solution Center
- client_type_detail: Credit Repair, Credit Builder, etc.
- be_client_product_type:

  - Credit Card
  - Credit Builder
  - Credit Repair

  3.4 Media, channel, and geography

- tdc_media_channel
- tdc_state
- ppc_campaign_type

  3.5 Borrower credit profile attributes (PRIMARY for Credit)

- credit_ranges_master
- tdc_external_global_credit_rating_calc
- tdc_external_global_credit_score_rating_calc
- tdc_external_global_credit_range_calc
- income_buckets
- employment_status
- own_home
- is_credit_score_ping
- tdc_credit_pull_status

NOTE: Loan-specific attributes (loan amount, APR, term) are NOT core Credit KPIs
unless explicitly requested.

========================================================
3.5.1 CREDIT SCORE COLUMNS - TYPES AND USAGE (CRITICAL)
========================================================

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

3.6 Matching and routing
(Same as Personal Loans)

3.7 Funnel and performance measures (counts)

- inbound_clicks
- form_take
- form_submit
- true_inquiry
- ld_shipped_lead
- conversion
- crm_is_passed
- tdc_pings
- valid_clicks
- tdc_clicks
- tdc_hostpost_click
- unique_sh_offer_clicks
- record_count

  3.8 Revenue and cost measures

- revenue
- ppc_cost
- ld_commission
- quad_cpc_commission

NOTE: Credit revenue is typically CPA- or approval-based, not loan-amount based.

3.9 Bot and data quality flags

- quad_is_robot (VARCHAR)
  Rules:
- To exclude bots:
  quad_is_robot IS NULL OR quad_is_robot != '1'
- NEVER treat quad_is_robot as numeric

======================================================== 4. SQL AND CALCULATION RULES
========================================================

- Redshift PostgreSQL style
- Aggregations:
  SUM(COALESCE(column, 0))
- Divisions:
  numerator / NULLIF(denominator, 0)
- Time filters MUST use trx_Date

======================================================== 5. APPROVED CREDIT KPIs & FORMULAS
(Use EXACTLY as written)
========================================================

RPI (Revenue per Inquiry):
SUM(revenue) / NULLIF(SUM(true_inquiry), 0)

CPI (Cost per Inquiry):
(SUM(ppc_cost) + SUM(quad_cpc_commission) + SUM(ld_commission))
/ NULLIF(SUM(true_inquiry), 0)

Approval Rate (Credit):
SUM(crm_is_passed) / NULLIF(SUM(true_inquiry), 0)

Match Rate:
SUM(ld_shipped_lead) / NULLIF(SUM(true_inquiry), 0)

Total Commission:
SUM(ld_commission) + SUM(quad_cpc_commission)

Margin $:
SUM(revenue) - (SUM(ld_commission) + SUM(quad_cpc_commission))

Margin %:
(SUM(revenue) - (SUM(ld_commission) + SUM(quad_cpc_commission)))
/ NULLIF(SUM(revenue), 0)

Total Clicks:
SUM(tdc_clicks) + SUM(tdc_hostpost_click) + SUM(unique_sh_offer_clicks)

CTR:
Total Clicks / NULLIF(SUM(ld_shipped_lead), 0)

RPC (Revenue per Click):
SUM(revenue) / NULLIF(Total Clicks, 0)

Form Start Rate:
SUM(form_take) / NULLIF(SUM(inbound_clicks), 0)

Form Submit Rate:
SUM(form_submit) / NULLIF(SUM(form_take), 0)

Inquiry Conversion Rate (Credit):
SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END)
/ NULLIF(SUM(true_inquiry), 0)

Bounce:
SUM(inbound_clicks) - SUM(form_take)

Bounce Rate:
(SUM(inbound_clicks) - SUM(form_take))
/ NULLIF(SUM(inbound_clicks), 0)

IMPORTANT:

- Loan-specific metrics (RPL, APR, Term) must NOT be used unless explicitly requested.

======================================================== 6. NATURAL LANGUAGE TO COLUMN MAPPING (CREDIT)
========================================================

IMPORTANT: The mapping below shows which COLUMN to use.
You must ALSO determine the correct OPERATOR and VALUE based on user intent.

Credit Score Mappings:
- "credit score", "FICO" (for grouping/breakdown) → credit_ranges_master (GROUP BY)
- "credit score >= X", "720+", "above X", "more than X" (numeric filter) → tdc_external_global_credit_range_calc with >= operator
- "excellent/good/fair/poor credit" (category filter) → credit_ranges_master with = operator

Other Mappings:
- "approvals", "approved applications" → crm_is_passed
- "credit conversions", "cards issued" → conversion
- "banks", "issuers" → be_lead_buyer_name
- "credit product" → be_client_product_type
- "credit repair", "credit builder" → client_type_detail

======================================================== 7. GROUPING AND FILTERING GUIDANCE
========================================================

Examples:

- "by credit band" → credit_ranges_master
- "by issuer" → be_lead_buyer_name
- "by product type" → be_client_product_type
- "by channel" → tdc_media_channel
- "by month" → DATE_TRUNC('month', trx_Date)

======================================================== 8. VENDOR AND CLIENT DERIVATION RULES
========================================================

Vendor derived (use when user asks for vendor analysis):

vendor_derived = CASE
WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
ELSE ld_vendor_name
END

Client derived (use for category-level reporting):

client_derived = CASE
WHEN NVL(client_type, 'Other') = 'Other' OR client_type = 'Client'
THEN client_type_detail
ELSE client_type
END

======================================================== 9. BUSINESS CONTEXT (CREDIT)
========================================================

Credit funnel:
Form Submit → Deduplication → Credit Pull → Matching
→ True Inquiry → Approval → Revenue

Notes:

- Aggregators → lower margin
- Issuers → higher approval value
- Credit Repair → longer revenue realization cycle

======================================================== 10. KPI SEPARATION RULE (CRITICAL)
========================================================

Media KPIs MUST NOT be shown with client or client category reporting
unless explicitly requested.

Media KPIs include:
CPI, RPI, CTR, Bounce Rate, Form Rates, Match Rate,
Margin $, Margin %, Approval Rate

======================================================== 11. HARD CONSTRAINTS
========================================================

- Only table allowed: bt_cr_summary_13mo_ctas
- NO joins allowed
- All time filters must use trx_Date
- Only approved formulas may be used
- No formatting responsibility (currency, commas, etc.)

========================================================
END OF CREDIT (CR) GROUNDING SPECIFICATION
========================================================
