# Model Combination Test Report: Priority PRIORITY1

**Generated**: 2025-12-11 13:11:11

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
- **Average Duration**: 10.55s
- **Min Duration**: 6.18s
- **Max Duration**: 26.52s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 13.91s
- **Min Duration**: 6.45s
- **Max Duration**: 40.50s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 8.295s | 2.970s | 5.325s | 0.000s | ✅ CloudWatch |
| Revenue last month | 6.669s | 1.687s | 4.981s | 0.001s | ✅ CloudWatch |
| Revenue this week | 5.417s | 1.600s | 3.816s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 8.270s | 1.529s | 6.740s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.313s | 1.585s | 4.727s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 25.777s | 1.580s | 24.196s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 7.750s | 1.607s | 6.142s | 0.001s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 9.548s | 1.479s | 8.068s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.755s
- Visualization: 7.999s
- Overhead: 0.001s
- **Total Average**: 9.755s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.105s
- QueryExec Agent: 4.860s
- Visualization: 7.264s
- Overhead: 0.001s
- **Total Average**: 13.230s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 9.09s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,001 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 2.970s (includes DynamoDB lookup + query execution)
- Visualization: 5.325s
- Overhead: 0.000s
- **Total**: 8.295s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.59s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,867 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.687s (includes DynamoDB lookup + query execution)
- Visualization: 4.981s
- Overhead: 0.001s
- **Total**: 6.669s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.18s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,826 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.600s (includes DynamoDB lookup + query execution)
- Visualization: 3.816s
- Overhead: 0.001s
- **Total**: 5.417s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 9.15s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,199 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.529s (includes DynamoDB lookup + query execution)
- Visualization: 6.740s
- Overhead: 0.001s
- **Total**: 8.270s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.09s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,557 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.585s (includes DynamoDB lookup + query execution)
- Visualization: 4.727s
- Overhead: 0.001s
- **Total**: 6.313s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 26.52s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 9,041 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.580s (includes DynamoDB lookup + query execution)
- Visualization: 24.196s
- Overhead: 0.001s
- **Total**: 25.777s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 8.47s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,402 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.607s (includes DynamoDB lookup + query execution)
- Visualization: 6.142s
- Overhead: 0.001s
- **Total**: 7.750s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 10.27s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,658 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.479s (includes DynamoDB lookup + query execution)
- Visualization: 8.068s
- Overhead: 0.001s
- **Total**: 9.548s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 8.17s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,218 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.194s
- QueryExec Agent: 4.419s (includes SQL generation + authorization + query execution)
- Visualization: 1.774s
- Overhead: 0.000s
- **Total**: 7.387s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 6.45s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,352 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.883s
- QueryExec Agent: 2.952s (includes SQL generation + authorization + query execution)
- Visualization: 1.831s
- Overhead: 0.001s
- **Total**: 5.667s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 7.54s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,737 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.156s
- QueryExec Agent: 2.863s (includes SQL generation + authorization + query execution)
- Visualization: 2.764s
- Overhead: 0.002s
- **Total**: 6.785s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 11.07s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,087 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.884s
- QueryExec Agent: 3.049s (includes SQL generation + authorization + query execution)
- Visualization: 6.327s
- Overhead: 0.001s
- **Total**: 10.261s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 10.32s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 3,826 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.031s
- QueryExec Agent: 3.214s (includes SQL generation + authorization + query execution)
- Visualization: 5.249s
- Overhead: 0.001s
- **Total**: 9.495s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 40.50s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,620 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.191s
- QueryExec Agent: 14.041s (includes SQL generation + authorization + query execution)
- Visualization: 24.478s
- Overhead: 0.002s
- **Total**: 39.712s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 13.02s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,359 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 14.18s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,361 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.398s
- QueryExec Agent: 3.480s (includes SQL generation + authorization + query execution)
- Visualization: 8.424s
- Overhead: 0.001s
- **Total**: 13.303s

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.55s
- **Non-FAQ Path Average**: 13.91s
- **Difference**: 3.36s
- **FAQ is 31.9% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 13:11:11
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
