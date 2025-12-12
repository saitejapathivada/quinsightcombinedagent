# Personal Loan (PL) Questions Test Report

**Priority:** priority1
**Test Date:** 2025-12-12 15:09:17
**Total Questions:** 69

## Model Configuration

- **supervisor**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **metadata**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **sql_generation**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **sql_authorization**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **visualization**: `us.meta.llama4-scout-17b-instruct-v1:0`

## Summary Statistics

- **Success Rate:** 69/69 (100.0%)
- **Average Duration:** 1.084s
- **Min Duration:** 0.906s
- **Max Duration:** 1.589s
- **CloudWatch Timings Extracted:** 67/69

## Average Component Timings (ACTUAL from CloudWatch)

- **Total Time:** 0.310s
- **Metadata Time:** 0.308s (99.1%)
- **Query Execution Time:** 0.000s (0.0%)
- **Visualization Time:** 0.000s (0.0%)
- **Overhead:** 0.003s (0.9%)

## Results by Category

### CPI, Conversion, and Cost Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What is the CPI for Turndown for 2024 and 2025? | ✓ | 0.979s | 0.277s | 0.274s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | Get form submit-rates for turndown/marketing for a given yea... | ✓ | 1.037s | 0.277s | 0.274s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | Show whether conversions explain a revenue drop for a given ... | ✓ | 1.159s | 1.159s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Client-Level Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which lenders generated the most revenue for specific publis... | ✓ | 1.059s | 0.292s | 0.289s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | For selected lenders, show revenue breakdown by loan purpose... | ✓ | 1.059s | 0.292s | 0.289s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | For selected lenders, break down revenue by publisher. | ✓ | 1.034s | 0.298s | 0.295s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | What client types are available? | ✓ | 1.008s | 0.254s | 0.252s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 5 | What are the different client groupings used? | ✓ | 1.074s | 0.298s | 0.295s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Data Dictionary / Metadata Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What dimensions are available in this data source? | ✓ | 1.028s | 0.298s | 0.295s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | What measures exist in this data source? | ✓ | 0.987s | 0.287s | 0.284s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | What is the database start date and end date? | ✓ | 0.998s | 0.304s | 0.301s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Filtering / Data Logic Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Don't apply true inquiry filters when calculating certain me... | ✓ | 1.589s | 0.278s | 0.275s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | Why were certain publishers grouped together? | ✓ | 1.004s | 0.278s | 0.275s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | What logic was used to group specific publisher accounts? | ✓ | 1.141s | 0.378s | 0.375s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | Why is the RPI or revenue inconsistent between two similar q... | ✓ | 1.049s | 0.378s | 0.375s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Inquiry / Click / Lead Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | How many true inquiries were recorded on a specific date? | ✓ | 1.057s | 0.293s | 0.290s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | What publisher generated the truest inquiries on a specific ... | ✓ | 1.002s | 0.293s | 0.290s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | How many clicks were recorded on a specific date? | ✓ | 1.004s | 0.297s | 0.294s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | Which client generated the most clicks on a specific date? | ✓ | 0.973s | 0.288s | 0.286s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 5 | Which lender client generated the most clicks in a given mon... | ✓ | 1.090s | 0.296s | 0.294s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 6 | What was their click-through rate (CTR)? | ✓ | 0.983s | 0.301s | 0.299s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 7 | Did these clients have higher CTR in the prior month? | ✓ | 1.079s | 0.277s | 0.275s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 8 | What publishers contributed the most to the CTR increase? | ✓ | 1.144s | 0.277s | 0.275s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 9 | Show inquiries month-over-month for a specific publisher (e.... | ✓ | 1.240s | 0.294s | 0.291s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 10 | Has any publisher stopped producing shipped leads this month... | ✓ | 1.139s | 0.353s | 0.351s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 11 | Compare shipped leads between two months. | ✓ | 1.027s | 0.276s | 0.273s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 12 | What client had the most shipped leads in a month? | ✓ | 1.258s | 0.295s | 0.293s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 13 | Which client had the largest percentage increase in shipped ... | ✓ | 1.027s | 0.277s | 0.274s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Loan Purpose Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What are the most profitable loan purposes for the last 6 mo... | ✓ | 1.163s | 0.295s | 0.292s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | For the first three months of 2025, what loan purposes were ... | ✓ | 1.118s | 0.279s | 0.277s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | For "Medical/Dental" loan purpose, what are the top 10 clien... | ✓ | 1.135s | 0.370s | 0.368s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | Who are the top publishers for the "Medical/Dental" loan pur... | ✓ | 1.057s | 0.294s | 0.292s | 0.000s | 0.000s | 0.002s | 0 | ✗ |

### Profitability / Margin Analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which states are most profitable (highest margin dollars) fo... | ✓ | 0.931s | 0.324s | 0.322s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 2 | Why do some states have unusually high margin per inquiry? | ✓ | 0.999s | 0.253s | 0.250s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | Show margin metrics (margin $, margin %, RPI, RPL) for publi... | ✓ | 0.996s | 0.292s | 0.289s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Publisher Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show top 10 publishers by revenue for a given month (e.g., M... | ✓ | 1.173s | 0.310s | 0.307s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | Show top 10 publishers by commission for a specific month. | ✓ | 1.141s | 0.343s | 0.341s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | Show top 10 publishers by media cost for a month. | ✓ | 1.063s | 0.312s | 0.310s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | Group publisher sub-accounts into top-level publishers, then... | ✓ | 1.066s | 0.297s | 0.294s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 5 | Why is revenue inconsistent across publisher accounts? | ✓ | 1.110s | 0.393s | 0.390s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 6 | Why is the RPI different across sub-accounts (e.g., Credible... | ✓ | 1.103s | 0.291s | 0.288s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 7 | Show inquiries, revenue, and RPI by sub-account for a given ... | ✓ | 1.163s | 0.383s | 0.380s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 8 | Break down revenue for a publisher by different client categ... | ✓ | 1.146s | 0.355s | 0.352s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 9 | What are the top 5 publishers under each category by revenue... | ✓ | 1.141s | 0.286s | 0.282s | 0.000s | 0.000s | 0.004s | 0 | ✗ |
| 10 | Show injuries (inquiries), revenue, cost, RPI, margin $, mar... | ✓ | 1.007s | 0.308s | 0.304s | 0.000s | 0.000s | 0.004s | 0 | ✗ |
| 11 | Show the affiliate key when publisher name is missing. | ✓ | 1.081s | 0.340s | 0.337s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 12 | Do you find duplicate classification in publisher metadata? | ✓ | 1.064s | 0.340s | 0.338s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 13 | How many metadata records exist for a given publisher? | ✓ | 1.262s | 0.394s | 0.391s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 14 | Which publishers generated at least $100K margin in April 20... | ✓ | 0.990s | 0.301s | 0.298s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Revenue Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-over-month revenue for all data. | ✓ | 1.101s | 0.297s | 0.294s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | Show month-over-month revenue for the last 13 months. | ✓ | 1.306s | 0.384s | 0.382s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | What is the revenue for Turndown for 2024 (month wise)? | ✓ | 1.047s | 0.286s | 0.283s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | What is the revenue for Turndown publisher category for 2024... | ✓ | 1.199s | 0.277s | 0.275s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 5 | Show revenue month wise for all publisher categories for 202... | ✓ | 1.061s | 0.294s | 0.292s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 6 | Show revenue month wise breakdown for all publisher categori... | ✓ | 1.150s | 0.352s | 0.349s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 7 | For Apr '25, show inquiries, revenue, and RPI for top 10 pub... | ✓ | 1.112s | 0.289s | 0.287s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 8 | Show revenue for Credible publishers in April 2025. | ✓ | 1.089s | 0.308s | 0.306s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 9 | Get revenue for Turndown for May 2024. | ✓ | 0.998s | 0.289s | 0.287s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 10 | Revenue for 23 June 2025. | ✓ | 1.165s | 0.376s | 0.373s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 11 | Revenue for June 2023. | ✓ | 1.078s | 0.353s | 0.351s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 12 | Revenue for October 2024 from Credible. | ✓ | 1.088s | 0.288s | 0.285s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### State / Geography Analytics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show revenue by state for a specific month (e.g., June, Apri... | ✓ | 0.906s | 0.294s | 0.292s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 2 | What are the most profitable states for debt consolidation l... | ✓ | 1.088s | 0.317s | 0.314s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | What are the most profitable geographic states for the last ... | ✓ | 1.126s | 0.284s | 0.281s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | Show top 10 states by revenue for a specific month. | ✓ | 1.145s | 0.380s | 0.378s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 5 | For Q2 2025, which states were the most profitable? | ✓ | 0.980s | 0.380s | 0.378s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 6 | For Q2 2025, which states were the least profitable? | ✓ | 1.203s | 1.203s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 7 | Which states have the lowest margin percentage? | ✓ | 0.910s | 0.303s | 0.300s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 8 | Show revenue breakdown by client for a specific state (e.g.,... | ✓ | 0.913s | 0.284s | 0.282s | 0.000s | 0.000s | 0.002s | 0 | ✗ |

## Detailed Results

### CPI, Conversion, and Cost Metrics

#### 1. What is the CPI for Turndown for 2024 and 2025?

- **Status:** Success
- **Duration:** 0.979s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.274s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1189 bytes

#### 2. Get form submit-rates for turndown/marketing for a given year.

- **Status:** Success
- **Duration:** 1.037s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.274s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1204 bytes

#### 3. Show whether conversions explain a revenue drop for a given month.

- **Status:** Success
- **Duration:** 1.159s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1208 bytes

### Client-Level Performance

#### 1. Which lenders generated the most revenue for specific publishers?

- **Status:** Success
- **Duration:** 1.059s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.292s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1207 bytes

#### 2. For selected lenders, show revenue breakdown by loan purpose.

- **Status:** Success
- **Duration:** 1.059s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.292s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1203 bytes

#### 3. For selected lenders, break down revenue by publisher.

- **Status:** Success
- **Duration:** 1.034s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.298s
  - Metadata: 0.295s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1196 bytes

#### 4. What client types are available?

- **Status:** Success
- **Duration:** 1.008s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.254s
  - Metadata: 0.252s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1174 bytes

#### 5. What are the different client groupings used?

- **Status:** Success
- **Duration:** 1.074s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.298s
  - Metadata: 0.295s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1187 bytes

### Data Dictionary / Metadata Questions

#### 1. What dimensions are available in this data source?

- **Status:** Success
- **Duration:** 1.028s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.298s
  - Metadata: 0.295s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1192 bytes

#### 2. What measures exist in this data source?

- **Status:** Success
- **Duration:** 0.987s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.287s
  - Metadata: 0.284s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1182 bytes

#### 3. What is the database start date and end date?

- **Status:** Success
- **Duration:** 0.998s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.304s
  - Metadata: 0.301s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1187 bytes

### Filtering / Data Logic Questions

#### 1. Don't apply true inquiry filters when calculating certain metrics.

- **Status:** Success
- **Duration:** 1.589s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.278s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1208 bytes

#### 2. Why were certain publishers grouped together?

- **Status:** Success
- **Duration:** 1.004s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.278s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1187 bytes

#### 3. What logic was used to group specific publisher accounts?

- **Status:** Success
- **Duration:** 1.141s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.378s
  - Metadata: 0.375s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1199 bytes

#### 4. Why is the RPI or revenue inconsistent between two similar queries?

- **Status:** Success
- **Duration:** 1.049s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.378s
  - Metadata: 0.375s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1209 bytes

### Inquiry / Click / Lead Metrics

#### 1. How many true inquiries were recorded on a specific date?

- **Status:** Success
- **Duration:** 1.057s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.293s
  - Metadata: 0.290s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1199 bytes

#### 2. What publisher generated the truest inquiries on a specific date?

- **Status:** Success
- **Duration:** 1.002s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.293s
  - Metadata: 0.290s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1207 bytes

#### 3. How many clicks were recorded on a specific date?

- **Status:** Success
- **Duration:** 1.004s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.297s
  - Metadata: 0.294s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1191 bytes

#### 4. Which client generated the most clicks on a specific date?

- **Status:** Success
- **Duration:** 0.973s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.288s
  - Metadata: 0.286s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1200 bytes

#### 5. Which lender client generated the most clicks in a given month?

- **Status:** Success
- **Duration:** 1.090s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.296s
  - Metadata: 0.294s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1205 bytes

#### 6. What was their click-through rate (CTR)?

- **Status:** Success
- **Duration:** 0.983s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.301s
  - Metadata: 0.299s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1182 bytes

#### 7. Did these clients have higher CTR in the prior month?

- **Status:** Success
- **Duration:** 1.079s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1195 bytes

#### 8. What publishers contributed the most to the CTR increase?

- **Status:** Success
- **Duration:** 1.144s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1199 bytes

#### 9. Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).

- **Status:** Success
- **Duration:** 1.240s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.294s
  - Metadata: 0.291s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1214 bytes

#### 10. Has any publisher stopped producing shipped leads this month compared to earlier in the year?

- **Status:** Success
- **Duration:** 1.139s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.353s
  - Metadata: 0.351s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1235 bytes

#### 11. Compare shipped leads between two months.

- **Status:** Success
- **Duration:** 1.027s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.276s
  - Metadata: 0.273s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1183 bytes

#### 12. What client had the most shipped leads in a month?

- **Status:** Success
- **Duration:** 1.258s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.293s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1192 bytes

#### 13. Which client had the largest percentage increase in shipped leads month-to-month?

- **Status:** Success
- **Duration:** 1.027s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.274s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1223 bytes

### Loan Purpose Insights

#### 1. What are the most profitable loan purposes for the last 6 months?

- **Status:** Success
- **Duration:** 1.163s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1207 bytes

#### 2. For the first three months of 2025, what loan purposes were the most profitable?

- **Status:** Success
- **Duration:** 1.118s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.279s
  - Metadata: 0.277s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1222 bytes

#### 3. For "Medical/Dental" loan purpose, what are the top 10 clients by revenue & shipped leads?

- **Status:** Success
- **Duration:** 1.135s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.370s
  - Metadata: 0.368s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1234 bytes

#### 4. Who are the top publishers for the "Medical/Dental" loan purpose?

- **Status:** Success
- **Duration:** 1.057s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.294s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1209 bytes

### Profitability / Margin Analysis

#### 1. Which states are most profitable (highest margin dollars) for a given month?

- **Status:** Success
- **Duration:** 0.931s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.324s
  - Metadata: 0.322s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1218 bytes

#### 2. Why do some states have unusually high margin per inquiry?

- **Status:** Success
- **Duration:** 0.999s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.253s
  - Metadata: 0.250s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1200 bytes

#### 3. Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.

- **Status:** Success
- **Duration:** 0.996s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.292s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1218 bytes

### Publisher Performance

#### 1. Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).

- **Status:** Success
- **Duration:** 1.173s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.310s
  - Metadata: 0.307s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1226 bytes

#### 2. Show top 10 publishers by commission for a specific month.

- **Status:** Success
- **Duration:** 1.141s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.343s
  - Metadata: 0.341s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1200 bytes

#### 3. Show top 10 publishers by media cost for a month.

- **Status:** Success
- **Duration:** 1.063s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.312s
  - Metadata: 0.310s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1191 bytes

#### 4. Group publisher sub-accounts into top-level publishers, then show top 10.

- **Status:** Success
- **Duration:** 1.066s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.297s
  - Metadata: 0.294s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1215 bytes

#### 5. Why is revenue inconsistent across publisher accounts?

- **Status:** Success
- **Duration:** 1.110s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.393s
  - Metadata: 0.390s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1196 bytes

#### 6. Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?

- **Status:** Success
- **Duration:** 1.103s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.291s
  - Metadata: 0.288s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1212 bytes

#### 7. Show inquiries, revenue, and RPI by sub-account for a given publisher.

- **Status:** Success
- **Duration:** 1.163s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.383s
  - Metadata: 0.380s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1212 bytes

#### 8. Break down revenue for a publisher by different client categories.

- **Status:** Success
- **Duration:** 1.146s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.355s
  - Metadata: 0.352s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1208 bytes

#### 9. What are the top 5 publishers under each category by revenue?

- **Status:** Success
- **Duration:** 1.141s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.286s
  - Metadata: 0.282s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1203 bytes

#### 10. Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.

- **Status:** Success
- **Duration:** 1.007s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.308s
  - Metadata: 0.304s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1242 bytes

#### 11. Show the affiliate key when publisher name is missing.

- **Status:** Success
- **Duration:** 1.081s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.340s
  - Metadata: 0.337s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1196 bytes

#### 12. Do you find duplicate classification in publisher metadata?

- **Status:** Success
- **Duration:** 1.064s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.340s
  - Metadata: 0.338s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1201 bytes

#### 13. How many metadata records exist for a given publisher?

- **Status:** Success
- **Duration:** 1.262s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.394s
  - Metadata: 0.391s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1196 bytes

#### 14. Which publishers generated at least $100K margin in April 2025?

- **Status:** Success
- **Duration:** 0.990s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.301s
  - Metadata: 0.298s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1205 bytes

### Revenue Insights

#### 1. Show month-over-month revenue for all data.

- **Status:** Success
- **Duration:** 1.101s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.297s
  - Metadata: 0.294s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1185 bytes

#### 2. Show month-over-month revenue for the last 13 months.

- **Status:** Success
- **Duration:** 1.306s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.384s
  - Metadata: 0.382s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1195 bytes

#### 3. What is the revenue for Turndown for 2024 (month wise)?

- **Status:** Success
- **Duration:** 1.047s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.286s
  - Metadata: 0.283s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1197 bytes

#### 4. What is the revenue for Turndown publisher category for 2024 month wise?

- **Status:** Success
- **Duration:** 1.199s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1214 bytes

#### 5. Show revenue month wise for all publisher categories for 2024.

- **Status:** Success
- **Duration:** 1.061s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.294s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1204 bytes

#### 6. Show revenue month wise breakdown for all publisher categories for the entire dataset.

- **Status:** Success
- **Duration:** 1.150s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.352s
  - Metadata: 0.349s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1228 bytes

#### 7. For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.

- **Status:** Success
- **Duration:** 1.112s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.289s
  - Metadata: 0.287s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1227 bytes

#### 8. Show revenue for Credible publishers in April 2025.

- **Status:** Success
- **Duration:** 1.089s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.308s
  - Metadata: 0.306s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1193 bytes

#### 9. Get revenue for Turndown for May 2024.

- **Status:** Success
- **Duration:** 0.998s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.289s
  - Metadata: 0.287s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1180 bytes

#### 10. Revenue for 23 June 2025.

- **Status:** Success
- **Duration:** 1.165s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.376s
  - Metadata: 0.373s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1167 bytes

#### 11. Revenue for June 2023.

- **Status:** Success
- **Duration:** 1.078s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.353s
  - Metadata: 0.351s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1164 bytes

#### 12. Revenue for October 2024 from Credible.

- **Status:** Success
- **Duration:** 1.088s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.288s
  - Metadata: 0.285s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1181 bytes

### State / Geography Analytics

#### 1. Show revenue by state for a specific month (e.g., June, April).

- **Status:** Success
- **Duration:** 0.906s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.294s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1205 bytes

#### 2. What are the most profitable states for debt consolidation loans?

- **Status:** Success
- **Duration:** 1.088s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.317s
  - Metadata: 0.314s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1207 bytes

#### 3. What are the most profitable geographic states for the last 6 months?

- **Status:** Success
- **Duration:** 1.126s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.284s
  - Metadata: 0.281s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1211 bytes

#### 4. Show top 10 states by revenue for a specific month.

- **Status:** Success
- **Duration:** 1.145s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.380s
  - Metadata: 0.378s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1193 bytes

#### 5. For Q2 2025, which states were the most profitable?

- **Status:** Success
- **Duration:** 0.980s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.380s
  - Metadata: 0.378s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1193 bytes

#### 6. For Q2 2025, which states were the least profitable?

- **Status:** Success
- **Duration:** 1.203s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1194 bytes

#### 7. Which states have the lowest margin percentage?

- **Status:** Success
- **Duration:** 0.910s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.303s
  - Metadata: 0.300s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1189 bytes

#### 8. Show revenue breakdown by client for a specific state (e.g., MS).

- **Status:** Success
- **Duration:** 0.913s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.284s
  - Metadata: 0.282s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1207 bytes

