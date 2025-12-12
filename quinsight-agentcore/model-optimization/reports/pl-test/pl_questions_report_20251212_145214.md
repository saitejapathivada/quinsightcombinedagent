# Personal Loan (PL) Questions Test Report

**Priority:** priority1
**Test Date:** 2025-12-12 14:52:14
**Total Questions:** 45

## Model Configuration

- **supervisor**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **metadata**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **sql_generation**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **sql_authorization**: `us.meta.llama4-scout-17b-instruct-v1:0`
- **visualization**: `us.meta.llama4-scout-17b-instruct-v1:0`

## Summary Statistics

- **Success Rate:** 45/45 (100.0%)
- **Average Duration:** 1.953s
- **Min Duration:** 0.934s
- **Max Duration:** 14.169s
- **CloudWatch Timings Extracted:** 35/45

## Average Component Timings (ACTUAL from CloudWatch)

- **Total Time:** 0.306s
- **Metadata Time:** 0.303s (99.2%)
- **Query Execution Time:** 0.000s (0.0%)
- **Visualization Time:** 0.000s (0.0%)
- **Overhead:** 0.003s (0.8%)

## Results by Category

### "Tell me about the data / capabilities" style prompts

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | What tables do you have access to, what is their structure, ... | ✓ | 1.045s | 0.295s | 0.292s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | What vendors/publishers are present in the database, and who... | ✓ | 1.074s | 1.074s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | What measures and KPIs can you provide (e.g., inquiries, tru... | ✓ | 0.983s | 0.983s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | Based on the data and metrics you have, what types of questi... | ✓ | 1.161s | 1.161s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Client / lender performance and RPL / RPI

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | For the last 3 months, who are the top 5 lender clients by r... | ✓ | 1.187s | 0.329s | 0.327s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 2 | For May 2025, which lenders have the highest revenue per cli... | ✓ | 1.117s | 0.291s | 0.289s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | For March 2024 through December 2024, show revenue by lender... | ✓ | 1.038s | 0.267s | 0.265s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | For Q2 2025, show the top 5 lender clients by revenue in the... | ✓ | 1.084s | 0.389s | 0.386s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 5 | For May 2025, show revenue by client with RPL and margin %, ... | ✓ | 0.999s | 0.389s | 0.386s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Demographics, conversion, and "stop buying" optimization

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | For April and May 2025, which demographic segments (e.g., in... | ✓ | 1.136s | 0.295s | 0.292s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | For May 2025, find the combination of two demographic variab... | ✓ | 1.044s | 0.292s | 0.289s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | For the last 4–6 months, identify a segment of leads (by dem... | ✓ | 1.074s | 0.292s | 0.289s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | For Payoff as a client, which demographic segments of traffi... | ✓ | 0.986s | 0.277s | 0.274s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 5 | For BrightMoney_PLDP, analyze revenue, true inquiries, RPI, ... | ✓ | 1.320s | 0.388s | 0.386s | 0.000s | 0.000s | 0.002s | 0 | ✗ |

### Funnel metrics: clicks, CTR, form submit, pass rate

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | On June 22, 2025, how many true inquiries and clicks did we ... | ✓ | 1.047s | 0.388s | 0.386s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 2 | Show form submit rate and pass rate by publisher category (M... | ✓ | 1.122s | 1.122s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | For the last 3 months, which lenders have the best click-to-... | ✓ | 1.022s | 1.022s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | For the period March 2024 through October 2024, list the pub... | ✓ | 14.026s | 14.026s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Geo / state and loan-purpose profitability

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | For May and June 2025, show the top 10 states by media margi... | ✓ | 0.983s | 0.286s | 0.283s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | For Q2 2025, which states were the most profitable and which... | ✓ | 1.017s | 0.285s | 0.283s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | For April 2025, which states were the most profitable by med... | ✓ | 14.123s | 0.285s | 0.283s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | Show revenue by state for June 2025, and identify the top 10... | ✓ | 1.036s | 0.292s | 0.289s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 5 | For the last 6 months, which loan purposes are the most prof... | ✓ | 1.076s | 0.278s | 0.275s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Month-over-month / time-series revenue & KPIs

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | For the last 13 months, show month-over-month inquiries, rev... | ✓ | 1.109s | 0.297s | 0.295s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 2 | Show revenue for this month, last month, this week, the past... | ✓ | 1.095s | 0.283s | 0.281s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | Show month-over-month revenue for all data, but only for the... | ✓ | 1.065s | 0.291s | 0.288s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 4 | Show the last 3 months of revenue, and compare them to the s... | ✓ | 1.093s | 0.277s | 0.275s | 0.000s | 0.000s | 0.002s | 0 | ✗ |

### Negative margin and payout-model analysis

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | For May 2025, find publishers with significant revenue but n... | ✓ | 0.934s | 0.280s | 0.277s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | For publishers with negative media margin in May 2025, which... | ✓ | 1.098s | 1.098s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 3 | For the last 13 months, excluding any partial months, analyz... | ✓ | 1.087s | 1.087s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 4 | For leads passed to Solution Center in the last 4 months, ho... | ✓ | 1.149s | 1.149s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |

### Publisher metadata & data-quality questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | In the publisher metadata, ensure there is only one record p... | ✓ | 1.042s | 1.042s* | 0.000s | 0.000s | 0.000s | 0.000s | 0 | ✗ |
| 2 | Show all available dimensions and measures in this data sour... | ✓ | 1.071s | 0.295s | 0.293s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | List all columns that contain the word 'credit', and explain... | ✓ | 1.054s | 0.295s | 0.293s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | In publisher metadata and reporting data, are there any publ... | ✓ | 0.987s | 0.295s | 0.292s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

### Publisher performance, rollups, and "top N" questions

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | For April 2025, show the top 10 publishers by revenue, rolli... | ✓ | 1.118s | 0.296s | 0.293s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 2 | For June 2025, show the top 10 publishers by revenue with in... | ✓ | 1.129s | 0.294s | 0.291s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 3 | For June 2025, show the top 10 publishers by *commission pai... | ✓ | 1.071s | 0.287s | 0.285s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | For the entire dataset, show the top 5 publishers under each... | ✓ | 1.456s | 0.346s | 0.343s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 5 | Which publisher has generated the highest total revenue to d... | ✓ | 1.079s | 0.362s | 0.359s | 0.000s | 0.000s | 0.003s | 0 | ✗ |
| 6 | For Credible as a publisher, show revenue, inquiries, RPI, a... | ✓ | 0.977s | 0.282s | 0.280s | 0.000s | 0.000s | 0.002s | 0 | ✗ |

### Turndown, marketing & internal categories

| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |
|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|
| 1 | Show month-wise revenue and CPI for the Turndown publisher c... | ✓ | 14.169s | 0.282s | 0.280s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 2 | For 2024 and 2025, what is the CPI for the Turndown category... | ✓ | 1.169s | 0.288s | 0.286s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 3 | For 2024, show the form submit rate (form submits / inquirie... | ✓ | 1.141s | 0.308s | 0.306s | 0.000s | 0.000s | 0.002s | 0 | ✗ |
| 4 | For July through October 2024, show form submit rates for Tu... | ✓ | 1.097s | 0.327s | 0.324s | 0.000s | 0.000s | 0.003s | 0 | ✗ |

## Detailed Results

### "Tell me about the data / capabilities" style prompts

#### 1. What tables do you have access to, what is their structure, and what is the overall date range of data available in this environment?

- **Status:** Success
- **Duration:** 1.045s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1275 bytes

#### 2. What vendors/publishers are present in the database, and who are the biggest clients and publishers for personal loans by revenue?

- **Status:** Success
- **Duration:** 1.074s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1272 bytes

#### 3. What measures and KPIs can you provide (e.g., inquiries, true inquiries, clicks, shipped leads, revenue, media cost, margin $, margin %, RPI, RPL, CPI, RPC, CTR, etc.)?

- **Status:** Success
- **Duration:** 0.983s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1310 bytes

#### 4. Based on the data and metrics you have, what types of questions and analyses are you best suited to answer for the personal loans business?

- **Status:** Success
- **Duration:** 1.161s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1281 bytes

### Client / lender performance and RPL / RPI

#### 1. For the last 3 months, who are the top 5 lender clients by revenue, and what are their inquiries, shipped leads, RPL, and RPI?

- **Status:** Success
- **Duration:** 1.187s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.329s
  - Metadata: 0.327s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1268 bytes

#### 2. For May 2025, which lenders have the highest revenue per click (RPC), and how do their click-to-loan conversion rates compare to other lenders?

- **Status:** Success
- **Duration:** 1.117s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.291s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1285 bytes

#### 3. For March 2024 through December 2024, show revenue by lender, and list the top lenders by RPL; identify the top 2 lenders with the highest RPL.

- **Status:** Success
- **Duration:** 1.038s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.267s
  - Metadata: 0.265s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1285 bytes

#### 4. For Q2 2025, show the top 5 lender clients by revenue in the 'Medical/Dental' loan purpose, with shipped leads and RPL.

- **Status:** Success
- **Duration:** 1.084s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.389s
  - Metadata: 0.386s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1261 bytes

#### 5. For May 2025, show revenue by client with RPL and margin %, and highlight any clients whose payouts (RPL) may have dropped compared to April 2025.

- **Status:** Success
- **Duration:** 0.999s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.389s
  - Metadata: 0.386s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1288 bytes

### Demographics, conversion, and "stop buying" optimization

#### 1. For April and May 2025, which demographic segments (e.g., income bucket, credit score range, age bucket, home ownership) have the highest conversion rates, and which segments have negative media margin?

- **Status:** Success
- **Duration:** 1.136s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1344 bytes

#### 2. For May 2025, find the combination of two demographic variables that gives the highest probability a consumer will *not* convert, and estimate how much media margin we could gain if we stopped buying that segment.

- **Status:** Success
- **Duration:** 1.044s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.292s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1355 bytes

#### 3. For the last 4–6 months, identify a segment of leads (by demographics and/or publisher) where stopping spend would cut more cost than revenue, and simulate the impact on total media margin and top-line revenue.

- **Status:** Success
- **Duration:** 1.074s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.292s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1357 bytes

#### 4. For Payoff as a client, which demographic segments of traffic are we sending that are not turning into shipped leads, and which other clients are successfully monetizing similar segments?

- **Status:** Success
- **Duration:** 0.986s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.274s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1329 bytes

#### 5. For BrightMoney_PLDP, analyze revenue, true inquiries, RPI, and margin by income bucket, age bucket, and credit score range for the last 6 months, and identify which demographic features are most predictive of revenue.

- **Status:** Success
- **Duration:** 1.320s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.388s
  - Metadata: 0.386s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1360 bytes

### Funnel metrics: clicks, CTR, form submit, pass rate

#### 1. On June 22, 2025, how many true inquiries and clicks did we have, which publishers and clients generated the most clicks, and what was the click-through rate and conversion rate by client?

- **Status:** Success
- **Duration:** 1.047s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.388s
  - Metadata: 0.386s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1330 bytes

#### 2. Show form submit rate and pass rate by publisher category (Marketing, Internal, Turndown, etc.) for 2024 and for the most recent 3 months.

- **Status:** Success
- **Duration:** 1.122s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1280 bytes

#### 3. For the last 3 months, which lenders have the best click-to-loan rates, and how do their revenue per click and RPI compare to other lenders?

- **Status:** Success
- **Duration:** 1.022s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1282 bytes

#### 4. For the period March 2024 through October 2024, list the publishers with the highest pass rates (pass rate = sum(crm_is_passed) / sum(true inquiries)) and show their inquiries, passes, revenue, and media margin.

- **Status:** Success
- **Duration:** 14.026s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1353 bytes

### Geo / state and loan-purpose profitability

#### 1. For May and June 2025, show the top 10 states by media margin $ and margin %, and within those states, show revenue and margin by loan purpose.

- **Status:** Success
- **Duration:** 0.983s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.286s
  - Metadata: 0.283s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1285 bytes

#### 2. For Q2 2025, which states were the most profitable and which were the least profitable by media margin %? For each of those states, show true inquiries, revenue, lender revenue, total revenue, RPI, and RPL.

- **Status:** Success
- **Duration:** 1.017s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.285s
  - Metadata: 0.283s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1348 bytes

#### 3. For April 2025, which states were the most profitable by media margin $, and which states had unusually high media margin per inquiry?

- **Status:** Success
- **Duration:** 14.123s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.285s
  - Metadata: 0.283s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1276 bytes

#### 4. Show revenue by state for June 2025, and identify the top 10 states by revenue and by media margin.

- **Status:** Success
- **Duration:** 1.036s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.292s
  - Metadata: 0.289s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1241 bytes

#### 5. For the last 6 months, which loan purposes are the most profitable (by media margin $ and margin %) and which are the least profitable?

- **Status:** Success
- **Duration:** 1.076s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.278s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1277 bytes

### Month-over-month / time-series revenue & KPIs

#### 1. For the last 13 months, show month-over-month inquiries, revenue, media margin %, and RPI for all data, and highlight any months with a noticeable drop in revenue or RPI.

- **Status:** Success
- **Duration:** 1.109s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.297s
  - Metadata: 0.295s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1312 bytes

#### 2. Show revenue for this month, last month, this week, the past 4 weeks, and the past 3 months, all in one table.

- **Status:** Success
- **Duration:** 1.095s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.283s
  - Metadata: 0.281s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1252 bytes

#### 3. Show month-over-month revenue for all data, but only for the most recent 13 months.

- **Status:** Success
- **Duration:** 1.065s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.291s
  - Metadata: 0.288s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1225 bytes

#### 4. Show the last 3 months of revenue, and compare them to the same 3 months in the prior year (year-over-year).

- **Status:** Success
- **Duration:** 1.093s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.277s
  - Metadata: 0.275s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1250 bytes

### Negative margin and payout-model analysis

#### 1. For May 2025, find publishers with significant revenue but negative media margin %, and show their payout model (comm_publisher_type), CPA assumptions, and simulated media margin if CPAs were adjusted to achieve at least 30% margin.

- **Status:** Success
- **Duration:** 0.934s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.280s
  - Metadata: 0.277s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1374 bytes

#### 2. For publishers with negative media margin in May 2025, which demographic dimensions (income bucket, debt amount, credit score, home ownership, etc.) are driving the losses?

- **Status:** Success
- **Duration:** 1.098s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1314 bytes

#### 3. For the last 13 months, excluding any partial months, analyze whether network revenue is shrinking and quantify how much of that is due to margin degradation vs volume decline.

- **Status:** Success
- **Duration:** 1.087s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1318 bytes

#### 4. For leads passed to Solution Center in the last 4 months, how much media margin did we generate, and is it worth continuing to buy low-debt leads given their margin performance?

- **Status:** Success
- **Duration:** 1.149s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1319 bytes

### Publisher metadata & data-quality questions

#### 1. In the publisher metadata, ensure there is only one record per publisher; list any publishers (e.g., Upgrade_AM1_PL) that have duplicate metadata entries.

- **Status:** Success
- **Duration:** 1.042s
- **Component Timings:** CloudWatch extraction failed (no timings available)
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1296 bytes

#### 2. Show all available dimensions and measures in this data source, including any metadata about publisher payout models, client types, product types, and credit score columns.

- **Status:** Success
- **Duration:** 1.071s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.293s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1314 bytes

#### 3. List all columns that contain the word 'credit', and explain which column (e.g., credit_ranges_master / credit score rating) should be used when answering questions about credit segments.

- **Status:** Success
- **Duration:** 1.054s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.293s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1329 bytes

#### 4. In publisher metadata and reporting data, are there any publishers where the name is null while revenue is significant (e.g., a row with ~$3.9M revenue)? Show those records with affiliate keys to investigate.

- **Status:** Success
- **Duration:** 0.987s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.295s
  - Metadata: 0.292s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1350 bytes

### Publisher performance, rollups, and "top N" questions

#### 1. For April 2025, show the top 10 publishers by revenue, rolling up sub-accounts into top-level publishers, and include inquiries, revenue, media cost, RPI, RPL, CPI, and media margin %.

- **Status:** Success
- **Duration:** 1.118s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.296s
  - Metadata: 0.293s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1326 bytes

#### 2. For June 2025, show the top 10 publishers by revenue with inquiries, revenue, cost, RPI, media margin $, and margin %; roll up publisher sub-accounts into a single publisher where applicable.

- **Status:** Success
- **Duration:** 1.129s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.294s
  - Metadata: 0.291s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1333 bytes

#### 3. For June 2025, show the top 10 publishers by *commission paid* and also the top 10 by *media cost*, along with inquiries, revenue, RPI, CPI, and media margin %.

- **Status:** Success
- **Duration:** 1.071s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.287s
  - Metadata: 0.285s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1302 bytes

#### 4. For the entire dataset, show the top 5 publishers under each publisher category by revenue, and include their inquiries, revenue, and RPI.

- **Status:** Success
- **Duration:** 1.456s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.346s
  - Metadata: 0.343s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1280 bytes

#### 5. Which publisher has generated the highest total revenue to date across all time in the dataset?

- **Status:** Success
- **Duration:** 1.079s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.362s
  - Metadata: 0.359s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1237 bytes

#### 6. For Credible as a publisher, show revenue, inquiries, RPI, and CPI by sub-account for the last 3 months, and explain why RPI differs so much across Credible's sub-accounts.

- **Status:** Success
- **Duration:** 0.977s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.282s
  - Metadata: 0.280s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1314 bytes

### Turndown, marketing & internal categories

#### 1. Show month-wise revenue and CPI for the Turndown publisher category for 2024, and compare the same metrics against Marketing and Internal categories.

- **Status:** Success
- **Duration:** 14.169s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.282s
  - Metadata: 0.280s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1291 bytes

#### 2. For 2024 and 2025, what is the CPI for the Turndown category, and how does it compare to Marketing and Internal?

- **Status:** Success
- **Duration:** 1.169s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.288s
  - Metadata: 0.286s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1254 bytes

#### 3. For 2024, show the form submit rate (form submits / inquiries) for Turndown and Marketing publisher types.

- **Status:** Success
- **Duration:** 1.141s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.308s
  - Metadata: 0.306s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.002s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1248 bytes

#### 4. For July through October 2024, show form submit rates for Turndown publishers month-by-month.

- **Status:** Success
- **Duration:** 1.097s
- **Component Timings (ACTUAL from CloudWatch):**
  - Total: 0.327s
  - Metadata: 0.324s
  - Query Execution: 0.000s
  - Visualization: 0.000s
  - Overhead: 0.003s
- **Row Count:** 0
- **Has Visualization:** False
- **Has Query:** True
- **Response Size:** 1235 bytes

