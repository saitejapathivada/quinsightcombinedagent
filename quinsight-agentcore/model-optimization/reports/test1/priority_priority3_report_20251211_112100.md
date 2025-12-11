# Model Combination Test Report: Priority PRIORITY3

**Generated**: 2025-12-11 11:21:00

## Model Configuration

| Component | Model ID |
|-----------|----------|
| Supervisor | `google.gemma-3-4b-it` |
| Metadata | `qwen.qwen3-32b-v1:0` |
| SQL Generation | `qwen.qwen3-coder-30b-a3b-v1:0` |
| SQL Authorization | `qwen.qwen3-32b-v1:0` |
| Visualization | `google.gemma-3-4b-it` |

## Test Summary

### FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 10.35s
- **Min Duration**: 6.23s
- **Max Duration**: 25.08s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 13.41s
- **Min Duration**: 6.68s
- **Max Duration**: 30.38s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 7.341s | 1.690s | 5.650s | 0.001s | ✅ CloudWatch |
| Revenue last month | 6.834s | 1.487s | 5.346s | 0.001s | ✅ CloudWatch |
| Revenue this week | 5.456s | 1.472s | 3.983s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.477s | 1.546s | 5.930s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.943s | 1.590s | 5.353s | 0.000s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 24.311s | 1.611s | 22.699s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 8.003s | 1.559s | 6.444s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 10.324s | 1.554s | 8.769s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.564s
- Visualization: 8.022s
- Overhead: 0.001s
- **Total Average**: 9.586s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 0.974s
- QueryExec Agent: 3.142s
- Visualization: 6.846s
- Overhead: 0.001s
- **Total Average**: 10.962s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 8.16s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,061 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.690s (includes DynamoDB lookup + query execution)
- Visualization: 5.650s
- Overhead: 0.001s
- **Total**: 7.341s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.60s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,932 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.487s (includes DynamoDB lookup + query execution)
- Visualization: 5.346s
- Overhead: 0.001s
- **Total**: 6.834s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.23s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 3,014 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.472s (includes DynamoDB lookup + query execution)
- Visualization: 3.983s
- Overhead: 0.001s
- **Total**: 5.456s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.26s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,046 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.546s (includes DynamoDB lookup + query execution)
- Visualization: 5.930s
- Overhead: 0.001s
- **Total**: 7.477s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.66s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,684 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.590s (includes DynamoDB lookup + query execution)
- Visualization: 5.353s
- Overhead: 0.000s
- **Total**: 6.943s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 25.08s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 7,948 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.611s (includes DynamoDB lookup + query execution)
- Visualization: 22.699s
- Overhead: 0.001s
- **Total**: 24.311s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 8.77s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,634 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.559s (includes DynamoDB lookup + query execution)
- Visualization: 6.444s
- Overhead: 0.000s
- **Total**: 8.003s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 11.05s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,868 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.554s (includes DynamoDB lookup + query execution)
- Visualization: 8.769s
- Overhead: 0.001s
- **Total**: 10.324s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 6.94s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,442 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.958s
- QueryExec Agent: 3.009s (includes SQL generation + authorization + query execution)
- Visualization: 2.234s
- Overhead: 0.000s
- **Total**: 6.201s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.62s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,280 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.857s
- QueryExec Agent: 2.685s (includes SQL generation + authorization + query execution)
- Visualization: 3.279s
- Overhead: 0.001s
- **Total**: 6.822s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 10.19s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 3,252 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.964s
- QueryExec Agent: 4.112s (includes SQL generation + authorization + query execution)
- Visualization: 4.294s
- Overhead: 0.002s
- **Total**: 9.372s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 10.47s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,083 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.820s
- QueryExec Agent: 2.924s (includes SQL generation + authorization + query execution)
- Visualization: 5.932s
- Overhead: 0.002s
- **Total**: 9.678s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 6.68s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,523 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.919s
- QueryExec Agent: 2.936s (includes SQL generation + authorization + query execution)
- Visualization: 2.146s
- Overhead: 0.001s
- **Total**: 6.002s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 30.38s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,769 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.255s
- QueryExec Agent: 3.385s (includes SQL generation + authorization + query execution)
- Visualization: 24.939s
- Overhead: 0.001s
- **Total**: 29.580s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 9.92s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,268 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.045s
- QueryExec Agent: 2.941s (includes SQL generation + authorization + query execution)
- Visualization: 5.095s
- Overhead: 0.001s
- **Total**: 9.082s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 25.11s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,321 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.35s
- **Non-FAQ Path Average**: 13.41s
- **Difference**: 3.06s
- **FAQ is 29.6% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 11:21:00
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
