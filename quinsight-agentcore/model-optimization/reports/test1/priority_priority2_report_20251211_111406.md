# Model Combination Test Report: Priority PRIORITY2

**Generated**: 2025-12-11 11:14:06

## Model Configuration

| Component | Model ID |
|-----------|----------|
| Supervisor | `qwen.qwen3-32b-v1:0` |
| Metadata | `qwen.qwen3-32b-v1:0` |
| SQL Generation | `qwen.qwen3-coder-30b-a3b-v1:0` |
| SQL Authorization | `mistral.mixtral-8x7b-instruct-v0:1` |
| Visualization | `mistral.mixtral-8x7b-instruct-v0:1` |

## Test Summary

### FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 10.64s
- **Min Duration**: 5.95s
- **Max Duration**: 26.26s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 10.46s
- **Min Duration**: 5.13s
- **Max Duration**: 18.81s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 9.091s | 3.069s | 6.022s | 0.000s | ✅ CloudWatch |
| Revenue last month | 7.452s | 1.580s | 5.872s | 0.000s | ✅ CloudWatch |
| Revenue this week | 5.233s | 1.532s | 3.701s | 0.000s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.887s | 1.563s | 6.323s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.598s | 1.560s | 5.037s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 25.494s | 1.505s | 23.988s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 7.454s | 1.542s | 5.912s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 9.813s | 1.533s | 8.279s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.736s
- Visualization: 8.142s
- Overhead: 0.001s
- **Total Average**: 9.878s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.116s
- QueryExec Agent: 4.571s
- Visualization: 4.573s
- Overhead: 0.001s
- **Total Average**: 10.262s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 9.86s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,302 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 3.069s (includes DynamoDB lookup + query execution)
- Visualization: 6.022s
- Overhead: 0.000s
- **Total**: 9.091s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 8.23s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,065 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.580s (includes DynamoDB lookup + query execution)
- Visualization: 5.872s
- Overhead: 0.000s
- **Total**: 7.452s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 5.95s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,871 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.532s (includes DynamoDB lookup + query execution)
- Visualization: 3.701s
- Overhead: 0.000s
- **Total**: 5.233s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.70s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,488 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.563s (includes DynamoDB lookup + query execution)
- Visualization: 6.323s
- Overhead: 0.001s
- **Total**: 7.887s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.32s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,624 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.560s (includes DynamoDB lookup + query execution)
- Visualization: 5.037s
- Overhead: 0.001s
- **Total**: 6.598s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 26.26s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 8,462 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.505s (includes DynamoDB lookup + query execution)
- Visualization: 23.988s
- Overhead: 0.001s
- **Total**: 25.494s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 8.23s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,423 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.542s (includes DynamoDB lookup + query execution)
- Visualization: 5.912s
- Overhead: 0.000s
- **Total**: 7.454s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 10.56s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,685 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.533s (includes DynamoDB lookup + query execution)
- Visualization: 8.279s
- Overhead: 0.001s
- **Total**: 9.813s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 11.12s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,520 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.206s
- QueryExec Agent: 7.016s (includes SQL generation + authorization + query execution)
- Visualization: 2.194s
- Overhead: 0.001s
- **Total**: 10.417s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 8.18s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,460 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.992s
- QueryExec Agent: 2.950s (includes SQL generation + authorization + query execution)
- Visualization: 3.601s
- Overhead: 0.002s
- **Total**: 7.545s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.72s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,506 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 11.41s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,289 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.948s
- QueryExec Agent: 3.177s (includes SQL generation + authorization + query execution)
- Visualization: 6.434s
- Overhead: 0.002s
- **Total**: 10.561s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 10.98s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 3,958 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.049s
- QueryExec Agent: 3.140s (includes SQL generation + authorization + query execution)
- Visualization: 6.063s
- Overhead: 0.001s
- **Total**: 10.253s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 5.13s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 0
- **Has Visualization**: No
- **Has Query**: Yes
- **Response Size**: 1,386 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.117s
- QueryExec Agent: 3.339s (includes SQL generation + authorization + query execution)
- Visualization: 0.000s
- Overhead: 0.001s
- **Total**: 4.457s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 11.33s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,113 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.236s
- QueryExec Agent: 3.221s (includes SQL generation + authorization + query execution)
- Visualization: 6.117s
- Overhead: 0.002s
- **Total**: 10.576s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 18.81s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 5,938 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.262s
- QueryExec Agent: 9.156s (includes SQL generation + authorization + query execution)
- Visualization: 7.604s
- Overhead: 0.001s
- **Total**: 18.023s

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.64s
- **Non-FAQ Path Average**: 10.46s
- **Difference**: 0.18s
- **FAQ is -1.7% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 11:14:06
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
