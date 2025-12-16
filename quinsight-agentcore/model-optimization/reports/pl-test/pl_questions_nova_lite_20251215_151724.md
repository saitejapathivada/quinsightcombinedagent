# Personal Loan (PL) Questions Test Report

**Priority:** nova_lite
**Test Date:** 2025-12-15 15:17:24
**Total Questions:** 69

## Model Configuration

- **supervisor**: `us.amazon.nova-lite-v1:0`
- **metadata**: `us.amazon.nova-lite-v1:0`
- **sql_generation**: `us.amazon.nova-lite-v1:0`
- **sql_authorization**: `us.amazon.nova-lite-v1:0`
- **visualization**: `us.amazon.nova-lite-v1:0`

## Summary Statistics

- **Success Rate:** 63/69 (91.3%)
- **Average Duration:** 36.015s
- **Min Duration:** 5.079s
- **Max Duration:** 222.695s
- **CloudWatch Timings Extracted:** 61/69

## Average Component Timings (ACTUAL from CloudWatch)

- **Total Time:** 24.482s
- **Metadata Time:** 3.222s (13.2%)
- **Query Execution Time:** 13.494s (55.1%)
- **Visualization Time:** 7.760s (31.7%)
- **Overhead:** 0.007s (0.0%)

## Results by Category

### CPI, Conversion, and Cost Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What is the CPI for Turndown for 2024 and 2025? | ✓ | 10.092s | 25.276s | 2.332s | 10.122s | 12.818s | 0.004s | 0 | ✗ |
| 2 | Get form submit-rates for turndown/marketing for a given yea... | ✓ | 9.660s | 8.901s | 4.207s | 4.689s | 0.000s | 0.005s | 0 | ✗ |
| 3 | Show whether conversions explain a revenue drop for a given ... | ✓ | 17.818s | 16.936s | 2.772s | 14.160s | 0.000s | 0.004s | 0 | ✗ |

### Client-Level Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which lenders generated the most revenue for specific publis... | ✓ | 25.719s | 24.897s | 2.054s | 3.366s | 19.471s | 0.006s | 10 | ✓ |
| 2 | For selected lenders, show revenue breakdown by loan purpose... | ✓ | 43.934s | 43.073s | 2.042s | 14.503s | 26.518s | 0.010s | 1359 | ✓ |
| 3 | For selected lenders, break down revenue by publisher. | ✓ | 31.793s | 29.206s | 2.090s | 23.915s | 3.157s | 0.044s | 8821 | ✓ |
| 4 | What client types are available? | ✓ | 5.079s | 4.316s | 1.506s | 2.805s | 0.000s | 0.005s | 0 | ✗ |
| 5 | What are the different client groupings used? | ✓ | 41.705s | 40.939s | 3.390s | 15.993s | 21.551s | 0.005s | 204 | ✓ |

### Data Dictionary / Metadata Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What dimensions are available in this data source? | ✗ | 309.460s | 309.460s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | What measures exist in this data source? | ✓ | 19.185s | 18.384s | 8.420s | 9.960s | 0.000s | 0.004s | 0 | ✗ |
| 3 | What is the database start date and end date? | ✓ | 22.523s | 21.652s | 1.551s | 9.271s | 10.825s | 0.005s | 1 | ✓ |

### Filtering / Data Logic Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Don't apply true inquiry filters when calculating certain me... | ✓ | 32.248s | 31.480s | 15.835s | 15.640s | 0.000s | 0.005s | 0 | ✗ |
| 2 | Why were certain publishers grouped together? | ✓ | 30.736s | 28.664s | 2.470s | 6.461s | 19.727s | 0.006s | 1372 | ✓ |
| 3 | What logic was used to group specific publisher accounts? | ✓ | 30.972s | 30.143s | 1.746s | 2.791s | 25.597s | 0.009s | 1372 | ✓ |
| 4 | Why is the RPI or revenue inconsistent between two similar q... | ✗ | 305.201s | 305.201s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Inquiry / Click / Lead Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | How many true inquiries were recorded on a specific date? | ✓ | 27.063s | 27.063s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |
| 2 | What publisher generated the truest inquiries on a specific ... | ✓ | 7.278s | 6.460s | 2.387s | 4.068s | 0.000s | 0.005s | 0 | ✗ |
| 3 | How many clicks were recorded on a specific date? | ✓ | 9.651s | 8.868s | 3.644s | 5.218s | 0.000s | 0.006s | 0 | ✗ |
| 4 | Which client generated the most clicks on a specific date? | ✓ | 12.147s | 11.422s | 4.918s | 6.500s | 0.000s | 0.004s | 0 | ✗ |
| 5 | Which lender client generated the most clicks in a given mon... | ✓ | 51.048s | 50.205s | 4.397s | 26.288s | 19.515s | 0.005s | 1 | ✓ |
| 6 | What was their click-through rate (CTR)? | ✓ | 12.051s | 11.310s | 3.971s | 7.334s | 0.000s | 0.005s | 0 | ✗ |
| 7 | Did these clients have higher CTR in the prior month? | ✓ | 10.422s | 9.602s | 4.038s | 5.558s | 0.000s | 0.006s | 0 | ✗ |
| 8 | What publishers contributed the most to the CTR increase? | ✓ | 12.992s | 12.992s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 9 | Show inquiries month-over-month for a specific publisher (e.... | ✓ | 19.965s | 19.111s | 2.545s | 16.561s | 0.000s | 0.005s | 0 | ✗ |
| 10 | Has any publisher stopped producing shipped leads this month... | ✓ | 43.698s | 42.916s | 2.871s | 17.530s | 22.508s | 0.007s | 361 | ✓ |
| 11 | Compare shipped leads between two months. | ✓ | 8.022s | 7.152s | 2.734s | 4.414s | 0.000s | 0.004s | 0 | ✗ |
| 12 | What client had the most shipped leads in a month? | ✓ | 35.848s | 35.067s | 2.789s | 18.983s | 13.290s | 0.005s | 1 | ✓ |
| 13 | Which client had the largest percentage increase in shipped ... | ✓ | 33.810s | 33.015s | 3.906s | 17.325s | 11.778s | 0.006s | 1 | ✓ |

### Loan Purpose Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What are the most profitable loan purposes for the last 6 mo... | ✓ | 11.114s | 10.271s | 3.710s | 6.556s | 0.000s | 0.005s | 0 | ✗ |
| 2 | For the first three months of 2025, what loan purposes were ... | ✓ | 9.475s | 7.138s | 3.251s | 3.883s | 0.000s | 0.004s | 0 | ✗ |
| 3 | For "Medical/Dental" loan purpose, what are the top 10 clien... | ✓ | 38.825s | 38.094s | 2.797s | 14.495s | 20.797s | 0.005s | 10 | ✓ |
| 4 | Who are the top publishers for the "Medical/Dental" loan pur... | ✓ | 39.798s | 38.863s | 2.389s | 19.569s | 16.900s | 0.005s | 5 | ✓ |

### Profitability / Margin Analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which states are most profitable (highest margin dollars) fo... | ✓ | 33.969s | 33.151s | 3.438s | 11.039s | 18.668s | 0.006s | 5 | ✓ |
| 2 | Why do some states have unusually high margin per inquiry? | ✗ | 70.263s | 70.263s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | Show margin metrics (margin $, margin %, RPI, RPL) for publi... | ✓ | 11.483s | 10.615s | 4.422s | 6.188s | 0.000s | 0.005s | 0 | ✗ |

### Publisher Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show top 10 publishers by revenue for a given month (e.g., M... | ✓ | 7.071s | 6.286s | 2.431s | 3.850s | 0.000s | 0.005s | 0 | ✗ |
| 2 | Show top 10 publishers by commission for a specific month. | ✓ | 44.771s | 43.953s | 3.133s | 21.651s | 19.163s | 0.006s | 10 | ✓ |
| 3 | Show top 10 publishers by media cost for a month. | ✓ | 8.722s | 7.898s | 3.119s | 4.773s | 0.000s | 0.006s | 0 | ✗ |
| 4 | Group publisher sub-accounts into top-level publishers, then... | ✓ | 26.020s | 25.235s | 1.939s | 3.654s | 19.636s | 0.006s | 10 | ✓ |
| 5 | Why is revenue inconsistent across publisher accounts? | ✓ | 8.301s | 7.585s | 2.726s | 4.855s | 0.000s | 0.004s | 0 | ✗ |
| 6 | Why is the RPI different across sub-accounts (e.g., Credible... | ✓ | 8.558s | 7.693s | 3.769s | 3.919s | 0.000s | 0.005s | 0 | ✗ |
| 7 | Show inquiries, revenue, and RPI by sub-account for a given ... | ✓ | 53.822s | 52.849s | 3.080s | 22.249s | 27.507s | 0.013s | 1372 | ✓ |
| 8 | Break down revenue for a publisher by different client categ... | ✓ | 8.771s | 7.922s | 3.074s | 4.843s | 0.000s | 0.005s | 0 | ✗ |
| 9 | What are the top 5 publishers under each category by revenue... | ✓ | 44.553s | 43.781s | 2.384s | 21.410s | 19.981s | 0.006s | 26 | ✓ |
| 10 | Show injuries (inquiries), revenue, cost, RPI, margin $, mar... | ✓ | 12.154s | 11.274s | 4.920s | 6.349s | 0.000s | 0.005s | 0 | ✗ |
| 11 | Show the affiliate key when publisher name is missing. | ✓ | 222.695s | 222.014s | 1.733s | 220.276s | 0.000s | 0.005s | 0 | ✗ |
| 12 | Do you find duplicate classification in publisher metadata? | ✓ | 6.916s | 6.029s | 1.532s | 4.493s | 0.000s | 0.004s | 0 | ✗ |
| 13 | How many metadata records exist for a given publisher? | ✗ | 70.957s | 70.957s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 14 | Which publishers generated at least $100K margin in April 20... | ✓ | 15.075s | 19.626s | 4.732s | 14.888s | 0.000s | 0.006s | 0 | ✗ |

### Revenue Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-over-month revenue for all data. | ✓ | 30.743s | 29.918s | 2.655s | 6.662s | 20.595s | 0.006s | 16 | ✓ |
| 2 | Show month-over-month revenue for the last 13 months. | ✗ | 73.958s | 73.958s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | What is the revenue for Turndown for 2024 (month wise)? | ✓ | 8.491s | 7.475s | 3.058s | 4.412s | 0.000s | 0.005s | 0 | ✗ |
| 4 | What is the revenue for Turndown publisher category for 2024... | ✓ | 7.427s | 6.615s | 2.567s | 4.042s | 0.000s | 0.006s | 0 | ✗ |
| 5 | Show revenue month wise for all publisher categories for 202... | ✓ | 37.425s | 36.584s | 2.762s | 11.730s | 22.086s | 0.006s | 406 | ✓ |
| 6 | Show revenue month wise breakdown for all publisher categori... | ✓ | 17.784s | 15.528s | 2.325s | 10.306s | 2.859s | 0.038s | 8318 | ✓ |
| 7 | For Apr '25, show inquiries, revenue, and RPI for top 10 pub... | ✗ | 70.810s | 70.810s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 8 | Show revenue for Credible publishers in April 2025. | ✓ | 18.180s | 17.305s | 2.797s | 14.503s | 0.000s | 0.005s | 0 | ✗ |
| 9 | Get revenue for Turndown for May 2024. | ✓ | 15.608s | 14.777s | 2.439s | 12.333s | 0.000s | 0.005s | 0 | ✗ |
| 10 | Revenue for 23 June 2025. | ✓ | 22.148s | 21.303s | 2.023s | 10.380s | 8.894s | 0.006s | 1 | ✓ |
| 11 | Revenue for June 2023. | ✓ | 14.005s | 13.125s | 2.373s | 10.747s | 0.000s | 0.005s | 0 | ✗ |
| 12 | Revenue for October 2024 from Credible. | ✓ | 25.704s | 24.851s | 2.749s | 12.277s | 9.820s | 0.005s | 1 | ✓ |

### State / Geography Analytics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show revenue by state for a specific month (e.g., June, Apri... | ✓ | 6.009s | 5.187s | 2.100s | 3.084s | 0.000s | 0.003s | 0 | ✗ |
| 2 | What are the most profitable states for debt consolidation l... | ✓ | 21.993s | 4.718s | 2.779s | 1.934s | 0.000s | 0.005s | 0 | ✗ |
| 3 | What are the most profitable geographic states for the last ... | ✓ | 8.709s | 8.007s | 3.166s | 4.835s | 0.000s | 0.006s | 0 | ✗ |
| 4 | Show top 10 states by revenue for a specific month. | ✓ | 33.201s | 32.483s | 2.310s | 12.309s | 17.859s | 0.005s | 10 | ✓ |
| 5 | For Q2 2025, which states were the most profitable? | ✓ | 18.791s | 17.997s | 4.557s | 13.436s | 0.000s | 0.004s | 0 | ✗ |
| 6 | For Q2 2025, which states were the least profitable? | ✓ | 8.995s | 8.235s | 3.379s | 4.851s | 0.000s | 0.005s | 0 | ✗ |
| 7 | Which states have the lowest margin percentage? | ✓ | 37.168s | 36.309s | 3.065s | 11.699s | 21.540s | 0.005s | 10 | ✓ |
| 8 | Show revenue breakdown by client for a specific state (e.g.,... | ✓ | 34.472s | 33.710s | 2.235s | 11.193s | 20.277s | 0.005s | 67 | ✓ |

## Detailed Results

### CPI, Conversion, and Cost Metrics

#### 1. What is the CPI for Turndown for 2024 and 2025?

- **Status:** Success
- **Duration:** 10.092s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.276s
  - Metadata: 2.332s
  - Query Execution: 10.122s
  - Visualization: 12.818s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2059 bytes

#### 2. Get form submit-rates for turndown/marketing for a given year.

- **Status:** Success
- **Duration:** 9.660s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.901s
  - Metadata: 4.207s
  - Query Execution: 4.689s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2094 bytes

#### 3. Show whether conversions explain a revenue drop for a given month.

- **Status:** Success
- **Duration:** 17.818s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 16.936s
  - Metadata: 2.772s
  - Query Execution: 14.160s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 919 bytes

### Client-Level Performance

#### 1. Which lenders generated the most revenue for specific publishers?

- **Status:** Success
- **Duration:** 25.719s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.897s
  - Metadata: 2.054s
  - Query Execution: 3.366s
  - Visualization: 19.471s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1886 bytes

#### 2. For selected lenders, show revenue breakdown by loan purpose.

- **Status:** Success
- **Duration:** 43.934s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 43.073s
  - Metadata: 2.042s
  - Query Execution: 14.503s
  - Visualization: 26.518s
  - Overhead: 0.010s
- **Row Count:** 1359
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 163250 bytes

#### 3. For selected lenders, break down revenue by publisher.

- **Status:** Success
- **Duration:** 31.793s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 29.206s
  - Metadata: 2.090s
  - Query Execution: 23.915s
  - Visualization: 3.157s
  - Overhead: 0.044s
- **Row Count:** 8821
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1267255 bytes

#### 4. What client types are available?

- **Status:** Success
- **Duration:** 5.079s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.316s
  - Metadata: 1.506s
  - Query Execution: 2.805s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 944 bytes

#### 5. What are the different client groupings used?

- **Status:** Success
- **Duration:** 41.705s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 40.939s
  - Metadata: 3.390s
  - Query Execution: 15.993s
  - Visualization: 21.551s
  - Overhead: 0.005s
- **Row Count:** 204
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 27603 bytes

### Data Dictionary / Metadata Questions

#### 1. What dimensions are available in this data source?

- **Status:** Failed
- **Error:** No data received

#### 2. What measures exist in this data source?

- **Status:** Success
- **Duration:** 19.185s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 18.384s
  - Metadata: 8.420s
  - Query Execution: 9.960s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 4233 bytes

#### 3. What is the database start date and end date?

- **Status:** Success
- **Duration:** 22.523s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 21.652s
  - Metadata: 1.551s
  - Query Execution: 9.271s
  - Visualization: 10.825s
  - Overhead: 0.005s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2640 bytes

### Filtering / Data Logic Questions

#### 1. Don't apply true inquiry filters when calculating certain metrics.

- **Status:** Success
- **Duration:** 32.248s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 31.480s
  - Metadata: 15.835s
  - Query Execution: 15.640s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 7529 bytes

#### 2. Why were certain publishers grouped together?

- **Status:** Success
- **Duration:** 30.736s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 28.664s
  - Metadata: 2.470s
  - Query Execution: 6.461s
  - Visualization: 19.727s
  - Overhead: 0.006s
- **Row Count:** 1372
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 112719 bytes

#### 3. What logic was used to group specific publisher accounts?

- **Status:** Success
- **Duration:** 30.972s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 30.143s
  - Metadata: 1.746s
  - Query Execution: 2.791s
  - Visualization: 25.597s
  - Overhead: 0.009s
- **Row Count:** 1372
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 112719 bytes

#### 4. Why is the RPI or revenue inconsistent between two similar queries?

- **Status:** Failed
- **Error:** No data received

### Inquiry / Click / Lead Metrics

#### 1. How many true inquiries were recorded on a specific date?

- **Status:** Success
- **Duration:** 27.063s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2534 bytes

#### 2. What publisher generated the truest inquiries on a specific date?

- **Status:** Success
- **Duration:** 7.278s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 6.460s
  - Metadata: 2.387s
  - Query Execution: 4.068s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1369 bytes

#### 3. How many clicks were recorded on a specific date?

- **Status:** Success
- **Duration:** 9.651s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.868s
  - Metadata: 3.644s
  - Query Execution: 5.218s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1938 bytes

#### 4. Which client generated the most clicks on a specific date?

- **Status:** Success
- **Duration:** 12.147s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.422s
  - Metadata: 4.918s
  - Query Execution: 6.500s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2470 bytes

#### 5. Which lender client generated the most clicks in a given month?

- **Status:** Success
- **Duration:** 51.048s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 50.205s
  - Metadata: 4.397s
  - Query Execution: 26.288s
  - Visualization: 19.515s
  - Overhead: 0.005s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1576 bytes

#### 6. What was their click-through rate (CTR)?

- **Status:** Success
- **Duration:** 12.051s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.310s
  - Metadata: 3.971s
  - Query Execution: 7.334s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1925 bytes

#### 7. Did these clients have higher CTR in the prior month?

- **Status:** Success
- **Duration:** 10.422s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 9.602s
  - Metadata: 4.038s
  - Query Execution: 5.558s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2418 bytes

#### 8. What publishers contributed the most to the CTR increase?

- **Status:** Success
- **Duration:** 12.992s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2396 bytes

#### 9. Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).

- **Status:** Success
- **Duration:** 19.965s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.111s
  - Metadata: 2.545s
  - Query Execution: 16.561s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 884 bytes

#### 10. Has any publisher stopped producing shipped leads this month compared to earlier in the year?

- **Status:** Success
- **Duration:** 43.698s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 42.916s
  - Metadata: 2.871s
  - Query Execution: 17.530s
  - Visualization: 22.508s
  - Overhead: 0.007s
- **Row Count:** 361
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 38162 bytes

#### 11. Compare shipped leads between two months.

- **Status:** Success
- **Duration:** 8.022s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.152s
  - Metadata: 2.734s
  - Query Execution: 4.414s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1696 bytes

#### 12. What client had the most shipped leads in a month?

- **Status:** Success
- **Duration:** 35.848s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 35.067s
  - Metadata: 2.789s
  - Query Execution: 18.983s
  - Visualization: 13.290s
  - Overhead: 0.005s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3202 bytes

#### 13. Which client had the largest percentage increase in shipped leads month-to-month?

- **Status:** Success
- **Duration:** 33.810s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 33.015s
  - Metadata: 3.906s
  - Query Execution: 17.325s
  - Visualization: 11.778s
  - Overhead: 0.006s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2950 bytes

### Loan Purpose Insights

#### 1. What are the most profitable loan purposes for the last 6 months?

- **Status:** Success
- **Duration:** 11.114s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 10.271s
  - Metadata: 3.710s
  - Query Execution: 6.556s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2350 bytes

#### 2. For the first three months of 2025, what loan purposes were the most profitable?

- **Status:** Success
- **Duration:** 9.475s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.138s
  - Metadata: 3.251s
  - Query Execution: 3.883s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2220 bytes

#### 3. For "Medical/Dental" loan purpose, what are the top 10 clients by revenue & shipped leads?

- **Status:** Success
- **Duration:** 38.825s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 38.094s
  - Metadata: 2.797s
  - Query Execution: 14.495s
  - Visualization: 20.797s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1838 bytes

#### 4. Who are the top publishers for the "Medical/Dental" loan purpose?

- **Status:** Success
- **Duration:** 39.798s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 38.863s
  - Metadata: 2.389s
  - Query Execution: 19.569s
  - Visualization: 16.900s
  - Overhead: 0.005s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4390 bytes

### Profitability / Margin Analysis

#### 1. Which states are most profitable (highest margin dollars) for a given month?

- **Status:** Success
- **Duration:** 33.969s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 33.151s
  - Metadata: 3.438s
  - Query Execution: 11.039s
  - Visualization: 18.668s
  - Overhead: 0.006s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2075 bytes

#### 2. Why do some states have unusually high margin per inquiry?

- **Status:** Failed
- **Error:** No data received

#### 3. Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.

- **Status:** Success
- **Duration:** 11.483s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 10.615s
  - Metadata: 4.422s
  - Query Execution: 6.188s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2763 bytes

### Publisher Performance

#### 1. Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).

- **Status:** Success
- **Duration:** 7.071s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 6.286s
  - Metadata: 2.431s
  - Query Execution: 3.850s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1546 bytes

#### 2. Show top 10 publishers by commission for a specific month.

- **Status:** Success
- **Duration:** 44.771s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 43.953s
  - Metadata: 3.133s
  - Query Execution: 21.651s
  - Visualization: 19.163s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3199 bytes

#### 3. Show top 10 publishers by media cost for a month.

- **Status:** Success
- **Duration:** 8.722s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.898s
  - Metadata: 3.119s
  - Query Execution: 4.773s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2028 bytes

#### 4. Group publisher sub-accounts into top-level publishers, then show top 10.

- **Status:** Success
- **Duration:** 26.020s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.235s
  - Metadata: 1.939s
  - Query Execution: 3.654s
  - Visualization: 19.636s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1654 bytes

#### 5. Why is revenue inconsistent across publisher accounts?

- **Status:** Success
- **Duration:** 8.301s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.585s
  - Metadata: 2.726s
  - Query Execution: 4.855s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1860 bytes

#### 6. Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?

- **Status:** Success
- **Duration:** 8.558s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.693s
  - Metadata: 3.769s
  - Query Execution: 3.919s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 404 bytes

#### 7. Show inquiries, revenue, and RPI by sub-account for a given publisher.

- **Status:** Success
- **Duration:** 53.822s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 52.849s
  - Metadata: 3.080s
  - Query Execution: 22.249s
  - Visualization: 27.507s
  - Overhead: 0.013s
- **Row Count:** 1372
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 185378 bytes

#### 8. Break down revenue for a publisher by different client categories.

- **Status:** Success
- **Duration:** 8.771s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.922s
  - Metadata: 3.074s
  - Query Execution: 4.843s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2115 bytes

#### 9. What are the top 5 publishers under each category by revenue?

- **Status:** Success
- **Duration:** 44.553s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 43.781s
  - Metadata: 2.384s
  - Query Execution: 21.410s
  - Visualization: 19.981s
  - Overhead: 0.006s
- **Row Count:** 26
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3779 bytes

#### 10. Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.

- **Status:** Success
- **Duration:** 12.154s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.274s
  - Metadata: 4.920s
  - Query Execution: 6.349s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2724 bytes

#### 11. Show the affiliate key when publisher name is missing.

- **Status:** Success
- **Duration:** 222.695s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 222.014s
  - Metadata: 1.733s
  - Query Execution: 220.276s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 552 bytes

#### 12. Do you find duplicate classification in publisher metadata?

- **Status:** Success
- **Duration:** 6.916s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 6.029s
  - Metadata: 1.532s
  - Query Execution: 4.493s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1150 bytes

#### 13. How many metadata records exist for a given publisher?

- **Status:** Failed
- **Error:** No data received

#### 14. Which publishers generated at least $100K margin in April 2025?

- **Status:** Success
- **Duration:** 15.075s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.626s
  - Metadata: 4.732s
  - Query Execution: 14.888s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 534 bytes

### Revenue Insights

#### 1. Show month-over-month revenue for all data.

- **Status:** Success
- **Duration:** 30.743s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 29.918s
  - Metadata: 2.655s
  - Query Execution: 6.662s
  - Visualization: 20.595s
  - Overhead: 0.006s
- **Row Count:** 16
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1770 bytes

#### 2. Show month-over-month revenue for the last 13 months.

- **Status:** Failed
- **Error:** No data received

#### 3. What is the revenue for Turndown for 2024 (month wise)?

- **Status:** Success
- **Duration:** 8.491s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.475s
  - Metadata: 3.058s
  - Query Execution: 4.412s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1701 bytes

#### 4. What is the revenue for Turndown publisher category for 2024 month wise?

- **Status:** Success
- **Duration:** 7.427s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 6.615s
  - Metadata: 2.567s
  - Query Execution: 4.042s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1515 bytes

#### 5. Show revenue month wise for all publisher categories for 2024.

- **Status:** Success
- **Duration:** 37.425s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 36.584s
  - Metadata: 2.762s
  - Query Execution: 11.730s
  - Visualization: 22.086s
  - Overhead: 0.006s
- **Row Count:** 406
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 45978 bytes

#### 6. Show revenue month wise breakdown for all publisher categories for the entire dataset.

- **Status:** Success
- **Duration:** 17.784s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 15.528s
  - Metadata: 2.325s
  - Query Execution: 10.306s
  - Visualization: 2.859s
  - Overhead: 0.038s
- **Row Count:** 8318
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1152909 bytes

#### 7. For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.

- **Status:** Failed
- **Error:** No data received

#### 8. Show revenue for Credible publishers in April 2025.

- **Status:** Success
- **Duration:** 18.180s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.305s
  - Metadata: 2.797s
  - Query Execution: 14.503s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 495 bytes

#### 9. Get revenue for Turndown for May 2024.

- **Status:** Success
- **Duration:** 15.608s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 14.777s
  - Metadata: 2.439s
  - Query Execution: 12.333s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 305 bytes

#### 10. Revenue for 23 June 2025.

- **Status:** Success
- **Duration:** 22.148s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 21.303s
  - Metadata: 2.023s
  - Query Execution: 10.380s
  - Visualization: 8.894s
  - Overhead: 0.006s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2050 bytes

#### 11. Revenue for June 2023.

- **Status:** Success
- **Duration:** 14.005s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 13.125s
  - Metadata: 2.373s
  - Query Execution: 10.747s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 454 bytes

#### 12. Revenue for October 2024 from Credible.

- **Status:** Success
- **Duration:** 25.704s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.851s
  - Metadata: 2.749s
  - Query Execution: 12.277s
  - Visualization: 9.820s
  - Overhead: 0.005s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2373 bytes

### State / Geography Analytics

#### 1. Show revenue by state for a specific month (e.g., June, April).

- **Status:** Success
- **Duration:** 6.009s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.187s
  - Metadata: 2.100s
  - Query Execution: 3.084s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1093 bytes

#### 2. What are the most profitable states for debt consolidation loans?

- **Status:** Success
- **Duration:** 21.993s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.718s
  - Metadata: 2.779s
  - Query Execution: 1.934s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 760 bytes

#### 3. What are the most profitable geographic states for the last 6 months?

- **Status:** Success
- **Duration:** 8.709s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.007s
  - Metadata: 3.166s
  - Query Execution: 4.835s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2031 bytes

#### 4. Show top 10 states by revenue for a specific month.

- **Status:** Success
- **Duration:** 33.201s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 32.483s
  - Metadata: 2.310s
  - Query Execution: 12.309s
  - Visualization: 17.859s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4021 bytes

#### 5. For Q2 2025, which states were the most profitable?

- **Status:** Success
- **Duration:** 18.791s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.997s
  - Metadata: 4.557s
  - Query Execution: 13.436s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1083 bytes

#### 6. For Q2 2025, which states were the least profitable?

- **Status:** Success
- **Duration:** 8.995s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.235s
  - Metadata: 3.379s
  - Query Execution: 4.851s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2088 bytes

#### 7. Which states have the lowest margin percentage?

- **Status:** Success
- **Duration:** 37.168s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 36.309s
  - Metadata: 3.065s
  - Query Execution: 11.699s
  - Visualization: 21.540s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2820 bytes

#### 8. Show revenue breakdown by client for a specific state (e.g., MS).

- **Status:** Success
- **Duration:** 34.472s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 33.710s
  - Metadata: 2.235s
  - Query Execution: 11.193s
  - Visualization: 20.277s
  - Overhead: 0.005s
- **Row Count:** 67
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6500 bytes

