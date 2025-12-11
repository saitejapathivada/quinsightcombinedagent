# Model Combination Test Report: Priority PRIORITY4

**Generated**: 2025-12-11 13:28:11

## Model Configuration

| Component | Model ID |
|-----------|----------|
| Supervisor | `anthropic.claude-3-haiku-20240307-v1:0` |
| Metadata | `anthropic.claude-3-haiku-20240307-v1:0` |
| SQL Generation | `qwen.qwen3-coder-30b-a3b-v1:0` |
| SQL Authorization | `qwen.qwen3-32b-v1:0` |
| Visualization | `mistral.mixtral-8x7b-instruct-v0:1` |

## Test Summary

### FAQ Path
- **Total Tests**: 8
- **Successful**: 7 (87.5%)
- **Failed**: 1
- **Average Duration**: 15.97s
- **Min Duration**: 5.13s
- **Max Duration**: 11.12s
- **Actual CloudWatch Timings Used**: 6/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 13.29s
- **Min Duration**: 6.83s
- **Max Duration**: 34.18s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 7.057s | 1.596s | 5.460s | 0.001s | ✅ CloudWatch |
| Revenue last month | 7.083s | 1.509s | 5.573s | 0.001s | ✅ CloudWatch |
| Revenue this week | 4.394s | 1.888s | 2.505s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.871s | 1.556s | 6.314s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.523s | 1.513s | 5.009s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 9.904s | 0.000s | 0.000s | 0.000s | ⚠️ Failed |
| Top 5 publishers by Media Margin$ | 10.482s | 1.536s | 8.946s | 0.000s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.600s
- Visualization: 5.635s
- Overhead: 0.001s
- **Total Average**: 7.235s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.013s
- QueryExec Agent: 3.787s
- Visualization: 7.326s
- Overhead: 0.001s
- **Total Average**: 12.127s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 7.93s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,099 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.596s (includes DynamoDB lookup + query execution)
- Visualization: 5.460s
- Overhead: 0.001s
- **Total**: 7.057s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.83s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,989 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.509s (includes DynamoDB lookup + query execution)
- Visualization: 5.573s
- Overhead: 0.001s
- **Total**: 7.083s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 5.13s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 1,742 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.888s (includes DynamoDB lookup + query execution)
- Visualization: 2.505s
- Overhead: 0.001s
- **Total**: 4.394s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.58s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,452 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.556s (includes DynamoDB lookup + query execution)
- Visualization: 6.314s
- Overhead: 0.001s
- **Total**: 7.871s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.30s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,562 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.513s (includes DynamoDB lookup + query execution)
- Visualization: 5.009s
- Overhead: 0.001s
- **Total**: 6.523s

#### Test 6: N/A - N/A
- **Status**: ❌ Failed
- **Error**: No data received
- **Duration**: 69.99s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 9.90s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,403 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 11.12s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,505 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.536s (includes DynamoDB lookup + query execution)
- Visualization: 8.946s
- Overhead: 0.000s
- **Total**: 10.482s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 7.43s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,616 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.015s
- QueryExec Agent: 2.919s (includes SQL generation + authorization + query execution)
- Visualization: 2.757s
- Overhead: 0.002s
- **Total**: 6.693s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 6.83s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,577 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.783s
- QueryExec Agent: 2.929s (includes SQL generation + authorization + query execution)
- Visualization: 2.391s
- Overhead: 0.001s
- **Total**: 6.104s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 8.69s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,860 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.041s
- QueryExec Agent: 2.985s (includes SQL generation + authorization + query execution)
- Visualization: 3.924s
- Overhead: 0.002s
- **Total**: 7.952s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 10.66s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,106 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.981s
- QueryExec Agent: 3.213s (includes SQL generation + authorization + query execution)
- Visualization: 5.696s
- Overhead: 0.001s
- **Total**: 9.891s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 11.89s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,419 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.964s
- QueryExec Agent: 3.189s (includes SQL generation + authorization + query execution)
- Visualization: 6.885s
- Overhead: 0.000s
- **Total**: 11.038s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 34.18s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,349 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.335s
- QueryExec Agent: 8.321s (includes SQL generation + authorization + query execution)
- Visualization: 23.781s
- Overhead: 0.000s
- **Total**: 33.437s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 10.67s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,254 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.971s
- QueryExec Agent: 2.953s (includes SQL generation + authorization + query execution)
- Visualization: 5.847s
- Overhead: 0.001s
- **Total**: 9.772s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 15.93s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 7,000 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 15.97s
- **Non-FAQ Path Average**: 13.29s
- **Difference**: 2.69s
- **FAQ is -16.8% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 13:28:11
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
