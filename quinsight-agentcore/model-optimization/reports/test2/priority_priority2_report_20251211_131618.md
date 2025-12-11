# Model Combination Test Report: Priority PRIORITY2

**Generated**: 2025-12-11 13:16:18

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
- **Average Duration**: 10.62s
- **Min Duration**: 6.00s
- **Max Duration**: 27.43s
- **Actual CloudWatch Timings Used**: 7/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 12.55s
- **Min Duration**: 5.14s
- **Max Duration**: 40.15s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 6.904s | 1.613s | 5.290s | 0.001s | ✅ CloudWatch |
| Revenue last month | 9.712s | 0.000s | 0.000s | 0.000s | ⚠️ Failed |
| Revenue this week | 5.222s | 1.529s | 3.692s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.862s | 1.530s | 6.331s | 0.001s | ✅ CloudWatch |
| Revenue past 3 months | 6.798s | 1.578s | 5.219s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 26.666s | 1.492s | 25.173s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 7.142s | 1.544s | 5.598s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 9.503s | 1.628s | 7.874s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.559s
- Visualization: 8.454s
- Overhead: 0.001s
- **Total Average**: 10.014s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.109s
- QueryExec Agent: 3.098s
- Visualization: 3.612s
- Overhead: 0.001s
- **Total Average**: 7.820s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 7.63s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,034 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.613s (includes DynamoDB lookup + query execution)
- Visualization: 5.290s
- Overhead: 0.001s
- **Total**: 6.904s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 9.71s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 3,985 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.00s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,910 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.529s (includes DynamoDB lookup + query execution)
- Visualization: 3.692s
- Overhead: 0.001s
- **Total**: 5.222s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.61s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,209 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.530s (includes DynamoDB lookup + query execution)
- Visualization: 6.331s
- Overhead: 0.001s
- **Total**: 7.862s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.48s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,776 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.578s (includes DynamoDB lookup + query execution)
- Visualization: 5.219s
- Overhead: 0.001s
- **Total**: 6.798s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 27.43s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 8,565 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.492s (includes DynamoDB lookup + query execution)
- Visualization: 25.173s
- Overhead: 0.001s
- **Total**: 26.666s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 7.89s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,481 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.544s (includes DynamoDB lookup + query execution)
- Visualization: 5.598s
- Overhead: 0.000s
- **Total**: 7.142s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 10.25s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,756 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.628s (includes DynamoDB lookup + query execution)
- Visualization: 7.874s
- Overhead: 0.001s
- **Total**: 9.503s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 6.81s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,531 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.988s
- QueryExec Agent: 2.771s (includes SQL generation + authorization + query execution)
- Visualization: 2.241s
- Overhead: 0.001s
- **Total**: 6.001s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 7.92s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,202 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.009s
- QueryExec Agent: 3.108s (includes SQL generation + authorization + query execution)
- Visualization: 2.930s
- Overhead: 0.001s
- **Total**: 7.048s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 8.95s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,816 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.983s
- QueryExec Agent: 3.357s (includes SQL generation + authorization + query execution)
- Visualization: 3.798s
- Overhead: 0.002s
- **Total**: 8.140s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 10.86s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,418 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.164s
- QueryExec Agent: 3.141s (includes SQL generation + authorization + query execution)
- Visualization: 5.777s
- Overhead: 0.001s
- **Total**: 10.083s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 10.93s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 3,754 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.268s
- QueryExec Agent: 3.036s (includes SQL generation + authorization + query execution)
- Visualization: 5.896s
- Overhead: 0.001s
- **Total**: 10.201s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 5.14s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 0
- **Has Visualization**: No
- **Has Query**: Yes
- **Response Size**: 1,426 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.246s
- QueryExec Agent: 3.086s (includes SQL generation + authorization + query execution)
- Visualization: 0.000s
- Overhead: 0.001s
- **Total**: 4.333s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 9.64s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 3,923 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.106s
- QueryExec Agent: 3.188s (includes SQL generation + authorization + query execution)
- Visualization: 4.642s
- Overhead: 0.001s
- **Total**: 8.937s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 40.15s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,662 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.62s
- **Non-FAQ Path Average**: 12.55s
- **Difference**: 1.92s
- **FAQ is 18.1% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 13:16:18
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
