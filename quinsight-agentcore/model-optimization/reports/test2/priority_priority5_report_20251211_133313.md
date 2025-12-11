# Model Combination Test Report: Priority PRIORITY5

**Generated**: 2025-12-11 13:33:13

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
- **Average Duration**: 9.93s
- **Min Duration**: 5.88s
- **Max Duration**: 24.15s
- **Actual CloudWatch Timings Used**: 7/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 12.05s
- **Min Duration**: 6.30s
- **Max Duration**: 30.73s
- **Actual CloudWatch Timings Used**: 6/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 6.978s | 1.585s | 5.393s | 0.000s | ✅ CloudWatch |
| Revenue last month | 6.846s | 1.544s | 5.301s | 0.001s | ✅ CloudWatch |
| Revenue this week | 4.964s | 1.483s | 3.481s | 0.000s | ✅ CloudWatch |
| Revenue past 4 weeks | 8.252s | 0.000s | 0.000s | 0.000s | ⚠️ Failed |
| Revenue past 3 months | 6.196s | 1.478s | 4.717s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 23.413s | 1.566s | 21.846s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 7.087s | 1.540s | 5.546s | 0.001s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 10.096s | 1.560s | 8.535s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.537s
- Visualization: 7.831s
- Overhead: 0.001s
- **Total Average**: 9.369s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.043s
- QueryExec Agent: 3.116s
- Visualization: 4.230s
- Overhead: 0.001s
- **Total Average**: 8.390s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 7.78s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,069 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.585s (includes DynamoDB lookup + query execution)
- Visualization: 5.393s
- Overhead: 0.000s
- **Total**: 6.978s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.61s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,854 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.544s (includes DynamoDB lookup + query execution)
- Visualization: 5.301s
- Overhead: 0.001s
- **Total**: 6.846s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 5.88s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,688 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.483s (includes DynamoDB lookup + query execution)
- Visualization: 3.481s
- Overhead: 0.000s
- **Total**: 4.964s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.25s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,195 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 6.95s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,362 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.478s (includes DynamoDB lookup + query execution)
- Visualization: 4.717s
- Overhead: 0.001s
- **Total**: 6.196s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 24.15s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 8,111 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.566s (includes DynamoDB lookup + query execution)
- Visualization: 21.846s
- Overhead: 0.001s
- **Total**: 23.413s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 7.83s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,367 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.540s (includes DynamoDB lookup + query execution)
- Visualization: 5.546s
- Overhead: 0.001s
- **Total**: 7.087s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 11.00s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,681 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.560s (includes DynamoDB lookup + query execution)
- Visualization: 8.535s
- Overhead: 0.001s
- **Total**: 10.096s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 6.30s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,214 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.971s
- QueryExec Agent: 2.895s (includes SQL generation + authorization + query execution)
- Visualization: 1.761s
- Overhead: 0.001s
- **Total**: 5.628s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 6.94s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,551 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.000s
- QueryExec Agent: 2.935s (includes SQL generation + authorization + query execution)
- Visualization: 2.245s
- Overhead: 0.001s
- **Total**: 6.181s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 8.97s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,914 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.100s
- QueryExec Agent: 3.197s (includes SQL generation + authorization + query execution)
- Visualization: 3.911s
- Overhead: 0.001s
- **Total**: 8.209s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 10.78s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,210 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.881s
- QueryExec Agent: 3.488s (includes SQL generation + authorization + query execution)
- Visualization: 5.650s
- Overhead: 0.001s
- **Total**: 10.020s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 6.94s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,591 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.006s
- QueryExec Agent: 2.852s (includes SQL generation + authorization + query execution)
- Visualization: 2.278s
- Overhead: 0.002s
- **Total**: 6.138s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 30.73s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,558 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 10.83s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,204 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 14.88s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,065 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.298s
- QueryExec Agent: 3.327s (includes SQL generation + authorization + query execution)
- Visualization: 9.535s
- Overhead: 0.002s
- **Total**: 14.162s

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 9.93s
- **Non-FAQ Path Average**: 12.05s
- **Difference**: 2.11s
- **FAQ is 21.3% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 13:33:13
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
