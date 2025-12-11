# Model Combination Test Report: Priority PRIORITY1

**Generated**: 2025-12-11 11:04:58

## Model Configuration

| Component | Model ID |
|-----------|----------|
| Supervisor | `qwen.qwen3-32b-v1:0` |
| Metadata | `qwen.qwen3-32b-v1:0` |
| SQL Generation | `qwen.qwen3-coder-30b-a3b-v1:0` |
| SQL Authorization | `qwen.qwen3-32b-v1:0` |
| Visualization | `qwen.qwen3-32b-v1:0` |

## Test Summary

### FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 10.66s
- **Min Duration**: 5.34s
- **Max Duration**: 26.19s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 18.51s
- **Min Duration**: 6.93s
- **Max Duration**: 67.94s
- **Actual CloudWatch Timings Used**: 5/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 9.523s | 3.284s | 6.239s | 0.000s | ✅ CloudWatch |
| Revenue last month | 6.902s | 1.522s | 5.379s | 0.001s | ✅ CloudWatch |
| Revenue this week | 4.604s | 1.469s | 3.134s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.370s | 1.414s | 5.956s | 0.000s | ✅ CloudWatch |
| Revenue past 3 months | 6.642s | 1.559s | 5.083s | 0.000s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 25.532s | 1.555s | 23.976s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 7.867s | 1.521s | 6.346s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 10.530s | 1.604s | 8.925s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.741s
- Visualization: 8.130s
- Overhead: 0.000s
- **Total Average**: 9.871s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.001s
- QueryExec Agent: 11.212s
- Visualization: 7.874s
- Overhead: 0.002s
- **Total Average**: 20.089s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 10.35s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,027 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 3.284s (includes DynamoDB lookup + query execution)
- Visualization: 6.239s
- Overhead: 0.000s
- **Total**: 9.523s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.72s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,995 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.522s (includes DynamoDB lookup + query execution)
- Visualization: 5.379s
- Overhead: 0.001s
- **Total**: 6.902s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 5.34s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,463 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.469s (includes DynamoDB lookup + query execution)
- Visualization: 3.134s
- Overhead: 0.001s
- **Total**: 4.604s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.13s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,411 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.414s (includes DynamoDB lookup + query execution)
- Visualization: 5.956s
- Overhead: 0.000s
- **Total**: 7.370s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.45s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,334 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.559s (includes DynamoDB lookup + query execution)
- Visualization: 5.083s
- Overhead: 0.000s
- **Total**: 6.642s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 26.19s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 8,066 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.555s (includes DynamoDB lookup + query execution)
- Visualization: 23.976s
- Overhead: 0.001s
- **Total**: 25.532s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 8.70s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,494 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.521s (includes DynamoDB lookup + query execution)
- Visualization: 6.346s
- Overhead: 0.000s
- **Total**: 7.867s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 11.41s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,636 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.604s (includes DynamoDB lookup + query execution)
- Visualization: 8.925s
- Overhead: 0.001s
- **Total**: 10.530s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 9.38s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,181 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.951s
- QueryExec Agent: 4.483s (includes SQL generation + authorization + query execution)
- Visualization: 3.263s
- Overhead: 0.002s
- **Total**: 8.699s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 6.93s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,696 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.889s
- QueryExec Agent: 2.813s (includes SQL generation + authorization + query execution)
- Visualization: 2.418s
- Overhead: 0.002s
- **Total**: 6.122s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 8.01s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,370 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.934s
- QueryExec Agent: 3.165s (includes SQL generation + authorization + query execution)
- Visualization: 3.169s
- Overhead: 0.001s
- **Total**: 7.269s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 12.06s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,126 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.036s
- QueryExec Agent: 4.667s (includes SQL generation + authorization + query execution)
- Visualization: 5.634s
- Overhead: 0.002s
- **Total**: 11.339s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 19.12s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,037 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 67.94s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,369 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.196s
- QueryExec Agent: 40.933s (includes SQL generation + authorization + query execution)
- Visualization: 24.884s
- Overhead: 0.001s
- **Total**: 67.014s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 10.86s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,345 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 13.76s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,359 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.66s
- **Non-FAQ Path Average**: 18.51s
- **Difference**: 7.85s
- **FAQ is 73.6% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 11:04:58
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
