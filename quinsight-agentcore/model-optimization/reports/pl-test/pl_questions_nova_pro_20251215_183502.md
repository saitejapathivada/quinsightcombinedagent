# Personal Loan (PL) Questions Test Report

**Priority:** nova_pro
**Test Date:** 2025-12-15 18:35:02
**Total Questions:** 69

## Model Configuration

- **supervisor**: `us.amazon.nova-pro-v1:0`
- **metadata**: `us.amazon.nova-pro-v1:0`
- **sql_generation**: `us.amazon.nova-pro-v1:0`
- **sql_authorization**: `us.amazon.nova-pro-v1:0`
- **visualization**: `us.amazon.nova-pro-v1:0`

## Summary Statistics

- **Success Rate:** 24/69 (34.8%)
- **Average Duration:** 125.793s
- **Min Duration:** 4.069s
- **Max Duration:** 112.852s
- **CloudWatch Timings Extracted:** 0/69

## Results by Category

### CPI, Conversion, and Cost Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What is the CPI for Turndown for 2024 and 2025? | ✗ | 0.204s | 0.204s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Get form submit-rates for turndown/marketing for a given yea... | ✗ | 0.174s | 0.174s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | Show whether conversions explain a revenue drop for a given ... | ✗ | 0.189s | 0.189s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Client-Level Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which lenders generated the most revenue for specific publis... | ✗ | 0.161s | 0.161s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | For selected lenders, show revenue breakdown by loan purpose... | ✗ | 0.183s | 0.183s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | For selected lenders, break down revenue by publisher. | ✗ | 0.177s | 0.177s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | What client types are available? | ✗ | 0.196s | 0.196s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 5 | What are the different client groupings used? | ✗ | 0.178s | 0.178s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Data Dictionary / Metadata Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What dimensions are available in this data source? | ✗ | 0.178s | 0.178s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | What measures exist in this data source? | ✗ | 0.215s | 0.215s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | What is the database start date and end date? | ✗ | 0.171s | 0.171s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Filtering / Data Logic Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Don't apply true inquiry filters when calculating certain me... | ✗ | 0.216s | 0.216s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Why were certain publishers grouped together? | ✗ | 0.180s | 0.180s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | What logic was used to group specific publisher accounts? | ✗ | 0.195s | 0.195s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Why is the RPI or revenue inconsistent between two similar q... | ✗ | 0.189s | 0.189s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Inquiry / Click / Lead Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | How many true inquiries were recorded on a specific date? | ✓ | 4.888s | 4.888s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | What publisher generated the truest inquiries on a specific ... | ✓ | 7.453s | 7.453s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | How many clicks were recorded on a specific date? | ✗ | 68.796s | 68.796s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Which client generated the most clicks on a specific date? | ✓ | 6.981s | 6.981s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 5 | Which lender client generated the most clicks in a given mon... | ✗ | 70.595s | 70.595s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 6 | What was their click-through rate (CTR)? | ✓ | 91.175s | 91.175s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |
| 7 | Did these clients have higher CTR in the prior month? | ✓ | 105.372s | 105.372s* | 0.000s | 0.000s | 0.000s | 0.000s | 62 | ✓ |
| 8 | What publishers contributed the most to the CTR increase? | ✗ | 69.431s | 69.431s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 9 | Show inquiries month-over-month for a specific publisher (e.... | ✓ | 24.487s | 24.487s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 10 | Has any publisher stopped producing shipped leads this month... | ✓ | 57.161s | 57.161s* | 0.000s | 0.000s | 0.000s | 0.000s | 375 | ✓ |
| 11 | Compare shipped leads between two months. | ✗ | 68.490s | 68.490s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 12 | What client had the most shipped leads in a month? | ✓ | 27.798s | 27.798s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 13 | Which client had the largest percentage increase in shipped ... | ✓ | 15.796s | 15.796s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Loan Purpose Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What are the most profitable loan purposes for the last 6 mo... | ✗ | 6072.399s | 6072.399s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | For the first three months of 2025, what loan purposes were ... | ✗ | 0.311s | 0.311s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | For "Medical/Dental" loan purpose, what are the top 10 clien... | ✗ | 0.180s | 0.180s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Who are the top publishers for the "Medical/Dental" loan pur... | ✗ | 0.176s | 0.176s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Profitability / Margin Analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which states are most profitable (highest margin dollars) fo... | ✗ | 0.181s | 0.181s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Why do some states have unusually high margin per inquiry? | ✗ | 0.190s | 0.190s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | Show margin metrics (margin $, margin %, RPI, RPL) for publi... | ✗ | 0.201s | 0.201s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Publisher Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show top 10 publishers by revenue for a given month (e.g., M... | ✓ | 7.227s | 7.227s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Show top 10 publishers by commission for a specific month. | ✓ | 5.405s | 5.405s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | Show top 10 publishers by media cost for a month. | ✗ | 70.404s | 70.404s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Group publisher sub-accounts into top-level publishers, then... | ✓ | 112.852s | 112.852s* | 0.000s | 0.000s | 0.000s | 0.000s | 10 | ✓ |
| 5 | Why is revenue inconsistent across publisher accounts? | ✗ | 304.407s | 304.407s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 6 | Why is the RPI different across sub-accounts (e.g., Credible... | ✗ | 303.342s | 303.342s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 7 | Show inquiries, revenue, and RPI by sub-account for a given ... | ✗ | 68.422s | 68.422s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 8 | Break down revenue for a publisher by different client categ... | ✓ | 5.078s | 5.078s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 9 | What are the top 5 publishers under each category by revenue... | ✓ | 5.064s | 5.064s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 10 | Show injuries (inquiries), revenue, cost, RPI, margin $, mar... | ✓ | 77.366s | 77.366s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 11 | Show the affiliate key when publisher name is missing. | ✗ | 303.028s | 303.028s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 12 | Do you find duplicate classification in publisher metadata? | ✓ | 4.069s | 4.069s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 13 | How many metadata records exist for a given publisher? | ✗ | 74.244s | 74.244s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 14 | Which publishers generated at least $100K margin in April 20... | ✗ | 69.351s | 69.351s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Revenue Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-over-month revenue for all data. | ✗ | 80.230s | 80.230s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Show month-over-month revenue for the last 13 months. | ✓ | 53.373s | 53.373s* | 0.000s | 0.000s | 0.000s | 0.000s | 13 | ✓ |
| 3 | What is the revenue for Turndown for 2024 (month wise)? | ✗ | 69.510s | 69.510s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | What is the revenue for Turndown publisher category for 2024... | ✓ | 26.872s | 26.872s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 5 | Show revenue month wise for all publisher categories for 202... | ✗ | 68.925s | 68.925s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 6 | Show revenue month wise breakdown for all publisher categori... | ✗ | 68.111s | 68.111s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 7 | For Apr '25, show inquiries, revenue, and RPI for top 10 pub... | ✓ | 52.388s | 52.388s* | 0.000s | 0.000s | 0.000s | 0.000s | 10 | ✓ |
| 8 | Show revenue for Credible publishers in April 2025. | ✓ | 45.922s | 45.922s* | 0.000s | 0.000s | 0.000s | 0.000s | 4 | ✓ |
| 9 | Get revenue for Turndown for May 2024. | ✓ | 29.355s | 29.355s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |
| 10 | Revenue for 23 June 2025. | ✓ | 25.369s | 25.369s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |
| 11 | Revenue for June 2023. | ✓ | 27.003s | 27.003s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |
| 12 | Revenue for October 2024 from Credible. | ✓ | 26.111s | 26.111s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |

### State / Geography Analytics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show revenue by state for a specific month (e.g., June, Apri... | ✗ | 0.166s | 0.166s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | What are the most profitable states for debt consolidation l... | ✗ | 0.164s | 0.164s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | What are the most profitable geographic states for the last ... | ✗ | 0.178s | 0.178s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Show top 10 states by revenue for a specific month. | ✗ | 0.168s | 0.168s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 5 | For Q2 2025, which states were the most profitable? | ✗ | 0.179s | 0.179s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 6 | For Q2 2025, which states were the least profitable? | ✗ | 0.216s | 0.216s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 7 | Which states have the lowest margin percentage? | ✗ | 0.173s | 0.173s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 8 | Show revenue breakdown by client for a specific state (e.g.,... | ✗ | 0.188s | 0.188s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

## Detailed Results

### CPI, Conversion, and Cost Metrics

#### 1. What is the CPI for Turndown for 2024 and 2025?

- **Status:** Failed
- **Error:** HTTP 401

#### 2. Get form submit-rates for turndown/marketing for a given year.

- **Status:** Failed
- **Error:** HTTP 401

#### 3. Show whether conversions explain a revenue drop for a given month.

- **Status:** Failed
- **Error:** HTTP 401

### Client-Level Performance

#### 1. Which lenders generated the most revenue for specific publishers?

- **Status:** Failed
- **Error:** HTTP 401

#### 2. For selected lenders, show revenue breakdown by loan purpose.

- **Status:** Failed
- **Error:** HTTP 401

#### 3. For selected lenders, break down revenue by publisher.

- **Status:** Failed
- **Error:** HTTP 401

#### 4. What client types are available?

- **Status:** Failed
- **Error:** HTTP 401

#### 5. What are the different client groupings used?

- **Status:** Failed
- **Error:** HTTP 401

### Data Dictionary / Metadata Questions

#### 1. What dimensions are available in this data source?

- **Status:** Failed
- **Error:** HTTP 401

#### 2. What measures exist in this data source?

- **Status:** Failed
- **Error:** HTTP 401

#### 3. What is the database start date and end date?

- **Status:** Failed
- **Error:** HTTP 401

### Filtering / Data Logic Questions

#### 1. Don't apply true inquiry filters when calculating certain metrics.

- **Status:** Failed
- **Error:** HTTP 401

#### 2. Why were certain publishers grouped together?

- **Status:** Failed
- **Error:** HTTP 401

#### 3. What logic was used to group specific publisher accounts?

- **Status:** Failed
- **Error:** HTTP 401

#### 4. Why is the RPI or revenue inconsistent between two similar queries?

- **Status:** Failed
- **Error:** HTTP 401

### Inquiry / Click / Lead Metrics

#### 1. How many true inquiries were recorded on a specific date?

- **Status:** Success
- **Duration:** 4.888s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 827 bytes

#### 2. What publisher generated the truest inquiries on a specific date?

- **Status:** Success
- **Duration:** 7.453s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1366 bytes

#### 3. How many clicks were recorded on a specific date?

- **Status:** Failed
- **Error:** No data received

#### 4. Which client generated the most clicks on a specific date?

- **Status:** Success
- **Duration:** 6.981s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1305 bytes

#### 5. Which lender client generated the most clicks in a given month?

- **Status:** Failed
- **Error:** No data received

#### 6. What was their click-through rate (CTR)?

- **Status:** Success
- **Duration:** 91.175s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2423 bytes

#### 7. Did these clients have higher CTR in the prior month?

- **Status:** Success
- **Duration:** 105.372s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 62
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3998 bytes

#### 8. What publishers contributed the most to the CTR increase?

- **Status:** Failed
- **Error:** No data received

#### 9. Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).

- **Status:** Success
- **Duration:** 24.487s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 514 bytes

#### 10. Has any publisher stopped producing shipped leads this month compared to earlier in the year?

- **Status:** Success
- **Duration:** 57.161s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 375
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 22321 bytes

#### 11. Compare shipped leads between two months.

- **Status:** Failed
- **Error:** No data received

#### 12. What client had the most shipped leads in a month?

- **Status:** Success
- **Duration:** 27.798s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 388 bytes

#### 13. Which client had the largest percentage increase in shipped leads month-to-month?

- **Status:** Success
- **Duration:** 15.796s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 3067 bytes

### Loan Purpose Insights

#### 1. What are the most profitable loan purposes for the last 6 months?

- **Status:** Failed
- **Error:** No data received

#### 2. For the first three months of 2025, what loan purposes were the most profitable?

- **Status:** Failed
- **Error:** HTTP 401

#### 3. For "Medical/Dental" loan purpose, what are the top 10 clients by revenue & shipped leads?

- **Status:** Failed
- **Error:** HTTP 401

#### 4. Who are the top publishers for the "Medical/Dental" loan purpose?

- **Status:** Failed
- **Error:** HTTP 401

### Profitability / Margin Analysis

#### 1. Which states are most profitable (highest margin dollars) for a given month?

- **Status:** Failed
- **Error:** HTTP 401

#### 2. Why do some states have unusually high margin per inquiry?

- **Status:** Failed
- **Error:** HTTP 401

#### 3. Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.

- **Status:** Failed
- **Error:** HTTP 401

### Publisher Performance

#### 1. Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).

- **Status:** Success
- **Duration:** 7.227s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1513 bytes

#### 2. Show top 10 publishers by commission for a specific month.

- **Status:** Success
- **Duration:** 5.405s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1216 bytes

#### 3. Show top 10 publishers by media cost for a month.

- **Status:** Failed
- **Error:** No data received

#### 4. Group publisher sub-accounts into top-level publishers, then show top 10.

- **Status:** Success
- **Duration:** 112.852s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5098 bytes

#### 5. Why is revenue inconsistent across publisher accounts?

- **Status:** Failed
- **Error:** No data received

#### 6. Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?

- **Status:** Failed
- **Error:** No data received

#### 7. Show inquiries, revenue, and RPI by sub-account for a given publisher.

- **Status:** Failed
- **Error:** No data received

#### 8. Break down revenue for a publisher by different client categories.

- **Status:** Success
- **Duration:** 5.078s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 889 bytes

#### 9. What are the top 5 publishers under each category by revenue?

- **Status:** Success
- **Duration:** 5.064s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1035 bytes

#### 10. Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.

- **Status:** Success
- **Duration:** 77.366s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1007 bytes

#### 11. Show the affiliate key when publisher name is missing.

- **Status:** Failed
- **Error:** No data received

#### 12. Do you find duplicate classification in publisher metadata?

- **Status:** Success
- **Duration:** 4.069s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 685 bytes

#### 13. How many metadata records exist for a given publisher?

- **Status:** Failed
- **Error:** No data received

#### 14. Which publishers generated at least $100K margin in April 2025?

- **Status:** Failed
- **Error:** No data received

### Revenue Insights

#### 1. Show month-over-month revenue for all data.

- **Status:** Failed
- **Error:** No data received

#### 2. Show month-over-month revenue for the last 13 months.

- **Status:** Success
- **Duration:** 53.373s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 13
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1696 bytes

#### 3. What is the revenue for Turndown for 2024 (month wise)?

- **Status:** Failed
- **Error:** No data received

#### 4. What is the revenue for Turndown publisher category for 2024 month wise?

- **Status:** Success
- **Duration:** 26.872s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 554 bytes

#### 5. Show revenue month wise for all publisher categories for 2024.

- **Status:** Failed
- **Error:** No data received

#### 6. Show revenue month wise breakdown for all publisher categories for the entire dataset.

- **Status:** Failed
- **Error:** No data received

#### 7. For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.

- **Status:** Success
- **Duration:** 52.388s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2662 bytes

#### 8. Show revenue for Credible publishers in April 2025.

- **Status:** Success
- **Duration:** 45.922s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 4
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3460 bytes

#### 9. Get revenue for Turndown for May 2024.

- **Status:** Success
- **Duration:** 29.355s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2242 bytes

#### 10. Revenue for 23 June 2025.

- **Status:** Success
- **Duration:** 25.369s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2081 bytes

#### 11. Revenue for June 2023.

- **Status:** Success
- **Duration:** 27.003s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2197 bytes

#### 12. Revenue for October 2024 from Credible.

- **Status:** Success
- **Duration:** 26.111s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2114 bytes

### State / Geography Analytics

#### 1. Show revenue by state for a specific month (e.g., June, April).

- **Status:** Failed
- **Error:** HTTP 401

#### 2. What are the most profitable states for debt consolidation loans?

- **Status:** Failed
- **Error:** HTTP 401

#### 3. What are the most profitable geographic states for the last 6 months?

- **Status:** Failed
- **Error:** HTTP 401

#### 4. Show top 10 states by revenue for a specific month.

- **Status:** Failed
- **Error:** HTTP 401

#### 5. For Q2 2025, which states were the most profitable?

- **Status:** Failed
- **Error:** HTTP 401

#### 6. For Q2 2025, which states were the least profitable?

- **Status:** Failed
- **Error:** HTTP 401

#### 7. Which states have the lowest margin percentage?

- **Status:** Failed
- **Error:** HTTP 401

#### 8. Show revenue breakdown by client for a specific state (e.g., MS).

- **Status:** Failed
- **Error:** HTTP 401

