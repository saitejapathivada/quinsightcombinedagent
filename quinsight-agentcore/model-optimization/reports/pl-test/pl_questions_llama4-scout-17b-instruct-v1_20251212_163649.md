# Personal Loan (PL) Questions Test Report

**Priority:** llama4-scout
**Test Date:** 2025-12-12 16:36:49
**Total Questions:** 69

## Model Configuration

- **supervisor**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **metadata**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **sql_generation**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **sql_authorization**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **visualization**: `us.meta.llama4-scout-17b-instruct-v1:0`

## Summary Statistics

- **Success Rate:** 67/69 (97.1%)
- **Average Duration:** 25.253s
- **Min Duration:** 3.403s
- **Max Duration:** 135.514s
- **CloudWatch Timings Extracted:** 62/69

## Average Component Timings (ACTUAL from CloudWatch)

- **Total Time:** 21.745s
- **Metadata Time:** 1.517s (7.0%)
- **Query Execution Time:** 11.002s (50.6%)
- **Visualization Time:** 9.224s (42.4%)
- **Overhead:** 0.003s (0.0%)

## Results by Category

### CPI, Conversion, and Cost Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What is the CPI for Turndown for 2024 and 2025? | ✓ | 13.253s | 13.253s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |
| 2 | Get form submit-rates for turndown/marketing for a given yea... | ✓ | 13.817s | 13.817s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | Show whether conversions explain a revenue drop for a given ... | ✓ | 17.926s | 17.926s* | 0.000s | 0.000s | 0.000s | 0.000s | 1 | ✓ |

### Client-Level Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which lenders generated the most revenue for specific publis... | ✓ | 29.119s | 28.357s | 1.477s | 16.322s | 10.554s | 0.004s | 10 | ✓ |
| 2 | For selected lenders, show revenue breakdown by loan purpose... | ✓ | 27.903s | 27.061s | 1.336s | 12.635s | 13.085s | 0.005s | 953 | ✓ |
| 3 | For selected lenders, break down revenue by publisher. | ✓ | 31.186s | 30.261s | 1.575s | 17.233s | 11.450s | 0.003s | 10 | ✓ |
| 4 | What client types are available? | ✓ | 40.473s | 39.599s | 0.764s | 21.414s | 17.417s | 0.004s | 53 | ✓ |
| 5 | What are the different client groupings used? | ✓ | 32.200s | 31.426s | 0.785s | 11.984s | 18.653s | 0.004s | 53 | ✓ |

### Data Dictionary / Metadata Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What dimensions are available in this data source? | ✓ | 21.398s | 20.291s | 2.459s | 17.830s | 0.000s | 0.002s | 0 | ✗ |
| 2 | What measures exist in this data source? | ✓ | 7.371s | 6.478s | 1.917s | 4.559s | 0.000s | 0.002s | 0 | ✗ |
| 3 | What is the database start date and end date? | ✓ | 15.872s | 15.005s | 1.021s | 12.064s | 1.918s | 0.002s | 1 | ✓ |

### Filtering / Data Logic Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Don't apply true inquiry filters when calculating certain me... | ✓ | 24.066s | 23.293s | 2.368s | 12.752s | 8.170s | 0.003s | 1 | ✓ |
| 2 | Why were certain publishers grouped together? | ✓ | 9.441s | 8.510s | 1.035s | 2.926s | 4.545s | 0.004s | 7 | ✓ |
| 3 | What logic was used to group specific publisher accounts? | ✓ | 76.494s | 75.677s | 1.110s | 2.930s | 71.631s | 0.006s | 1372 | ✓ |
| 4 | Why is the RPI or revenue inconsistent between two similar q... | ✓ | 135.514s | 135.514s* | 0.000s | 0.000s | 0.000s | 0.000s | 3 | ✓ |

### Inquiry / Click / Lead Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | How many true inquiries were recorded on a specific date? | ✓ | 3.403s | 2.594s | 1.314s | 1.278s | 0.000s | 0.002s | 0 | ✗ |
| 2 | What publisher generated the truest inquiries on a specific ... | ✓ | 15.793s | 14.939s | 1.346s | 10.842s | 2.750s | 0.001s | 1 | ✓ |
| 3 | How many clicks were recorded on a specific date? | ✓ | 5.033s | 4.194s | 1.253s | 2.939s | 0.000s | 0.002s | 0 | ✗ |
| 4 | Which client generated the most clicks on a specific date? | ✓ | 5.035s | 4.261s | 1.476s | 2.782s | 0.000s | 0.003s | 0 | ✗ |
| 5 | Which lender client generated the most clicks in a given mon... | ✓ | 19.885s | 19.044s | 1.738s | 13.575s | 3.727s | 0.004s | 1 | ✓ |
| 6 | What was their click-through rate (CTR)? | ✓ | 14.039s | 13.133s | 1.599s | 7.674s | 3.858s | 0.002s | 1 | ✓ |
| 7 | Did these clients have higher CTR in the prior month? | ✓ | 52.714s | 51.721s | 1.952s | 11.533s | 38.233s | 0.003s | 96 | ✓ |
| 8 | What publishers contributed the most to the CTR increase? | ✓ | 29.955s | 29.213s | 2.098s | 16.009s | 11.104s | 0.002s | 6 | ✓ |
| 9 | Show inquiries month-over-month for a specific publisher (e.... | ✓ | 5.323s | 4.560s | 1.600s | 2.956s | 0.000s | 0.004s | 0 | ✗ |
| 10 | Has any publisher stopped producing shipped leads this month... | ✓ | 5.259s | 4.437s | 1.337s | 3.098s | 0.000s | 0.002s | 0 | ✗ |
| 11 | Compare shipped leads between two months. | ✓ | 17.961s | 17.255s | 1.204s | 9.538s | 6.511s | 0.002s | 2 | ✓ |
| 12 | What client had the most shipped leads in a month? | ✓ | 15.256s | 14.423s | 1.301s | 9.960s | 3.159s | 0.003s | 1 | ✓ |
| 13 | Which client had the largest percentage increase in shipped ... | ✓ | 6.137s | 5.454s | 1.842s | 3.610s | 0.000s | 0.002s | 0 | ✗ |

### Loan Purpose Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What are the most profitable loan purposes for the last 6 mo... | ✓ | 35.247s | 34.462s | 1.314s | 26.143s | 7.002s | 0.003s | 5 | ✓ |
| 2 | For the first three months of 2025, what loan purposes were ... | ✓ | 6.050s | 5.092s | 1.542s | 3.547s | 0.000s | 0.003s | 0 | ✗ |
| 3 | For "Medical/Dental" loan purpose, what are the top 10 clien... | ✓ | 27.784s | 27.039s | 1.453s | 14.858s | 10.725s | 0.003s | 10 | ✓ |
| 4 | Who are the top publishers for the "Medical/Dental" loan pur... | ✓ | 24.942s | 24.168s | 1.544s | 14.189s | 8.431s | 0.004s | 5 | ✓ |

### Profitability / Margin Analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which states are most profitable (highest margin dollars) fo... | ✓ | 27.807s | 26.975s | 1.626s | 14.583s | 10.765s | 0.001s | 5 | ✓ |
| 2 | Why do some states have unusually high margin per inquiry? | ✓ | 6.468s | 5.567s | 1.895s | 3.670s | 0.000s | 0.002s | 0 | ✗ |
| 3 | Show margin metrics (margin $, margin %, RPI, RPL) for publi... | ✓ | 50.500s | 49.768s | 2.504s | 19.445s | 27.816s | 0.003s | 10 | ✓ |

### Publisher Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show top 10 publishers by revenue for a given month (e.g., M... | ✓ | 27.580s | 26.863s | 1.487s | 14.167s | 11.206s | 0.003s | 10 | ✓ |
| 2 | Show top 10 publishers by commission for a specific month. | ✗ | 68.768s | 68.768s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | Show top 10 publishers by media cost for a month. | ✓ | 28.343s | 27.639s | 1.862s | 14.128s | 11.647s | 0.002s | 10 | ✓ |
| 4 | Group publisher sub-accounts into top-level publishers, then... | ✓ | 11.873s | 11.109s | 1.001s | 3.038s | 7.067s | 0.003s | 10 | ✓ |
| 5 | Why is revenue inconsistent across publisher accounts? | ✓ | 22.398s | 21.657s | 1.559s | 9.627s | 10.469s | 0.002s | 10 | ✓ |
| 6 | Why is the RPI different across sub-accounts (e.g., Credible... | ✓ | 26.449s | 25.466s | 1.508s | 14.141s | 9.814s | 0.003s | 10 | ✓ |
| 7 | Show inquiries, revenue, and RPI by sub-account for a given ... | ✓ | 29.764s | 28.921s | 1.533s | 17.306s | 10.079s | 0.003s | 10 | ✓ |
| 8 | Break down revenue for a publisher by different client categ... | ✓ | 50.632s | 49.552s | 1.311s | 28.350s | 19.879s | 0.012s | 3709 | ✓ |
| 9 | What are the top 5 publishers under each category by revenue... | ✓ | 3.739s | 2.914s | 1.200s | 1.711s | 0.000s | 0.003s | 0 | ✗ |
| 10 | Show injuries (inquiries), revenue, cost, RPI, margin $, mar... | ✓ | 36.131s | 35.227s | 2.141s | 17.942s | 15.141s | 0.003s | 10 | ✓ |
| 11 | Show the affiliate key when publisher name is missing. | ✓ | 44.365s | 43.539s | 1.224s | 42.313s | 0.000s | 0.002s | 0 | ✗ |
| 12 | Do you find duplicate classification in publisher metadata? | ✓ | 57.252s | 56.261s | 0.929s | 24.598s | 30.729s | 0.005s | 1244 | ✓ |
| 13 | How many metadata records exist for a given publisher? | ✓ | 88.943s | 88.079s | 1.158s | 19.286s | 67.629s | 0.006s | 1372 | ✓ |
| 14 | Which publishers generated at least $100K margin in April 20... | ✓ | 32.939s | 32.011s | 1.786s | 13.907s | 16.315s | 0.003s | 8 | ✓ |

### Revenue Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-over-month revenue for all data. | ✓ | 21.723s | 21.723s* | 0.000s | 0.000s | 0.000s | 0.000s | 16 | ✓ |
| 2 | Show month-over-month revenue for the last 13 months. | ✓ | 5.441s | 4.631s | 1.556s | 3.073s | 0.000s | 0.002s | 0 | ✗ |
| 3 | What is the revenue for Turndown for 2024 (month wise)? | ✓ | 5.318s | 4.511s | 1.612s | 2.896s | 0.000s | 0.003s | 0 | ✗ |
| 4 | What is the revenue for Turndown publisher category for 2024... | ✓ | 5.396s | 4.574s | 1.622s | 2.950s | 0.000s | 0.002s | 0 | ✗ |
| 5 | Show revenue month wise for all publisher categories for 202... | ✓ | 4.169s | 3.304s | 1.503s | 1.799s | 0.000s | 0.002s | 0 | ✗ |
| 6 | Show revenue month wise breakdown for all publisher categori... | ✗ | 70.605s | 70.605s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 7 | For Apr '25, show inquiries, revenue, and RPI for top 10 pub... | ✓ | 26.656s | 25.862s | 1.571s | 13.039s | 11.250s | 0.002s | 10 | ✓ |
| 8 | Show revenue for Credible publishers in April 2025. | ✓ | 16.024s | 15.228s | 1.494s | 11.402s | 2.329s | 0.003s | 1 | ✓ |
| 9 | Get revenue for Turndown for May 2024. | ✓ | 5.218s | 4.237s | 1.285s | 2.949s | 0.000s | 0.003s | 0 | ✗ |
| 10 | Revenue for 23 June 2025. | ✓ | 7.302s | 5.998s | 1.314s | 2.756s | 1.926s | 0.002s | 1 | ✓ |
| 11 | Revenue for June 2023. | ✓ | 8.803s | 7.930s | 1.355s | 3.821s | 2.751s | 0.003s | 1 | ✓ |
| 12 | Revenue for October 2024 from Credible. | ✓ | 6.134s | 5.021s | 1.405s | 3.613s | 0.000s | 0.003s | 0 | ✗ |

### State / Geography Analytics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show revenue by state for a specific month (e.g., June, Apri... | ✓ | 37.336s | 36.458s | 1.275s | 15.800s | 19.381s | 0.002s | 52 | ✓ |
| 2 | What are the most profitable states for debt consolidation l... | ✓ | 14.050s | 13.089s | 2.144s | 10.942s | 0.000s | 0.003s | 0 | ✗ |
| 3 | What are the most profitable geographic states for the last ... | ✓ | 25.714s | 24.888s | 1.359s | 17.051s | 6.475s | 0.003s | 5 | ✓ |
| 4 | Show top 10 states by revenue for a specific month. | ✓ | 14.510s | 13.863s | 1.390s | 4.856s | 7.615s | 0.002s | 10 | ✓ |
| 5 | For Q2 2025, which states were the most profitable? | ✓ | 6.274s | 5.569s | 1.817s | 3.750s | 0.000s | 0.002s | 0 | ✗ |
| 6 | For Q2 2025, which states were the least profitable? | ✓ | 37.803s | 36.938s | 1.758s | 24.077s | 11.100s | 0.003s | 5 | ✓ |
| 7 | Which states have the lowest margin percentage? | ✓ | 5.947s | 5.091s | 1.629s | 3.459s | 0.000s | 0.003s | 0 | ✗ |
| 8 | Show revenue breakdown by client for a specific state (e.g.,... | ✓ | 18.204s | 17.505s | 1.468s | 8.481s | 7.553s | 0.003s | 10 | ✓ |

## Detailed Results

### CPI, Conversion, and Cost Metrics

#### 1. What is the CPI for Turndown for 2024 and 2025?

- **Status:** Success
- **Duration:** 13.253s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1083 bytes

#### 2. Get form submit-rates for turndown/marketing for a given year.

- **Status:** Success
- **Duration:** 13.817s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 985 bytes

#### 3. Show whether conversions explain a revenue drop for a given month.

- **Status:** Success
- **Duration:** 17.926s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2923 bytes

### Client-Level Performance

#### 1. Which lenders generated the most revenue for specific publishers?

- **Status:** Success
- **Duration:** 29.119s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 28.357s
  - Metadata: 1.477s
  - Query Execution: 16.322s
  - Visualization: 10.554s
  - Overhead: 0.004s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6814 bytes

#### 2. For selected lenders, show revenue breakdown by loan purpose.

- **Status:** Success
- **Duration:** 27.903s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 27.061s
  - Metadata: 1.336s
  - Query Execution: 12.635s
  - Visualization: 13.085s
  - Overhead: 0.005s
- **Row Count:** 953
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 122448 bytes

#### 3. For selected lenders, break down revenue by publisher.

- **Status:** Success
- **Duration:** 31.186s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 30.261s
  - Metadata: 1.575s
  - Query Execution: 17.233s
  - Visualization: 11.450s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 7342 bytes

#### 4. What client types are available?

- **Status:** Success
- **Duration:** 40.473s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 39.599s
  - Metadata: 0.764s
  - Query Execution: 21.414s
  - Visualization: 17.417s
  - Overhead: 0.004s
- **Row Count:** 53
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 24501 bytes

#### 5. What are the different client groupings used?

- **Status:** Success
- **Duration:** 32.200s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 31.426s
  - Metadata: 0.785s
  - Query Execution: 11.984s
  - Visualization: 18.653s
  - Overhead: 0.004s
- **Row Count:** 53
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 17070 bytes

### Data Dictionary / Metadata Questions

#### 1. What dimensions are available in this data source?

- **Status:** Success
- **Duration:** 21.398s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 20.291s
  - Metadata: 2.459s
  - Query Execution: 17.830s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 3211 bytes

#### 2. What measures exist in this data source?

- **Status:** Success
- **Duration:** 7.371s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 6.478s
  - Metadata: 1.917s
  - Query Execution: 4.559s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2340 bytes

#### 3. What is the database start date and end date?

- **Status:** Success
- **Duration:** 15.872s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 15.005s
  - Metadata: 1.021s
  - Query Execution: 12.064s
  - Visualization: 1.918s
  - Overhead: 0.002s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1030 bytes

### Filtering / Data Logic Questions

#### 1. Don't apply true inquiry filters when calculating certain metrics.

- **Status:** Success
- **Duration:** 24.066s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 23.293s
  - Metadata: 2.368s
  - Query Execution: 12.752s
  - Visualization: 8.170s
  - Overhead: 0.003s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4153 bytes

#### 2. Why were certain publishers grouped together?

- **Status:** Success
- **Duration:** 9.441s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.510s
  - Metadata: 1.035s
  - Query Execution: 2.926s
  - Visualization: 4.545s
  - Overhead: 0.004s
- **Row Count:** 7
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2801 bytes

#### 3. What logic was used to group specific publisher accounts?

- **Status:** Success
- **Duration:** 76.494s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 75.677s
  - Metadata: 1.110s
  - Query Execution: 2.930s
  - Visualization: 71.631s
  - Overhead: 0.006s
- **Row Count:** 1372
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 112672 bytes

#### 4. Why is the RPI or revenue inconsistent between two similar queries?

- **Status:** Success
- **Duration:** 135.514s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 3
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4575 bytes

### Inquiry / Click / Lead Metrics

#### 1. How many true inquiries were recorded on a specific date?

- **Status:** Success
- **Duration:** 3.403s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.594s
  - Metadata: 1.314s
  - Query Execution: 1.278s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 809 bytes

#### 2. What publisher generated the truest inquiries on a specific date?

- **Status:** Success
- **Duration:** 15.793s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 14.939s
  - Metadata: 1.346s
  - Query Execution: 10.842s
  - Visualization: 2.750s
  - Overhead: 0.001s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1774 bytes

#### 3. How many clicks were recorded on a specific date?

- **Status:** Success
- **Duration:** 5.033s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.194s
  - Metadata: 1.253s
  - Query Execution: 2.939s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1282 bytes

#### 4. Which client generated the most clicks on a specific date?

- **Status:** Success
- **Duration:** 5.035s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.261s
  - Metadata: 1.476s
  - Query Execution: 2.782s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1336 bytes

#### 5. Which lender client generated the most clicks in a given month?

- **Status:** Success
- **Duration:** 19.885s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.044s
  - Metadata: 1.738s
  - Query Execution: 13.575s
  - Visualization: 3.727s
  - Overhead: 0.004s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2159 bytes

#### 6. What was their click-through rate (CTR)?

- **Status:** Success
- **Duration:** 14.039s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 13.133s
  - Metadata: 1.599s
  - Query Execution: 7.674s
  - Visualization: 3.858s
  - Overhead: 0.002s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2232 bytes

#### 7. Did these clients have higher CTR in the prior month?

- **Status:** Success
- **Duration:** 52.714s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 51.721s
  - Metadata: 1.952s
  - Query Execution: 11.533s
  - Visualization: 38.233s
  - Overhead: 0.003s
- **Row Count:** 96
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 22034 bytes

#### 8. What publishers contributed the most to the CTR increase?

- **Status:** Success
- **Duration:** 29.955s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 29.213s
  - Metadata: 2.098s
  - Query Execution: 16.009s
  - Visualization: 11.104s
  - Overhead: 0.002s
- **Row Count:** 6
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6488 bytes

#### 9. Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).

- **Status:** Success
- **Duration:** 5.323s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.560s
  - Metadata: 1.600s
  - Query Execution: 2.956s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1831 bytes

#### 10. Has any publisher stopped producing shipped leads this month compared to earlier in the year?

- **Status:** Success
- **Duration:** 5.259s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.437s
  - Metadata: 1.337s
  - Query Execution: 3.098s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1835 bytes

#### 11. Compare shipped leads between two months.

- **Status:** Success
- **Duration:** 17.961s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.255s
  - Metadata: 1.204s
  - Query Execution: 9.538s
  - Visualization: 6.511s
  - Overhead: 0.002s
- **Row Count:** 2
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3698 bytes

#### 12. What client had the most shipped leads in a month?

- **Status:** Success
- **Duration:** 15.256s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 14.423s
  - Metadata: 1.301s
  - Query Execution: 9.960s
  - Visualization: 3.159s
  - Overhead: 0.003s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1699 bytes

#### 13. Which client had the largest percentage increase in shipped leads month-to-month?

- **Status:** Success
- **Duration:** 6.137s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.454s
  - Metadata: 1.842s
  - Query Execution: 3.610s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 3069 bytes

### Loan Purpose Insights

#### 1. What are the most profitable loan purposes for the last 6 months?

- **Status:** Success
- **Duration:** 35.247s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 34.462s
  - Metadata: 1.314s
  - Query Execution: 26.143s
  - Visualization: 7.002s
  - Overhead: 0.003s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4315 bytes

#### 2. For the first three months of 2025, what loan purposes were the most profitable?

- **Status:** Success
- **Duration:** 6.050s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.092s
  - Metadata: 1.542s
  - Query Execution: 3.547s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2074 bytes

#### 3. For "Medical/Dental" loan purpose, what are the top 10 clients by revenue & shipped leads?

- **Status:** Success
- **Duration:** 27.784s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 27.039s
  - Metadata: 1.453s
  - Query Execution: 14.858s
  - Visualization: 10.725s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5498 bytes

#### 4. Who are the top publishers for the "Medical/Dental" loan purpose?

- **Status:** Success
- **Duration:** 24.942s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.168s
  - Metadata: 1.544s
  - Query Execution: 14.189s
  - Visualization: 8.431s
  - Overhead: 0.004s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4945 bytes

### Profitability / Margin Analysis

#### 1. Which states are most profitable (highest margin dollars) for a given month?

- **Status:** Success
- **Duration:** 27.807s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 26.975s
  - Metadata: 1.626s
  - Query Execution: 14.583s
  - Visualization: 10.765s
  - Overhead: 0.001s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5335 bytes

#### 2. Why do some states have unusually high margin per inquiry?

- **Status:** Success
- **Duration:** 6.468s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.567s
  - Metadata: 1.895s
  - Query Execution: 3.670s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2661 bytes

#### 3. Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.

- **Status:** Success
- **Duration:** 50.500s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 49.768s
  - Metadata: 2.504s
  - Query Execution: 19.445s
  - Visualization: 27.816s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 12535 bytes

### Publisher Performance

#### 1. Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).

- **Status:** Success
- **Duration:** 27.580s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 26.863s
  - Metadata: 1.487s
  - Query Execution: 14.167s
  - Visualization: 11.206s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6467 bytes

#### 2. Show top 10 publishers by commission for a specific month.

- **Status:** Failed
- **Error:** No data received

#### 3. Show top 10 publishers by media cost for a month.

- **Status:** Success
- **Duration:** 28.343s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 27.639s
  - Metadata: 1.862s
  - Query Execution: 14.128s
  - Visualization: 11.647s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6242 bytes

#### 4. Group publisher sub-accounts into top-level publishers, then show top 10.

- **Status:** Success
- **Duration:** 11.873s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.109s
  - Metadata: 1.001s
  - Query Execution: 3.038s
  - Visualization: 7.067s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4696 bytes

#### 5. Why is revenue inconsistent across publisher accounts?

- **Status:** Success
- **Duration:** 22.398s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 21.657s
  - Metadata: 1.559s
  - Query Execution: 9.627s
  - Visualization: 10.469s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 6181 bytes

#### 6. Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?

- **Status:** Success
- **Duration:** 26.449s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.466s
  - Metadata: 1.508s
  - Query Execution: 14.141s
  - Visualization: 9.814s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5453 bytes

#### 7. Show inquiries, revenue, and RPI by sub-account for a given publisher.

- **Status:** Success
- **Duration:** 29.764s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 28.921s
  - Metadata: 1.533s
  - Query Execution: 17.306s
  - Visualization: 10.079s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5646 bytes

#### 8. Break down revenue for a publisher by different client categories.

- **Status:** Success
- **Duration:** 50.632s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 49.552s
  - Metadata: 1.311s
  - Query Execution: 28.350s
  - Visualization: 19.879s
  - Overhead: 0.012s
- **Row Count:** 3709
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 623540 bytes

#### 9. What are the top 5 publishers under each category by revenue?

- **Status:** Success
- **Duration:** 3.739s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.914s
  - Metadata: 1.200s
  - Query Execution: 1.711s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1463 bytes

#### 10. Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.

- **Status:** Success
- **Duration:** 36.131s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 35.227s
  - Metadata: 2.141s
  - Query Execution: 17.942s
  - Visualization: 15.141s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 8401 bytes

#### 11. Show the affiliate key when publisher name is missing.

- **Status:** Success
- **Duration:** 44.365s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 43.539s
  - Metadata: 1.224s
  - Query Execution: 42.313s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 629 bytes

#### 12. Do you find duplicate classification in publisher metadata?

- **Status:** Success
- **Duration:** 57.252s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 56.261s
  - Metadata: 0.929s
  - Query Execution: 24.598s
  - Visualization: 30.729s
  - Overhead: 0.005s
- **Row Count:** 1244
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 197420 bytes

#### 13. How many metadata records exist for a given publisher?

- **Status:** Success
- **Duration:** 88.943s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 88.079s
  - Metadata: 1.158s
  - Query Execution: 19.286s
  - Visualization: 67.629s
  - Overhead: 0.006s
- **Row Count:** 1372
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 143457 bytes

#### 14. Which publishers generated at least $100K margin in April 2025?

- **Status:** Success
- **Duration:** 32.939s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 32.011s
  - Metadata: 1.786s
  - Query Execution: 13.907s
  - Visualization: 16.315s
  - Overhead: 0.003s
- **Row Count:** 8
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 7980 bytes

### Revenue Insights

#### 1. Show month-over-month revenue for all data.

- **Status:** Success
- **Duration:** 21.723s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 16
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5815 bytes

#### 2. Show month-over-month revenue for the last 13 months.

- **Status:** Success
- **Duration:** 5.441s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.631s
  - Metadata: 1.556s
  - Query Execution: 3.073s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1558 bytes

#### 3. What is the revenue for Turndown for 2024 (month wise)?

- **Status:** Success
- **Duration:** 5.318s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.511s
  - Metadata: 1.612s
  - Query Execution: 2.896s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1677 bytes

#### 4. What is the revenue for Turndown publisher category for 2024 month wise?

- **Status:** Success
- **Duration:** 5.396s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.574s
  - Metadata: 1.622s
  - Query Execution: 2.950s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1718 bytes

#### 5. Show revenue month wise for all publisher categories for 2024.

- **Status:** Success
- **Duration:** 4.169s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.304s
  - Metadata: 1.503s
  - Query Execution: 1.799s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1398 bytes

#### 6. Show revenue month wise breakdown for all publisher categories for the entire dataset.

- **Status:** Failed
- **Error:** No data received

#### 7. For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.

- **Status:** Success
- **Duration:** 26.656s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.862s
  - Metadata: 1.571s
  - Query Execution: 13.039s
  - Visualization: 11.250s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5540 bytes

#### 8. Show revenue for Credible publishers in April 2025.

- **Status:** Success
- **Duration:** 16.024s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 15.228s
  - Metadata: 1.494s
  - Query Execution: 11.402s
  - Visualization: 2.329s
  - Overhead: 0.003s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1480 bytes

#### 9. Get revenue for Turndown for May 2024.

- **Status:** Success
- **Duration:** 5.218s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.237s
  - Metadata: 1.285s
  - Query Execution: 2.949s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1484 bytes

#### 10. Revenue for 23 June 2025.

- **Status:** Success
- **Duration:** 7.302s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.998s
  - Metadata: 1.314s
  - Query Execution: 2.756s
  - Visualization: 1.926s
  - Overhead: 0.002s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 868 bytes

#### 11. Revenue for June 2023.

- **Status:** Success
- **Duration:** 8.803s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.930s
  - Metadata: 1.355s
  - Query Execution: 3.821s
  - Visualization: 2.751s
  - Overhead: 0.003s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1358 bytes

#### 12. Revenue for October 2024 from Credible.

- **Status:** Success
- **Duration:** 6.134s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.021s
  - Metadata: 1.405s
  - Query Execution: 3.613s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1932 bytes

### State / Geography Analytics

#### 1. Show revenue by state for a specific month (e.g., June, April).

- **Status:** Success
- **Duration:** 37.336s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 36.458s
  - Metadata: 1.275s
  - Query Execution: 15.800s
  - Visualization: 19.381s
  - Overhead: 0.002s
- **Row Count:** 52
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 9554 bytes

#### 2. What are the most profitable states for debt consolidation loans?

- **Status:** Success
- **Duration:** 14.050s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 13.089s
  - Metadata: 2.144s
  - Query Execution: 10.942s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1391 bytes

#### 3. What are the most profitable geographic states for the last 6 months?

- **Status:** Success
- **Duration:** 25.714s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 24.888s
  - Metadata: 1.359s
  - Query Execution: 17.051s
  - Visualization: 6.475s
  - Overhead: 0.003s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3649 bytes

#### 4. Show top 10 states by revenue for a specific month.

- **Status:** Success
- **Duration:** 14.510s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 13.863s
  - Metadata: 1.390s
  - Query Execution: 4.856s
  - Visualization: 7.615s
  - Overhead: 0.002s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4149 bytes

#### 5. For Q2 2025, which states were the most profitable?

- **Status:** Success
- **Duration:** 6.274s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.569s
  - Metadata: 1.817s
  - Query Execution: 3.750s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2596 bytes

#### 6. For Q2 2025, which states were the least profitable?

- **Status:** Success
- **Duration:** 37.803s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 36.938s
  - Metadata: 1.758s
  - Query Execution: 24.077s
  - Visualization: 11.100s
  - Overhead: 0.003s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5607 bytes

#### 7. Which states have the lowest margin percentage?

- **Status:** Success
- **Duration:** 5.947s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.091s
  - Metadata: 1.629s
  - Query Execution: 3.459s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2319 bytes

#### 8. Show revenue breakdown by client for a specific state (e.g., MS).

- **Status:** Success
- **Duration:** 18.204s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.505s
  - Metadata: 1.468s
  - Query Execution: 8.481s
  - Visualization: 7.553s
  - Overhead: 0.003s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4652 bytes

