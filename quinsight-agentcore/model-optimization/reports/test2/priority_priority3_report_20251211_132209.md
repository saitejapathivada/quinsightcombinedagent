# Model Combination Test Report: Priority PRIORITY3

**Generated**: 2025-12-11 13:22:09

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
- **Average Duration**: 10.33s
- **Min Duration**: 6.06s
- **Max Duration**: 24.68s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 17.68s
- **Min Duration**: 5.83s
- **Max Duration**: 47.30s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 7.625s | 1.801s | 5.823s | 0.001s | ✅ CloudWatch |
| Revenue last month | 7.416s | 1.503s | 5.912s | 0.001s | ✅ CloudWatch |
| Revenue this week | 5.231s | 1.819s | 3.411s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.942s | 1.521s | 6.420s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.493s | 1.590s | 4.902s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 23.886s | 1.498s | 22.387s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 8.004s | 1.609s | 6.395s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 9.899s | 1.517s | 8.380s | 0.002s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.607s
- Visualization: 7.954s
- Overhead: 0.001s
- **Total Average**: 9.562s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.092s
- QueryExec Agent: 7.810s
- Visualization: 9.673s
- Overhead: 0.001s
- **Total Average**: 18.577s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 8.35s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,304 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.801s (includes DynamoDB lookup + query execution)
- Visualization: 5.823s
- Overhead: 0.001s
- **Total**: 7.625s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 8.14s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,984 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.503s (includes DynamoDB lookup + query execution)
- Visualization: 5.912s
- Overhead: 0.001s
- **Total**: 7.416s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.06s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,638 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.819s (includes DynamoDB lookup + query execution)
- Visualization: 3.411s
- Overhead: 0.001s
- **Total**: 5.231s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.67s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,431 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.521s (includes DynamoDB lookup + query execution)
- Visualization: 6.420s
- Overhead: 0.001s
- **Total**: 7.942s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.25s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,238 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.590s (includes DynamoDB lookup + query execution)
- Visualization: 4.902s
- Overhead: 0.001s
- **Total**: 6.493s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 24.68s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 7,625 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.498s (includes DynamoDB lookup + query execution)
- Visualization: 22.387s
- Overhead: 0.001s
- **Total**: 23.886s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 8.82s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,570 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.609s (includes DynamoDB lookup + query execution)
- Visualization: 6.395s
- Overhead: 0.000s
- **Total**: 8.004s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 10.66s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,452 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.517s (includes DynamoDB lookup + query execution)
- Visualization: 8.380s
- Overhead: 0.002s
- **Total**: 9.899s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 8.10s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,073 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.006s
- QueryExec Agent: 2.766s (includes SQL generation + authorization + query execution)
- Visualization: 3.561s
- Overhead: 0.001s
- **Total**: 7.334s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 47.30s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 41
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 11,280 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.968s
- QueryExec Agent: 10.303s (includes SQL generation + authorization + query execution)
- Visualization: 35.278s
- Overhead: 0.002s
- **Total**: 46.551s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 17.43s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,601 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.003s
- QueryExec Agent: 13.280s (includes SQL generation + authorization + query execution)
- Visualization: 2.358s
- Overhead: 0.000s
- **Total**: 16.641s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 11.33s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,570 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.057s
- QueryExec Agent: 3.298s (includes SQL generation + authorization + query execution)
- Visualization: 6.233s
- Overhead: 0.001s
- **Total**: 10.589s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.94s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,387 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.105s
- QueryExec Agent: 2.919s (includes SQL generation + authorization + query execution)
- Visualization: 3.082s
- Overhead: 0.000s
- **Total**: 7.106s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 5.83s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 0
- **Has Visualization**: No
- **Has Query**: Yes
- **Response Size**: 1,514 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 13.57s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,400 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.219s
- QueryExec Agent: 4.690s (includes SQL generation + authorization + query execution)
- Visualization: 6.795s
- Overhead: 0.002s
- **Total**: 12.706s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 29.94s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,799 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.287s
- QueryExec Agent: 17.417s (includes SQL generation + authorization + query execution)
- Visualization: 10.403s
- Overhead: 0.002s
- **Total**: 29.109s

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.33s
- **Non-FAQ Path Average**: 17.68s
- **Difference**: 7.35s
- **FAQ is 71.1% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 13:22:09
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
