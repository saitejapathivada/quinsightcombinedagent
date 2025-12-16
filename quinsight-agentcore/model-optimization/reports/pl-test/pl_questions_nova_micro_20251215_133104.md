# Personal Loan (PL) Questions Test Report

**Priority:** nova_micro
**Test Date:** 2025-12-15 13:31:04
**Total Questions:** 69

## Model Configuration

- **supervisor**: `us.amazon.nova-micro-v1:0`
- **metadata**: `us.amazon.nova-micro-v1:0`
- **sql_generation**: `us.amazon.nova-micro-v1:0`
- **sql_authorization**: `us.amazon.nova-micro-v1:0`
- **visualization**: `us.amazon.nova-micro-v1:0`

## Summary Statistics

- **Success Rate:** 68/69 (98.6%)
- **Average Duration:** 18.861s
- **Min Duration:** 1.740s
- **Max Duration:** 148.360s
- **CloudWatch Timings Extracted:** 68/69

## Average Component Timings (ACTUAL from CloudWatch)

- **Total Time:** 13.868s
- **Metadata Time:** 1.214s (8.8%)
- **Query Execution Time:** 10.529s (75.9%)
- **Visualization Time:** 2.120s (15.3%)
- **Overhead:** 0.005s (0.0%)

## Results by Category

### CPI, Conversion, and Cost Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What is the CPI for Turndown for 2024 and 2025? | ✓ | 18.481s | 17.708s | 1.354s | 16.349s | 0.000s | 0.005s | 0 | ✗ |
| 2 | Get form submit-rates for turndown/marketing for a given yea... | ✓ | 20.226s | 19.475s | 1.276s | 18.193s | 0.000s | 0.006s | 0 | ✗ |
| 3 | Show whether conversions explain a revenue drop for a given ... | ✓ | 4.490s | 3.626s | 1.064s | 2.558s | 0.000s | 0.004s | 0 | ✗ |

### Client-Level Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which lenders generated the most revenue for specific publis... | ✓ | 12.960s | 12.158s | 1.001s | 5.988s | 5.164s | 0.005s | 5 | ✓ |
| 2 | For selected lenders, show revenue breakdown by loan purpose... | ✓ | 12.315s | 11.492s | 0.948s | 5.372s | 5.166s | 0.006s | 10 | ✓ |
| 3 | For selected lenders, break down revenue by publisher. | ✓ | 24.763s | 23.956s | 0.931s | 17.857s | 5.162s | 0.006s | 10 | ✓ |
| 4 | What client types are available? | ✓ | 15.481s | 14.655s | 0.773s | 9.524s | 4.353s | 0.005s | 38 | ✓ |
| 5 | What are the different client groupings used? | ✓ | 8.549s | 7.742s | 0.796s | 2.623s | 4.318s | 0.005s | 53 | ✓ |

### Data Dictionary / Metadata Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What dimensions are available in this data source? | ✗ | 302.604s | 302.604s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | What measures exist in this data source? | ✓ | 6.427s | 5.546s | 1.336s | 4.206s | 0.000s | 0.004s | 0 | ✗ |
| 3 | What is the database start date and end date? | ✓ | 21.365s | 20.433s | 1.118s | 15.867s | 3.442s | 0.006s | 1 | ✓ |

### Filtering / Data Logic Questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Don't apply true inquiry filters when calculating certain me... | ✓ | 8.240s | 7.402s | 3.020s | 4.377s | 0.000s | 0.005s | 0 | ✗ |
| 2 | Why were certain publishers grouped together? | ✓ | 4.584s | 3.806s | 2.124s | 1.678s | 0.000s | 0.004s | 0 | ✗ |
| 3 | What logic was used to group specific publisher accounts? | ✓ | 67.704s | 66.880s | 1.296s | 60.486s | 5.092s | 0.006s | 10 | ✓ |
| 4 | Why is the RPI or revenue inconsistent between two similar q... | ✓ | 4.993s | 4.191s | 1.516s | 2.671s | 0.000s | 0.004s | 0 | ✗ |

### Inquiry / Click / Lead Metrics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | How many true inquiries were recorded on a specific date? | ✓ | 2.987s | 2.148s | 0.897s | 1.246s | 0.000s | 0.005s | 0 | ✗ |
| 2 | What publisher generated the truest inquiries on a specific ... | ✓ | 4.622s | 3.782s | 1.220s | 2.558s | 0.000s | 0.004s | 0 | ✗ |
| 3 | How many clicks were recorded on a specific date? | ✓ | 13.842s | 12.988s | 0.830s | 9.821s | 2.332s | 0.005s | 1 | ✓ |
| 4 | Which client generated the most clicks on a specific date? | ✓ | 4.626s | 3.704s | 1.185s | 2.515s | 0.000s | 0.004s | 0 | ✗ |
| 5 | Which lender client generated the most clicks in a given mon... | ✓ | 1.740s | 0.966s | 0.962s | 0.000s | 0.000s | 0.004s | 0 | ✗ |
| 6 | What was their click-through rate (CTR)? | ✓ | 8.135s | 7.424s | 1.078s | 2.900s | 3.442s | 0.004s | 1 | ✓ |
| 7 | Did these clients have higher CTR in the prior month? | ✓ | 4.587s | 3.744s | 0.991s | 2.748s | 0.000s | 0.005s | 0 | ✗ |
| 8 | What publishers contributed the most to the CTR increase? | ✓ | 4.308s | 3.496s | 0.988s | 2.502s | 0.000s | 0.006s | 0 | ✗ |
| 9 | Show inquiries month-over-month for a specific publisher (e.... | ✓ | 2.029s | 1.164s | 1.148s | 0.009s | 0.000s | 0.007s | 0 | ✗ |
| 10 | Has any publisher stopped producing shipped leads this month... | ✓ | 42.821s | 42.113s | 1.416s | 28.706s | 11.985s | 0.006s | 100 | ✓ |
| 11 | Compare shipped leads between two months. | ✓ | 11.149s | 10.381s | 1.237s | 5.355s | 3.783s | 0.006s | 2 | ✓ |
| 12 | What client had the most shipped leads in a month? | ✓ | 10.046s | 9.305s | 1.275s | 3.946s | 4.079s | 0.005s | 1 | ✓ |
| 13 | Which client had the largest percentage increase in shipped ... | ✓ | 6.079s | 5.248s | 2.047s | 3.195s | 0.000s | 0.006s | 0 | ✗ |

### Loan Purpose Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What are the most profitable loan purposes for the last 6 mo... | ✓ | 21.645s | 20.845s | 1.296s | 13.467s | 6.078s | 0.004s | 5 | ✓ |
| 2 | For the first three months of 2025, what loan purposes were ... | ✓ | 25.944s | 25.130s | 1.356s | 18.733s | 5.036s | 0.005s | 5 | ✓ |
| 3 | For "Medical/Dental" loan purpose, what are the top 10 clien... | ✓ | 20.654s | 19.890s | 1.073s | 13.845s | 4.968s | 0.004s | 10 | ✓ |
| 4 | Who are the top publishers for the "Medical/Dental" loan pur... | ✓ | 6.404s | 5.655s | 1.481s | 4.169s | 0.000s | 0.005s | 0 | ✗ |

### Profitability / Margin Analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Which states are most profitable (highest margin dollars) fo... | ✓ | 18.116s | 17.125s | 1.538s | 10.412s | 5.170s | 0.005s | 10 | ✓ |
| 2 | Why do some states have unusually high margin per inquiry? | ✓ | 4.966s | 4.136s | 1.159s | 2.972s | 0.000s | 0.005s | 0 | ✗ |
| 3 | Show margin metrics (margin $, margin %, RPI, RPL) for publi... | ✓ | 5.263s | 4.455s | 1.403s | 3.047s | 0.000s | 0.005s | 0 | ✗ |

### Publisher Performance

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show top 10 publishers by revenue for a given month (e.g., M... | ✓ | 10.654s | 9.846s | 1.048s | 3.448s | 5.339s | 0.011s | 10 | ✓ |
| 2 | Show top 10 publishers by commission for a specific month. | ✓ | 4.741s | 3.940s | 1.336s | 2.600s | 0.000s | 0.004s | 0 | ✗ |
| 3 | Show top 10 publishers by media cost for a month. | ✓ | 9.723s | 8.796s | 0.924s | 2.675s | 5.192s | 0.005s | 10 | ✓ |
| 4 | Group publisher sub-accounts into top-level publishers, then... | ✓ | 9.561s | 8.828s | 1.117s | 2.772s | 4.935s | 0.004s | 10 | ✓ |
| 5 | Why is revenue inconsistent across publisher accounts? | ✓ | 38.195s | 37.453s | 1.293s | 30.743s | 5.412s | 0.005s | 10 | ✓ |
| 6 | Why is the RPI different across sub-accounts (e.g., Credible... | ✓ | 5.248s | 4.383s | 1.525s | 2.854s | 0.000s | 0.004s | 0 | ✗ |
| 7 | Show inquiries, revenue, and RPI by sub-account for a given ... | ✓ | 22.139s | 21.298s | 1.319s | 14.939s | 5.035s | 0.005s | 10 | ✓ |
| 8 | Break down revenue for a publisher by different client categ... | ✓ | 28.364s | 27.536s | 1.210s | 20.754s | 5.567s | 0.005s | 10 | ✓ |
| 9 | What are the top 5 publishers under each category by revenue... | ✓ | 4.594s | 3.819s | 1.168s | 2.646s | 0.000s | 0.005s | 0 | ✗ |
| 10 | Show injuries (inquiries), revenue, cost, RPI, margin $, mar... | ✓ | 5.177s | 4.338s | 1.321s | 3.012s | 0.000s | 0.005s | 0 | ✗ |
| 11 | Show the affiliate key when publisher name is missing. | ✓ | 148.360s | 147.562s | 0.754s | 146.803s | 0.000s | 0.005s | 0 | ✗ |
| 12 | Do you find duplicate classification in publisher metadata? | ✓ | 5.293s | 4.506s | 1.031s | 3.470s | 0.000s | 0.005s | 0 | ✗ |
| 13 | How many metadata records exist for a given publisher? | ✓ | 2.767s | 1.925s | 0.886s | 1.032s | 0.000s | 0.007s | 0 | ✗ |
| 14 | Which publishers generated at least $100K margin in April 20... | ✓ | 5.334s | 3.937s | 1.114s | 2.819s | 0.000s | 0.004s | 0 | ✗ |

### Revenue Insights

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-over-month revenue for all data. | ✓ | 12.710s | 11.980s | 1.042s | 4.668s | 6.265s | 0.005s | 12 | ✓ |
| 2 | Show month-over-month revenue for the last 13 months. | ✓ | 4.167s | 3.335s | 0.901s | 2.430s | 0.000s | 0.004s | 0 | ✗ |
| 3 | What is the revenue for Turndown for 2024 (month wise)? | ✓ | 24.745s | 23.898s | 1.318s | 22.576s | 0.000s | 0.004s | 0 | ✗ |
| 4 | What is the revenue for Turndown publisher category for 2024... | ✓ | 4.460s | 3.678s | 1.081s | 2.592s | 0.000s | 0.005s | 0 | ✗ |
| 5 | Show revenue month wise for all publisher categories for 202... | ✓ | 4.471s | 3.649s | 1.019s | 2.625s | 0.000s | 0.005s | 0 | ✗ |
| 6 | Show revenue month wise breakdown for all publisher categori... | ✓ | 4.451s | 3.659s | 1.064s | 2.590s | 0.000s | 0.005s | 0 | ✗ |
| 7 | For Apr '25, show inquiries, revenue, and RPI for top 10 pub... | ✓ | 12.520s | 11.758s | 1.341s | 10.413s | 0.000s | 0.004s | 0 | ✗ |
| 8 | Show revenue for Credible publishers in April 2025. | ✓ | 8.257s | 7.389s | 0.970s | 6.413s | 0.000s | 0.006s | 0 | ✗ |
| 9 | Get revenue for Turndown for May 2024. | ✓ | 15.515s | 14.661s | 1.606s | 13.051s | 0.000s | 0.004s | 0 | ✗ |
| 10 | Revenue for 23 June 2025. | ✓ | 3.954s | 3.127s | 0.893s | 2.228s | 0.000s | 0.006s | 0 | ✗ |
| 11 | Revenue for June 2023. | ✓ | 4.360s | 3.625s | 1.058s | 2.562s | 0.000s | 0.005s | 0 | ✗ |
| 12 | Revenue for October 2024 from Credible. | ✓ | 10.573s | 9.818s | 1.028s | 8.784s | 0.000s | 0.006s | 0 | ✗ |

### State / Geography Analytics

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show revenue by state for a specific month (e.g., June, Apri... | ✓ | 11.431s | 10.670s | 1.233s | 4.035s | 5.396s | 0.006s | 10 | ✓ |
| 2 | What are the most profitable states for debt consolidation l... | ✓ | 20.696s | 19.782s | 1.133s | 12.992s | 5.652s | 0.005s | 5 | ✓ |
| 3 | What are the most profitable geographic states for the last ... | ✓ | 19.676s | 18.917s | 1.249s | 12.531s | 5.132s | 0.005s | 5 | ✓ |
| 4 | Show top 10 states by revenue for a specific month. | ✓ | 31.826s | 30.981s | 0.895s | 25.084s | 4.996s | 0.006s | 10 | ✓ |
| 5 | For Q2 2025, which states were the most profitable? | ✓ | 15.930s | 15.110s | 1.780s | 13.325s | 0.000s | 0.005s | 0 | ✗ |
| 6 | For Q2 2025, which states were the least profitable? | ✓ | 15.821s | 15.082s | 1.623s | 13.455s | 0.000s | 0.004s | 0 | ✗ |
| 7 | Which states have the lowest margin percentage? | ✓ | 3.686s | 2.964s | 0.777s | 2.182s | 0.000s | 0.005s | 0 | ✗ |
| 8 | Show revenue breakdown by client for a specific state (e.g.,... | ✓ | 18.867s | 17.977s | 1.362s | 10.944s | 5.667s | 0.004s | 10 | ✓ |

## Detailed Results

### CPI, Conversion, and Cost Metrics

#### 1. What is the CPI for Turndown for 2024 and 2025?

- **Status:** Success
- **Duration:** 18.481s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.708s
  - Metadata: 1.354s
  - Query Execution: 16.349s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 549 bytes

#### 2. Get form submit-rates for turndown/marketing for a given year.

- **Status:** Success
- **Duration:** 20.226s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.475s
  - Metadata: 1.276s
  - Query Execution: 18.193s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 894 bytes

#### 3. Show whether conversions explain a revenue drop for a given month.

- **Status:** Success
- **Duration:** 4.490s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.626s
  - Metadata: 1.064s
  - Query Execution: 2.558s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1763 bytes

### Client-Level Performance

#### 1. Which lenders generated the most revenue for specific publishers?

- **Status:** Success
- **Duration:** 12.960s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 12.158s
  - Metadata: 1.001s
  - Query Execution: 5.988s
  - Visualization: 5.164s
  - Overhead: 0.005s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4926 bytes

#### 2. For selected lenders, show revenue breakdown by loan purpose.

- **Status:** Success
- **Duration:** 12.315s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.492s
  - Metadata: 0.948s
  - Query Execution: 5.372s
  - Visualization: 5.166s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2120 bytes

#### 3. For selected lenders, break down revenue by publisher.

- **Status:** Success
- **Duration:** 24.763s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 23.956s
  - Metadata: 0.931s
  - Query Execution: 17.857s
  - Visualization: 5.162s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1770 bytes

#### 4. What client types are available?

- **Status:** Success
- **Duration:** 15.481s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 14.655s
  - Metadata: 0.773s
  - Query Execution: 9.524s
  - Visualization: 4.353s
  - Overhead: 0.005s
- **Row Count:** 38
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3133 bytes

#### 5. What are the different client groupings used?

- **Status:** Success
- **Duration:** 8.549s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.742s
  - Metadata: 0.796s
  - Query Execution: 2.623s
  - Visualization: 4.318s
  - Overhead: 0.005s
- **Row Count:** 53
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 5789 bytes

### Data Dictionary / Metadata Questions

#### 1. What dimensions are available in this data source?

- **Status:** Failed
- **Error:** No data received

#### 2. What measures exist in this data source?

- **Status:** Success
- **Duration:** 6.427s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.546s
  - Metadata: 1.336s
  - Query Execution: 4.206s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1890 bytes

#### 3. What is the database start date and end date?

- **Status:** Success
- **Duration:** 21.365s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 20.433s
  - Metadata: 1.118s
  - Query Execution: 15.867s
  - Visualization: 3.442s
  - Overhead: 0.006s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2631 bytes

### Filtering / Data Logic Questions

#### 1. Don't apply true inquiry filters when calculating certain metrics.

- **Status:** Success
- **Duration:** 8.240s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.402s
  - Metadata: 3.020s
  - Query Execution: 4.377s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 5648 bytes

#### 2. Why were certain publishers grouped together?

- **Status:** Success
- **Duration:** 4.584s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.806s
  - Metadata: 2.124s
  - Query Execution: 1.678s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2867 bytes

#### 3. What logic was used to group specific publisher accounts?

- **Status:** Success
- **Duration:** 67.704s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 66.880s
  - Metadata: 1.296s
  - Query Execution: 60.486s
  - Visualization: 5.092s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3436 bytes

#### 4. Why is the RPI or revenue inconsistent between two similar queries?

- **Status:** Success
- **Duration:** 4.993s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.191s
  - Metadata: 1.516s
  - Query Execution: 2.671s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2041 bytes

### Inquiry / Click / Lead Metrics

#### 1. How many true inquiries were recorded on a specific date?

- **Status:** Success
- **Duration:** 2.987s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.148s
  - Metadata: 0.897s
  - Query Execution: 1.246s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 790 bytes

#### 2. What publisher generated the truest inquiries on a specific date?

- **Status:** Success
- **Duration:** 4.622s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.782s
  - Metadata: 1.220s
  - Query Execution: 2.558s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1655 bytes

#### 3. How many clicks were recorded on a specific date?

- **Status:** Success
- **Duration:** 13.842s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 12.988s
  - Metadata: 0.830s
  - Query Execution: 9.821s
  - Visualization: 2.332s
  - Overhead: 0.005s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1886 bytes

#### 4. Which client generated the most clicks on a specific date?

- **Status:** Success
- **Duration:** 4.626s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.704s
  - Metadata: 1.185s
  - Query Execution: 2.515s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1517 bytes

#### 5. Which lender client generated the most clicks in a given month?

- **Status:** Success
- **Duration:** 1.740s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.966s
  - Metadata: 0.962s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 856 bytes

#### 6. What was their click-through rate (CTR)?

- **Status:** Success
- **Duration:** 8.135s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.424s
  - Metadata: 1.078s
  - Query Execution: 2.900s
  - Visualization: 3.442s
  - Overhead: 0.004s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2232 bytes

#### 7. Did these clients have higher CTR in the prior month?

- **Status:** Success
- **Duration:** 4.587s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.744s
  - Metadata: 0.991s
  - Query Execution: 2.748s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1557 bytes

#### 8. What publishers contributed the most to the CTR increase?

- **Status:** Success
- **Duration:** 4.308s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.496s
  - Metadata: 0.988s
  - Query Execution: 2.502s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1589 bytes

#### 9. Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).

- **Status:** Success
- **Duration:** 2.029s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 1.164s
  - Metadata: 1.148s
  - Query Execution: 0.009s
  - Visualization: 0.000s
  - Overhead: 0.007s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 838 bytes

#### 10. Has any publisher stopped producing shipped leads this month compared to earlier in the year?

- **Status:** Success
- **Duration:** 42.821s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 42.113s
  - Metadata: 1.416s
  - Query Execution: 28.706s
  - Visualization: 11.985s
  - Overhead: 0.006s
- **Row Count:** 100
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 18030 bytes

#### 11. Compare shipped leads between two months.

- **Status:** Success
- **Duration:** 11.149s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 10.381s
  - Metadata: 1.237s
  - Query Execution: 5.355s
  - Visualization: 3.783s
  - Overhead: 0.006s
- **Row Count:** 2
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3296 bytes

#### 12. What client had the most shipped leads in a month?

- **Status:** Success
- **Duration:** 10.046s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 9.305s
  - Metadata: 1.275s
  - Query Execution: 3.946s
  - Visualization: 4.079s
  - Overhead: 0.005s
- **Row Count:** 1
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2764 bytes

#### 13. Which client had the largest percentage increase in shipped leads month-to-month?

- **Status:** Success
- **Duration:** 6.079s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.248s
  - Metadata: 2.047s
  - Query Execution: 3.195s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 3124 bytes

### Loan Purpose Insights

#### 1. What are the most profitable loan purposes for the last 6 months?

- **Status:** Success
- **Duration:** 21.645s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 20.845s
  - Metadata: 1.296s
  - Query Execution: 13.467s
  - Visualization: 6.078s
  - Overhead: 0.004s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2548 bytes

#### 2. For the first three months of 2025, what loan purposes were the most profitable?

- **Status:** Success
- **Duration:** 25.944s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 25.130s
  - Metadata: 1.356s
  - Query Execution: 18.733s
  - Visualization: 5.036s
  - Overhead: 0.005s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2678 bytes

#### 3. For "Medical/Dental" loan purpose, what are the top 10 clients by revenue & shipped leads?

- **Status:** Success
- **Duration:** 20.654s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.890s
  - Metadata: 1.073s
  - Query Execution: 13.845s
  - Visualization: 4.968s
  - Overhead: 0.004s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2214 bytes

#### 4. Who are the top publishers for the "Medical/Dental" loan purpose?

- **Status:** Success
- **Duration:** 6.404s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 5.655s
  - Metadata: 1.481s
  - Query Execution: 4.169s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2021 bytes

### Profitability / Margin Analysis

#### 1. Which states are most profitable (highest margin dollars) for a given month?

- **Status:** Success
- **Duration:** 18.116s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.125s
  - Metadata: 1.538s
  - Query Execution: 10.412s
  - Visualization: 5.170s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3286 bytes

#### 2. Why do some states have unusually high margin per inquiry?

- **Status:** Success
- **Duration:** 4.966s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.136s
  - Metadata: 1.159s
  - Query Execution: 2.972s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1945 bytes

#### 3. Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.

- **Status:** Success
- **Duration:** 5.263s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.455s
  - Metadata: 1.403s
  - Query Execution: 3.047s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2495 bytes

### Publisher Performance

#### 1. Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).

- **Status:** Success
- **Duration:** 10.654s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 9.846s
  - Metadata: 1.048s
  - Query Execution: 3.448s
  - Visualization: 5.339s
  - Overhead: 0.011s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1876 bytes

#### 2. Show top 10 publishers by commission for a specific month.

- **Status:** Success
- **Duration:** 4.741s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.940s
  - Metadata: 1.336s
  - Query Execution: 2.600s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1941 bytes

#### 3. Show top 10 publishers by media cost for a month.

- **Status:** Success
- **Duration:** 9.723s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.796s
  - Metadata: 0.924s
  - Query Execution: 2.675s
  - Visualization: 5.192s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2260 bytes

#### 4. Group publisher sub-accounts into top-level publishers, then show top 10.

- **Status:** Success
- **Duration:** 9.561s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 8.828s
  - Metadata: 1.117s
  - Query Execution: 2.772s
  - Visualization: 4.935s
  - Overhead: 0.004s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2016 bytes

#### 5. Why is revenue inconsistent across publisher accounts?

- **Status:** Success
- **Duration:** 38.195s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 37.453s
  - Metadata: 1.293s
  - Query Execution: 30.743s
  - Visualization: 5.412s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4172 bytes

#### 6. Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?

- **Status:** Success
- **Duration:** 5.248s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.383s
  - Metadata: 1.525s
  - Query Execution: 2.854s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2395 bytes

#### 7. Show inquiries, revenue, and RPI by sub-account for a given publisher.

- **Status:** Success
- **Duration:** 22.139s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 21.298s
  - Metadata: 1.319s
  - Query Execution: 14.939s
  - Visualization: 5.035s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 3135 bytes

#### 8. Break down revenue for a publisher by different client categories.

- **Status:** Success
- **Duration:** 28.364s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 27.536s
  - Metadata: 1.210s
  - Query Execution: 20.754s
  - Visualization: 5.567s
  - Overhead: 0.005s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2675 bytes

#### 9. What are the top 5 publishers under each category by revenue?

- **Status:** Success
- **Duration:** 4.594s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.819s
  - Metadata: 1.168s
  - Query Execution: 2.646s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1655 bytes

#### 10. Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.

- **Status:** Success
- **Duration:** 5.177s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.338s
  - Metadata: 1.321s
  - Query Execution: 3.012s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 2312 bytes

#### 11. Show the affiliate key when publisher name is missing.

- **Status:** Success
- **Duration:** 148.360s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 147.562s
  - Metadata: 0.754s
  - Query Execution: 146.803s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 543 bytes

#### 12. Do you find duplicate classification in publisher metadata?

- **Status:** Success
- **Duration:** 5.293s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 4.506s
  - Metadata: 1.031s
  - Query Execution: 3.470s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1207 bytes

#### 13. How many metadata records exist for a given publisher?

- **Status:** Success
- **Duration:** 2.767s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 1.925s
  - Metadata: 0.886s
  - Query Execution: 1.032s
  - Visualization: 0.000s
  - Overhead: 0.007s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 817 bytes

#### 14. Which publishers generated at least $100K margin in April 2025?

- **Status:** Success
- **Duration:** 5.334s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.937s
  - Metadata: 1.114s
  - Query Execution: 2.819s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1663 bytes

### Revenue Insights

#### 1. Show month-over-month revenue for all data.

- **Status:** Success
- **Duration:** 12.710s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.980s
  - Metadata: 1.042s
  - Query Execution: 4.668s
  - Visualization: 6.265s
  - Overhead: 0.005s
- **Row Count:** 12
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1513 bytes

#### 2. Show month-over-month revenue for the last 13 months.

- **Status:** Success
- **Duration:** 4.167s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.335s
  - Metadata: 0.901s
  - Query Execution: 2.430s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1483 bytes

#### 3. What is the revenue for Turndown for 2024 (month wise)?

- **Status:** Success
- **Duration:** 24.745s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 23.898s
  - Metadata: 1.318s
  - Query Execution: 22.576s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 736 bytes

#### 4. What is the revenue for Turndown publisher category for 2024 month wise?

- **Status:** Success
- **Duration:** 4.460s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.678s
  - Metadata: 1.081s
  - Query Execution: 2.592s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1430 bytes

#### 5. Show revenue month wise for all publisher categories for 2024.

- **Status:** Success
- **Duration:** 4.471s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.649s
  - Metadata: 1.019s
  - Query Execution: 2.625s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1751 bytes

#### 6. Show revenue month wise breakdown for all publisher categories for the entire dataset.

- **Status:** Success
- **Duration:** 4.451s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.659s
  - Metadata: 1.064s
  - Query Execution: 2.590s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1669 bytes

#### 7. For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.

- **Status:** Success
- **Duration:** 12.520s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 11.758s
  - Metadata: 1.341s
  - Query Execution: 10.413s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 872 bytes

#### 8. Show revenue for Credible publishers in April 2025.

- **Status:** Success
- **Duration:** 8.257s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 7.389s
  - Metadata: 0.970s
  - Query Execution: 6.413s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 760 bytes

#### 9. Get revenue for Turndown for May 2024.

- **Status:** Success
- **Duration:** 15.515s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 14.661s
  - Metadata: 1.606s
  - Query Execution: 13.051s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 790 bytes

#### 10. Revenue for 23 June 2025.

- **Status:** Success
- **Duration:** 3.954s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.127s
  - Metadata: 0.893s
  - Query Execution: 2.228s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1027 bytes

#### 11. Revenue for June 2023.

- **Status:** Success
- **Duration:** 4.360s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 3.625s
  - Metadata: 1.058s
  - Query Execution: 2.562s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1665 bytes

#### 12. Revenue for October 2024 from Credible.

- **Status:** Success
- **Duration:** 10.573s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 9.818s
  - Metadata: 1.028s
  - Query Execution: 8.784s
  - Visualization: 0.000s
  - Overhead: 0.006s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 641 bytes

### State / Geography Analytics

#### 1. Show revenue by state for a specific month (e.g., June, April).

- **Status:** Success
- **Duration:** 11.431s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 10.670s
  - Metadata: 1.233s
  - Query Execution: 4.035s
  - Visualization: 5.396s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1665 bytes

#### 2. What are the most profitable states for debt consolidation loans?

- **Status:** Success
- **Duration:** 20.696s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 19.782s
  - Metadata: 1.133s
  - Query Execution: 12.992s
  - Visualization: 5.652s
  - Overhead: 0.005s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1940 bytes

#### 3. What are the most profitable geographic states for the last 6 months?

- **Status:** Success
- **Duration:** 19.676s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 18.917s
  - Metadata: 1.249s
  - Query Execution: 12.531s
  - Visualization: 5.132s
  - Overhead: 0.005s
- **Row Count:** 5
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 2290 bytes

#### 4. Show top 10 states by revenue for a specific month.

- **Status:** Success
- **Duration:** 31.826s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 30.981s
  - Metadata: 0.895s
  - Query Execution: 25.084s
  - Visualization: 4.996s
  - Overhead: 0.006s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 4003 bytes

#### 5. For Q2 2025, which states were the most profitable?

- **Status:** Success
- **Duration:** 15.930s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 15.110s
  - Metadata: 1.780s
  - Query Execution: 13.325s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1016 bytes

#### 6. For Q2 2025, which states were the least profitable?

- **Status:** Success
- **Duration:** 15.821s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 15.082s
  - Metadata: 1.623s
  - Query Execution: 13.455s
  - Visualization: 0.000s
  - Overhead: 0.004s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1053 bytes

#### 7. Which states have the lowest margin percentage?

- **Status:** Success
- **Duration:** 3.686s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 2.964s
  - Metadata: 0.777s
  - Query Execution: 2.182s
  - Visualization: 0.000s
  - Overhead: 0.005s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 968 bytes

#### 8. Show revenue breakdown by client for a specific state (e.g., MS).

- **Status:** Success
- **Duration:** 18.867s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 17.977s
  - Metadata: 1.362s
  - Query Execution: 10.944s
  - Visualization: 5.667s
  - Overhead: 0.004s
- **Row Count:** 10
- **Has Visualization:** True
- **Has Query:** True
- **Response Size:** 1774 bytes

