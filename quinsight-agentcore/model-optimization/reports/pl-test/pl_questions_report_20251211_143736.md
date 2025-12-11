# Personal Loan (PL) Questions Test Report

**Priority:** priority1
**Test Date:** 2025-12-11 14:37:36
**Total Questions:** 69

## Model Configuration

- **supervisor**: `qwen.qwen3-32b-v1:0`
- **metadata**: `qwen.qwen3-32b-v1:0`
- **sql_generation**: `qwen.qwen3-coder-30b-a3b-v1:0`
- **sql_authorization**: `qwen.qwen3-32b-v1:0`
- **visualization**: `qwen.qwen3-32b-v1:0`

## Summary Statistics

- **Success Rate:** 66/69 (95.7%)
- **Average Duration:** 24.271s
- **Min Duration:** 2.930s
- **Max Duration:** 86.653s
- **CloudWatch Timings Extracted:** 65/69

## Average Component Timings (ACTUAL from CloudWatch)

- **Total Time:** 20.463s
- **Metadata Time:** 1.399s (6.8%)
- **Query Execution Time:** 12.185s (59.5%)
- **Visualization Time:** 6.877s (33.6%)
- **Overhead:** 0.002s (0.0%)

## Results by Category

### CPI, Conversion, and Cost Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What is the CPI for Turndown for 2024 and 2025? | ✗ | 67.739s | 67.739s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Get form submit-rates for turndown/marketing for a given yea... | ✓ | 37.186s | 36.320s | 1.407s | 17.326s | 17.586s | 0.001s | 11 | ✓ |
| 3 | Show whether conversions explain a revenue drop for a given ... | ✓ | 86.653s | 86.653s* | 0.000s | 0.000s | 0.000s | 0.000s | 80 | ✓ |

### Client-Level Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which lenders generated the most revenue for specific publis... | ✓ | 34.896s | 34.182s | 0.973s | 21.229s | 11.979s | 0.001s | 10 | ✓ |
| 2 | For selected lenders, show revenue breakdown by loan purpose... | ✓ | 30.664s | 29.936s | 1.051s | 15.507s | 13.377s | 0.001s | 10 | ✓ |
| 3 | For selected lenders, break down revenue by publisher. | ✓ | 29.505s | 28.677s | 1.357s | 16.513s | 10.806s | 0.001s | 10 | ✓ |
| 4 | What client types are available? | ✓ | 25.923s | 25.091s | 0.927s | 13.470s | 10.693s | 0.001s | 50 | ✓ |
| 5 | What are the different client groupings used? | ✓ | 51.339s | 50.566s | 0.978s | 24.640s | 24.946s | 0.002s | 53 | ✓ |

### Data Dictionary / Metadata Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What dimensions are available in this data source? | ✓ | 29.849s | 29.184s | 1.969s | 8.465s | 18.748s | 0.002s | 71 | ✓ |
| 2 | What measures exist in this data source? | ✓ | 27.095s | 26.327s | 3.764s | 22.562s | 0.000s | 0.001s | 0 | ✗ |
| 3 | What is the database start date and end date? | ✓ | 3.080s | 2.332s | 1.011s | 1.319s | 0.000s | 0.002s | 0 | ✗ |

### Filtering / Data Logic Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Don't apply true inquiry filters when calculating certain me... | ✓ | 35.618s | 34.915s | 3.339s | 18.873s | 12.701s | 0.002s | 1 | ✓ |
| 2 | Why were certain publishers grouped together? | ✓ | 19.914s | 19.021s | 0.959s | 17.560s | 0.497s | 0.005s | 1997 | ✓ |
| 3 | What logic was used to group specific publisher accounts? | ✓ | 5.774s | 4.972s | 0.899s | 3.568s | 0.501s | 0.004s | 1372 | ✓ |
| 4 | Why is the RPI or revenue inconsistent between two similar q... | ✓ | 18.012s | 17.267s | 1.269s | 11.504s | 4.493s | 0.001s | 1 | ✓ |

### Inquiry / Click / Lead Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | How many true inquiries were recorded on a specific date? | ✓ | 2.930s | 2.220s | 0.943s | 1.276s | 0.000s | 0.001s | 0 | ✗ |
| 2 | What publisher generated the truest inquiries on a specific ... | ✓ | 3.386s | 2.614s | 0.939s | 1.673s | 0.000s | 0.002s | 0 | ✗ |
| 3 | How many clicks were recorded on a specific date? | ✓ | 3.891s | 3.105s | 1.259s | 1.846s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Which client generated the most clicks on a specific date? | ✓ | 3.299s | 2.554s | 1.084s | 1.469s | 0.000s | 0.001s | 0 | ✗ |
| 5 | Which lender client generated the most clicks in a given mon... | ✓ | 15.743s | 15.014s | 1.489s | 9.925s | 3.600s | 0.000s | 1 | ✓ |
| 6 | What was their click-through rate (CTR)? | ✓ | 19.512s | 18.643s | 1.371s | 14.847s | 2.424s | 0.001s | 1 | ✓ |
| 7 | Did these clients have higher CTR in the prior month? | ✓ | 5.376s | 4.664s | 1.489s | 3.174s | 0.000s | 0.001s | 0 | ✗ |
| 8 | What publishers contributed the most to the CTR increase? | ✓ | 32.554s | 31.747s | 1.615s | 24.883s | 5.247s | 0.002s | 10 | ✓ |
| 9 | Show inquiries month-over-month for a specific publisher (e.... | ✓ | 3.593s | 2.907s | 1.209s | 1.697s | 0.000s | 0.001s | 0 | ✗ |
| 10 | Has any publisher stopped producing shipped leads this month... | ✓ | 25.113s | 24.197s | 1.370s | 18.071s | 4.755s | 0.001s | 5 | ✓ |
| 11 | Compare shipped leads between two months. | ✓ | 25.968s | 25.205s | 1.144s | 18.354s | 5.707s | 0.000s | 2 | ✓ |
| 12 | What client had the most shipped leads in a month? | ✓ | 18.643s | 17.903s | 1.126s | 12.776s | 4.001s | 0.000s | 1 | ✓ |
| 13 | Which client had the largest percentage increase in shipped ... | ✓ | 22.128s | 21.322s | 1.095s | 15.125s | 5.102s | 0.000s | 1 | ✓ |

### Loan Purpose Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What are the most profitable loan purposes for the last 6 mo... | ✓ | 27.801s | 27.044s | 1.619s | 15.244s | 10.180s | 0.001s | 5 | ✓ |
| 2 | For the first three months of 2025, what loan purposes were ... | ✓ | 25.154s | 24.427s | 1.735s | 17.661s | 5.031s | 0.000s | 3 | ✓ |
| 3 | For "Medical/Dental" loan purpose, what are the top 10 clien... | ✓ | 29.359s | 28.572s | 1.517s | 14.282s | 12.771s | 0.002s | 10 | ✓ |
| 4 | Who are the top publishers for the "Medical/Dental" loan pur... | ✓ | 28.209s | 27.510s | 1.258s | 18.440s | 7.810s | 0.002s | 10 | ✓ |

### Profitability / Margin Analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which states are most profitable (highest margin dollars) fo... | ✓ | 34.602s | 33.881s | 1.536s | 10.906s | 21.438s | 0.001s | 10 | ✓ |
| 2 | Why do some states have unusually high margin per inquiry? | ✓ | 26.054s | 25.348s | 1.846s | 13.159s | 10.342s | 0.001s | 5 | ✓ |
| 3 | Show margin metrics (margin $, margin %, RPI, RPL) for publi... | ✓ | 7.194s | 6.437s | 1.608s | 4.828s | 0.000s | 0.001s | 0 | ✗ |

### Publisher Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show top 10 publishers by revenue for a given month (e.g., M... | ✓ | 4.878s | 4.130s | 1.224s | 2.905s | 0.000s | 0.001s | 0 | ✗ |
| 2 | Show top 10 publishers by commission for a specific month. | ✓ | 30.454s | 29.780s | 1.234s | 14.869s | 13.676s | 0.001s | 10 | ✓ |
| 3 | Show top 10 publishers by media cost for a month. | ✓ | 25.094s | 24.410s | 1.291s | 12.423s | 10.695s | 0.001s | 10 | ✓ |
| 4 | Group publisher sub-accounts into top-level publishers, then... | ✓ | 8.244s | 7.272s | 3.326s | 3.944s | 0.000s | 0.002s | 0 | ✗ |
| 5 | Why is revenue inconsistent across publisher accounts? | ✓ | 6.500s | 5.625s | 2.255s | 3.369s | 0.000s | 0.001s | 0 | ✗ |
| 6 | Why is the RPI different across sub-accounts (e.g., Credible... | ✓ | 6.095s | 5.406s | 1.791s | 3.614s | 0.000s | 0.001s | 0 | ✗ |
| 7 | Show inquiries, revenue, and RPI by sub-account for a given ... | ✓ | 35.698s | 32.995s | 1.272s | 31.076s | 0.597s | 0.050s | 11985 | ✓ |
| 8 | Break down revenue for a publisher by different client categ... | ✓ | 72.243s | 70.989s | 1.251s | 66.639s | 3.079s | 0.020s | 3696 | ✓ |
| 9 | What are the top 5 publishers under each category by revenue... | ✓ | 2.975s | 2.324s | 1.128s | 1.196s | 0.000s | 0.000s | 0 | ✗ |
| 10 | Show injuries (inquiries), revenue, cost, RPI, margin $, mar... | ✓ | 6.311s | 5.521s | 1.744s | 3.776s | 0.000s | 0.001s | 0 | ✗ |
| 11 | Show the affiliate key when publisher name is missing. | ✓ | 67.553s | 66.609s | 1.016s | 19.311s | 46.281s | 0.001s | 458 | ✓ |
| 12 | Do you find duplicate classification in publisher metadata? | ✓ | 37.305s | 36.513s | 0.973s | 28.785s | 6.754s | 0.001s | 10 | ✓ |
| 13 | How many metadata records exist for a given publisher? | ✓ | 32.695s | 31.842s | 0.985s | 14.321s | 16.534s | 0.002s | 933 | ✓ |
| 14 | Which publishers generated at least $100K margin in April 20... | ✓ | 40.384s | 39.629s | 1.540s | 13.346s | 24.742s | 0.001s | 11 | ✓ |

### Revenue Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-over-month revenue for all data. | ✗ | 70.683s | 70.683s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Show month-over-month revenue for the last 13 months. | ✓ | 5.580s | 4.428s | 1.257s | 3.170s | 0.000s | 0.001s | 0 | ✗ |
| 3 | What is the revenue for Turndown for 2024 (month wise)? | ✓ | 4.052s | 2.899s | 1.519s | 1.378s | 0.000s | 0.002s | 0 | ✗ |
| 4 | What is the revenue for Turndown publisher category for 2024... | ✓ | 3.773s | 2.777s | 1.345s | 1.431s | 0.000s | 0.001s | 0 | ✗ |
| 5 | Show revenue month wise for all publisher categories for 202... | ✓ | 3.563s | 2.870s | 1.227s | 1.643s | 0.000s | 0.000s | 0 | ✗ |
| 6 | Show revenue month wise breakdown for all publisher categori... | ✓ | 3.025s | 2.274s | 1.024s | 1.250s | 0.000s | 0.000s | 0 | ✗ |
| 7 | For Apr '25, show inquiries, revenue, and RPI for top 10 pub... | ✓ | 3.876s | 3.183s | 1.569s | 1.613s | 0.000s | 0.001s | 0 | ✗ |
| 8 | Show revenue for Credible publishers in April 2025. | ✗ | 66.281s | 66.281s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 9 | Get revenue for Turndown for May 2024. | ✓ | 2.984s | 2.160s | 0.958s | 1.201s | 0.000s | 0.001s | 0 | ✗ |
| 10 | Revenue for 23 June 2025. | ✓ | 12.218s | 11.455s | 0.836s | 8.829s | 1.790s | 0.000s | 1 | ✓ |
| 11 | Revenue for June 2023. | ✓ | 3.139s | 2.413s | 0.950s | 1.463s | 0.000s | 0.000s | 0 | ✗ |
| 12 | Revenue for October 2024 from Credible. | ✓ | 9.853s | 9.079s | 1.015s | 8.063s | 0.000s | 0.001s | 0 | ✗ |

### State / Geography Analytics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show revenue by state for a specific month (e.g., June, Apri... | ✓ | 52.939s | 52.175s | 1.257s | 11.762s | 39.153s | 0.003s | 50 | ✓ |
| 2 | What are the most profitable states for debt consolidation l... | ✓ | 12.562s | 11.850s | 1.470s | 10.378s | 0.000s | 0.002s | 0 | ✗ |
| 3 | What are the most profitable geographic states for the last ... | ✓ | 40.206s | 39.434s | 1.389s | 22.705s | 15.339s | 0.001s | 10 | ✓ |
| 4 | Show top 10 states by revenue for a specific month. | ✓ | 4.313s | 3.478s | 1.766s | 1.711s | 0.000s | 0.001s | 0 | ✗ |
| 5 | For Q2 2025, which states were the most profitable? | ✓ | 43.146s | 42.499s | 1.395s | 19.935s | 21.167s | 0.002s | 10 | ✓ |
| 6 | For Q2 2025, which states were the least profitable? | ✓ | 34.741s | 33.967s | 1.471s | 21.330s | 11.164s | 0.002s | 5 | ✓ |
| 7 | Which states have the lowest margin percentage? | ✓ | 33.100s | 32.339s | 1.039s | 25.516s | 5.783s | 0.001s | 5 | ✓ |
| 8 | Show revenue breakdown by client for a specific state (e.g.,... | ✓ | 24.463s | 23.694s | 1.281s | 16.923s | 5.489s | 0.001s | 5 | ✓ |

## Detailed Results

### CPI, Conversion, and Cost Metrics

#### 1. What is the CPI for Turndown for 2024 and 2025?

- **Status:** Failed
- **Error:** No data received

#### 2. Get form submit-rates for turndown/marketing for a given year.

- **Status:** Success
- **Duration:** 37.186s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 36.320s
  - Metadata: 1.407s
  - Query Execution: 17.326s
  - Visualization: 17.586s
  - Overhead: 0.001s
- **Row Count:** 11
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 7823 bytes

#### 3. Show whether conversions explain a revenue drop for a given month.

- **Status:** Success
- **Duration:** 86.653s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 80
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 34185 bytes

### Client-Level Performance

#### 1. Which lenders generated the most revenue for specific publishers?

- **Status:** Success
- **Duration:** 34.896s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 34.182s
  - Metadata: 0.973s
  - Query Execution: 21.229s
  - Visualization: 11.979s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 9276 bytes

#### 2. For selected lenders, show revenue breakdown by loan purpose.

- **Status:** Success
- **Duration:** 30.664s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 29.936s
  - Metadata: 1.051s
  - Query Execution: 15.507s
  - Visualization: 13.377s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6535 bytes

#### 3. For selected lenders, break down revenue by publisher.

- **Status:** Success
- **Duration:** 29.505s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 28.677s
  - Metadata: 1.357s
  - Query Execution: 16.513s
  - Visualization: 10.806s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5894 bytes

#### 4. What client types are available?

- **Status:** Success
- **Duration:** 25.923s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.091s
  - Metadata: 0.927s
  - Query Execution: 13.470s
  - Visualization: 10.693s
  - Overhead: 0.001s
- **Row Count:** 50
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 13047 bytes

#### 5. What are the different client groupings used?

- **Status:** Success
- **Duration:** 51.339s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 50.566s
  - Metadata: 0.978s
  - Query Execution: 24.640s
  - Visualization: 24.946s
  - Overhead: 0.002s
- **Row Count:** 53
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 16910 bytes

### Data Dictionary / Metadata Questions

#### 1. What dimensions are available in this data source?

- **Status:** Success
- **Duration:** 29.849s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 29.184s
  - Metadata: 1.969s
  - Query Execution: 8.465s
  - Visualization: 18.748s
  - Overhead: 0.002s
- **Row Count:** 71
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 18445 bytes

#### 2. What measures exist in this data source?

- **Status:** Success
- **Duration:** 27.095s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 26.327s
  - Metadata: 3.764s
  - Query Execution: 22.562s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 6517 bytes

#### 3. What is the database start date and end date?

- **Status:** Success
- **Duration:** 3.080s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.332s
  - Metadata: 1.011s
  - Query Execution: 1.319s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 996 bytes

### Filtering / Data Logic Questions

#### 1. Don't apply true inquiry filters when calculating certain metrics.

- **Status:** Success
- **Duration:** 35.618s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 34.915s
  - Metadata: 3.339s
  - Query Execution: 18.873s
  - Visualization: 12.701s
  - Overhead: 0.002s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 8392 bytes

#### 2. Why were certain publishers grouped together?

- **Status:** Success
- **Duration:** 19.914s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.021s
  - Metadata: 0.959s
  - Query Execution: 17.560s
  - Visualization: 0.497s
  - Overhead: 0.005s
- **Row Count:** 1997
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 229834 bytes

#### 3. What logic was used to group specific publisher accounts?

- **Status:** Success
- **Duration:** 5.774s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.972s
  - Metadata: 0.899s
  - Query Execution: 3.568s
  - Visualization: 0.501s
  - Overhead: 0.004s
- **Row Count:** 1372
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 112842 bytes

#### 4. Why is the RPI or revenue inconsistent between two similar queries?

- **Status:** Success
- **Duration:** 18.012s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.267s
  - Metadata: 1.269s
  - Query Execution: 11.504s
  - Visualization: 4.493s
  - Overhead: 0.001s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3259 bytes

### Inquiry / Click / Lead Metrics

#### 1. How many true inquiries were recorded on a specific date?

- **Status:** Success
- **Duration:** 2.930s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.220s
  - Metadata: 0.943s
  - Query Execution: 1.276s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 919 bytes

#### 2. What publisher generated the truest inquiries on a specific date?

- **Status:** Success
- **Duration:** 3.386s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.614s
  - Metadata: 0.939s
  - Query Execution: 1.673s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1190 bytes

#### 3. How many clicks were recorded on a specific date?

- **Status:** Success
- **Duration:** 3.891s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.105s
  - Metadata: 1.259s
  - Query Execution: 1.846s
  - Visualization: 0.000s
  - Overhead: 0.000s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1576 bytes

#### 4. Which client generated the most clicks on a specific date?

- **Status:** Success
- **Duration:** 3.299s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.554s
  - Metadata: 1.084s
  - Query Execution: 1.469s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1341 bytes

#### 5. Which lender client generated the most clicks in a given month?

- **Status:** Success
- **Duration:** 15.743s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 15.014s
  - Metadata: 1.489s
  - Query Execution: 9.925s
  - Visualization: 3.600s
  - Overhead: 0.000s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2845 bytes

#### 6. What was their click-through rate (CTR)?

- **Status:** Success
- **Duration:** 19.512s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 18.643s
  - Metadata: 1.371s
  - Query Execution: 14.847s
  - Visualization: 2.424s
  - Overhead: 0.001s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1567 bytes

#### 7. Did these clients have higher CTR in the prior month?

- **Status:** Success
- **Duration:** 5.376s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.664s
  - Metadata: 1.489s
  - Query Execution: 3.174s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1660 bytes

#### 8. What publishers contributed the most to the CTR increase?

- **Status:** Success
- **Duration:** 32.554s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 31.747s
  - Metadata: 1.615s
  - Query Execution: 24.883s
  - Visualization: 5.247s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5665 bytes

#### 9. Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).

- **Status:** Success
- **Duration:** 3.593s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.907s
  - Metadata: 1.209s
  - Query Execution: 1.697s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1204 bytes

#### 10. Has any publisher stopped producing shipped leads this month compared to earlier in the year?

- **Status:** Success
- **Duration:** 25.113s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.197s
  - Metadata: 1.370s
  - Query Execution: 18.071s
  - Visualization: 4.755s
  - Overhead: 0.001s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4300 bytes

#### 11. Compare shipped leads between two months.

- **Status:** Success
- **Duration:** 25.968s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.205s
  - Metadata: 1.144s
  - Query Execution: 18.354s
  - Visualization: 5.707s
  - Overhead: 0.000s
- **Row Count:** 2
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3945 bytes

#### 12. What client had the most shipped leads in a month?

- **Status:** Success
- **Duration:** 18.643s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.903s
  - Metadata: 1.126s
  - Query Execution: 12.776s
  - Visualization: 4.001s
  - Overhead: 0.000s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2985 bytes

#### 13. Which client had the largest percentage increase in shipped leads month-to-month?

- **Status:** Success
- **Duration:** 22.128s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 21.322s
  - Metadata: 1.095s
  - Query Execution: 15.125s
  - Visualization: 5.102s
  - Overhead: 0.000s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4107 bytes

### Loan Purpose Insights

#### 1. What are the most profitable loan purposes for the last 6 months?

- **Status:** Success
- **Duration:** 27.801s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 27.044s
  - Metadata: 1.619s
  - Query Execution: 15.244s
  - Visualization: 10.180s
  - Overhead: 0.001s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4527 bytes

#### 2. For the first three months of 2025, what loan purposes were the most profitable?

- **Status:** Success
- **Duration:** 25.154s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.427s
  - Metadata: 1.735s
  - Query Execution: 17.661s
  - Visualization: 5.031s
  - Overhead: 0.000s
- **Row Count:** 3
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3809 bytes

#### 3. For "Medical/Dental" loan purpose, what are the top 10 clients by revenue & shipped leads?

- **Status:** Success
- **Duration:** 29.359s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 28.572s
  - Metadata: 1.517s
  - Query Execution: 14.282s
  - Visualization: 12.771s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6048 bytes

#### 4. Who are the top publishers for the "Medical/Dental" loan purpose?

- **Status:** Success
- **Duration:** 28.209s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 27.510s
  - Metadata: 1.258s
  - Query Execution: 18.440s
  - Visualization: 7.810s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5516 bytes

### Profitability / Margin Analysis

#### 1. Which states are most profitable (highest margin dollars) for a given month?

- **Status:** Success
- **Duration:** 34.602s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 33.881s
  - Metadata: 1.536s
  - Query Execution: 10.906s
  - Visualization: 21.438s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 8283 bytes

#### 2. Why do some states have unusually high margin per inquiry?

- **Status:** Success
- **Duration:** 26.054s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.348s
  - Metadata: 1.846s
  - Query Execution: 13.159s
  - Visualization: 10.342s
  - Overhead: 0.001s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6868 bytes

#### 3. Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.

- **Status:** Success
- **Duration:** 7.194s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 6.437s
  - Metadata: 1.608s
  - Query Execution: 4.828s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2640 bytes

### Publisher Performance

#### 1. Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).

- **Status:** Success
- **Duration:** 4.878s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.130s
  - Metadata: 1.224s
  - Query Execution: 2.905s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1017 bytes

#### 2. Show top 10 publishers by commission for a specific month.

- **Status:** Success
- **Duration:** 30.454s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 29.780s
  - Metadata: 1.234s
  - Query Execution: 14.869s
  - Visualization: 13.676s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 7023 bytes

#### 3. Show top 10 publishers by media cost for a month.

- **Status:** Success
- **Duration:** 25.094s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.410s
  - Metadata: 1.291s
  - Query Execution: 12.423s
  - Visualization: 10.695s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5566 bytes

#### 4. Group publisher sub-accounts into top-level publishers, then show top 10.

- **Status:** Success
- **Duration:** 8.244s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.272s
  - Metadata: 3.326s
  - Query Execution: 3.944s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 5278 bytes

#### 5. Why is revenue inconsistent across publisher accounts?

- **Status:** Success
- **Duration:** 6.500s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.625s
  - Metadata: 2.255s
  - Query Execution: 3.369s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2509 bytes

#### 6. Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?

- **Status:** Success
- **Duration:** 6.095s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.406s
  - Metadata: 1.791s
  - Query Execution: 3.614s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2194 bytes

#### 7. Show inquiries, revenue, and RPI by sub-account for a given publisher.

- **Status:** Success
- **Duration:** 35.698s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 32.995s
  - Metadata: 1.272s
  - Query Execution: 31.076s
  - Visualization: 0.597s
  - Overhead: 0.050s
- **Row Count:** 11985
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1855976 bytes

#### 8. Break down revenue for a publisher by different client categories.

- **Status:** Success
- **Duration:** 72.243s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 70.989s
  - Metadata: 1.251s
  - Query Execution: 66.639s
  - Visualization: 3.079s
  - Overhead: 0.020s
- **Row Count:** 3696
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 883196 bytes

#### 9. What are the top 5 publishers under each category by revenue?

- **Status:** Success
- **Duration:** 2.975s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.324s
  - Metadata: 1.128s
  - Query Execution: 1.196s
  - Visualization: 0.000s
  - Overhead: 0.000s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1095 bytes

#### 10. Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.

- **Status:** Success
- **Duration:** 6.311s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.521s
  - Metadata: 1.744s
  - Query Execution: 3.776s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2452 bytes

#### 11. Show the affiliate key when publisher name is missing.

- **Status:** Success
- **Duration:** 67.553s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 66.609s
  - Metadata: 1.016s
  - Query Execution: 19.311s
  - Visualization: 46.281s
  - Overhead: 0.001s
- **Row Count:** 458
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 39889 bytes

#### 12. Do you find duplicate classification in publisher metadata?

- **Status:** Success
- **Duration:** 37.305s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 36.513s
  - Metadata: 0.973s
  - Query Execution: 28.785s
  - Visualization: 6.754s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5316 bytes

#### 13. How many metadata records exist for a given publisher?

- **Status:** Success
- **Duration:** 32.695s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 31.842s
  - Metadata: 0.985s
  - Query Execution: 14.321s
  - Visualization: 16.534s
  - Overhead: 0.002s
- **Row Count:** 933
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 55598 bytes

#### 14. Which publishers generated at least $100K margin in April 2025?

- **Status:** Success
- **Duration:** 40.384s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 39.629s
  - Metadata: 1.540s
  - Query Execution: 13.346s
  - Visualization: 24.742s
  - Overhead: 0.001s
- **Row Count:** 11
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 8943 bytes

### Revenue Insights

#### 1. Show month-over-month revenue for all data.

- **Status:** Failed
- **Error:** No data received

#### 2. Show month-over-month revenue for the last 13 months.

- **Status:** Success
- **Duration:** 5.580s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.428s
  - Metadata: 1.257s
  - Query Execution: 3.170s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1103 bytes

#### 3. What is the revenue for Turndown for 2024 (month wise)?

- **Status:** Success
- **Duration:** 4.052s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.899s
  - Metadata: 1.519s
  - Query Execution: 1.378s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1547 bytes

#### 4. What is the revenue for Turndown publisher category for 2024 month wise?

- **Status:** Success
- **Duration:** 3.773s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.777s
  - Metadata: 1.345s
  - Query Execution: 1.431s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1372 bytes

#### 5. Show revenue month wise for all publisher categories for 2024.

- **Status:** Success
- **Duration:** 3.563s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.870s
  - Metadata: 1.227s
  - Query Execution: 1.643s
  - Visualization: 0.000s
  - Overhead: 0.000s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1797 bytes

#### 6. Show revenue month wise breakdown for all publisher categories for the entire dataset.

- **Status:** Success
- **Duration:** 3.025s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.274s
  - Metadata: 1.024s
  - Query Execution: 1.250s
  - Visualization: 0.000s
  - Overhead: 0.000s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 976 bytes

#### 7. For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.

- **Status:** Success
- **Duration:** 3.876s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.183s
  - Metadata: 1.569s
  - Query Execution: 1.613s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1726 bytes

#### 8. Show revenue for Credible publishers in April 2025.

- **Status:** Failed
- **Error:** No data received

#### 9. Get revenue for Turndown for May 2024.

- **Status:** Success
- **Duration:** 2.984s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.160s
  - Metadata: 0.958s
  - Query Execution: 1.201s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 970 bytes

#### 10. Revenue for 23 June 2025.

- **Status:** Success
- **Duration:** 12.218s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.455s
  - Metadata: 0.836s
  - Query Execution: 8.829s
  - Visualization: 1.790s
  - Overhead: 0.000s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 959 bytes

#### 11. Revenue for June 2023.

- **Status:** Success
- **Duration:** 3.139s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.413s
  - Metadata: 0.950s
  - Query Execution: 1.463s
  - Visualization: 0.000s
  - Overhead: 0.000s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1044 bytes

#### 12. Revenue for October 2024 from Credible.

- **Status:** Success
- **Duration:** 9.853s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 9.079s
  - Metadata: 1.015s
  - Query Execution: 8.063s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 346 bytes

### State / Geography Analytics

#### 1. Show revenue by state for a specific month (e.g., June, April).

- **Status:** Success
- **Duration:** 52.939s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 52.175s
  - Metadata: 1.257s
  - Query Execution: 11.762s
  - Visualization: 39.153s
  - Overhead: 0.003s
- **Row Count:** 50
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 13935 bytes

#### 2. What are the most profitable states for debt consolidation loans?

- **Status:** Success
- **Duration:** 12.562s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.850s
  - Metadata: 1.470s
  - Query Execution: 10.378s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1053 bytes

#### 3. What are the most profitable geographic states for the last 6 months?

- **Status:** Success
- **Duration:** 40.206s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 39.434s
  - Metadata: 1.389s
  - Query Execution: 22.705s
  - Visualization: 15.339s
  - Overhead: 0.001s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 8274 bytes

#### 4. Show top 10 states by revenue for a specific month.

- **Status:** Success
- **Duration:** 4.313s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.478s
  - Metadata: 1.766s
  - Query Execution: 1.711s
  - Visualization: 0.000s
  - Overhead: 0.001s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1226 bytes

#### 5. For Q2 2025, which states were the most profitable?

- **Status:** Success
- **Duration:** 43.146s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 42.499s
  - Metadata: 1.395s
  - Query Execution: 19.935s
  - Visualization: 21.167s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 7644 bytes

#### 6. For Q2 2025, which states were the least profitable?

- **Status:** Success
- **Duration:** 34.741s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 33.967s
  - Metadata: 1.471s
  - Query Execution: 21.330s
  - Visualization: 11.164s
  - Overhead: 0.002s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6600 bytes

#### 7. Which states have the lowest margin percentage?

- **Status:** Success
- **Duration:** 33.100s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 32.339s
  - Metadata: 1.039s
  - Query Execution: 25.516s
  - Visualization: 5.783s
  - Overhead: 0.001s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3383 bytes

#### 8. Show revenue breakdown by client for a specific state (e.g., MS).

- **Status:** Success
- **Duration:** 24.463s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 23.694s
  - Metadata: 1.281s
  - Query Execution: 16.923s
  - Visualization: 5.489s
  - Overhead: 0.001s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3983 bytes

