# Model Combination Test Report: Priority PRIORITY5

**Generated**: 2025-12-11 11:34:49

## Model Configuration

| Component | Model ID |
|-----------|----------|
| Supervisor | `anthropic.claude-3-haiku-20240307-v1:0` |
| Metadata | `anthropic.claude-3-haiku-20240307-v1:0` |
| SQL Generation | `mistral.mixtral-8x7b-instruct-v0:1` |
| SQL Authorization | `mistral.mixtral-8x7b-instruct-v0:1` |
| Visualization | `mistral.mixtral-8x7b-instruct-v0:1` |

## Test Summary

### FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 10.35s
- **Min Duration**: 5.56s
- **Max Duration**: 25.95s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 12.42s
- **Min Duration**: 6.47s
- **Max Duration**: 27.33s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 8.748s | 3.294s | 5.453s | 0.001s | ✅ CloudWatch |
| Revenue last month | 6.766s | 1.505s | 5.260s | 0.001s | ✅ CloudWatch |
| Revenue this week | 4.820s | 1.474s | 3.345s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.374s | 1.494s | 5.879s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.520s | 1.480s | 5.039s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 25.191s | 1.527s | 23.664s | 0.000s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 7.125s | 1.578s | 5.547s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 10.118s | 1.569s | 8.549s | 0.000s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.740s
- Visualization: 7.842s
- Overhead: 0.001s
- **Total Average**: 9.583s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 0.984s
- QueryExec Agent: 3.167s
- Visualization: 6.246s
- Overhead: 0.002s
- **Total Average**: 10.399s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 9.51s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,081 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 3.294s (includes DynamoDB lookup + query execution)
- Visualization: 5.453s
- Overhead: 0.001s
- **Total**: 8.748s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.50s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,843 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.505s (includes DynamoDB lookup + query execution)
- Visualization: 5.260s
- Overhead: 0.001s
- **Total**: 6.766s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 5.56s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,651 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.474s (includes DynamoDB lookup + query execution)
- Visualization: 3.345s
- Overhead: 0.001s
- **Total**: 4.820s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.16s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,111 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.494s (includes DynamoDB lookup + query execution)
- Visualization: 5.879s
- Overhead: 0.001s
- **Total**: 7.374s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.32s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,518 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.480s (includes DynamoDB lookup + query execution)
- Visualization: 5.039s
- Overhead: 0.001s
- **Total**: 6.520s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 25.95s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 8,165 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.527s (includes DynamoDB lookup + query execution)
- Visualization: 23.664s
- Overhead: 0.000s
- **Total**: 25.191s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 7.90s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,323 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.578s (includes DynamoDB lookup + query execution)
- Visualization: 5.547s
- Overhead: 0.000s
- **Total**: 7.125s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 10.87s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,560 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.569s (includes DynamoDB lookup + query execution)
- Visualization: 8.549s
- Overhead: 0.000s
- **Total**: 10.118s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 8.54s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,465 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.902s
- QueryExec Agent: 4.433s (includes SQL generation + authorization + query execution)
- Visualization: 2.394s
- Overhead: 0.002s
- **Total**: 7.731s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 6.75s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,396 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.008s
- QueryExec Agent: 2.739s (includes SQL generation + authorization + query execution)
- Visualization: 2.259s
- Overhead: 0.001s
- **Total**: 6.007s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.47s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,282 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.976s
- QueryExec Agent: 2.784s (includes SQL generation + authorization + query execution)
- Visualization: 1.874s
- Overhead: 0.002s
- **Total**: 5.636s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 10.51s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,133 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.937s
- QueryExec Agent: 3.151s (includes SQL generation + authorization + query execution)
- Visualization: 5.655s
- Overhead: 0.001s
- **Total**: 9.744s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.74s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,430 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.003s
- QueryExec Agent: 2.745s (includes SQL generation + authorization + query execution)
- Visualization: 3.308s
- Overhead: 0.002s
- **Total**: 7.058s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 27.33s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,128 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.025s
- QueryExec Agent: 3.291s (includes SQL generation + authorization + query execution)
- Visualization: 22.276s
- Overhead: 0.002s
- **Total**: 26.594s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 10.82s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,185 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.036s
- QueryExec Agent: 3.027s (includes SQL generation + authorization + query execution)
- Visualization: 5.959s
- Overhead: 0.002s
- **Total**: 10.024s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 21.24s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,974 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.35s
- **Non-FAQ Path Average**: 12.42s
- **Difference**: 2.08s
- **FAQ is 20.1% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

### Key Insights
1. **FAQ Path** is optimized for speed by skipping Metadata Agent, SQL Generation, and Authorization steps
2. **Non-FAQ Path** provides dynamic SQL generation but requires additional processing time
3. **All component timings shown are ACTUAL values extracted from CloudWatch Logs Insights**
4. No estimated breakdowns are included - only what's actually logged in [PERF] entries
5. If CloudWatch extraction fails, no timings are shown (no fallback estimates)

## Recommendations

Based on this test:
- Component with highest latency: Analyze component timings above
- Optimization opportunities: Review slowest components
- Model performance: Evaluate based on success rate and average duration

---
**Report Generated**: 2025-12-11 11:34:49
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
