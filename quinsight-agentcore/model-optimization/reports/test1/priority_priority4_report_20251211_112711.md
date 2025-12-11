# Model Combination Test Report: Priority PRIORITY4

**Generated**: 2025-12-11 11:27:11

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
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 10.43s
- **Min Duration**: 6.46s
- **Max Duration**: 26.39s
- **Actual CloudWatch Timings Used**: 8/8 tests

### Non-FAQ Path
- **Total Tests**: 8
- **Successful**: 8 (100.0%)
- **Failed**: 0
- **Average Duration**: 13.58s
- **Min Duration**: 6.65s
- **Max Duration**: 28.96s
- **Actual CloudWatch Timings Used**: 7/8 tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
| Revenue this month | 7.059s | 1.555s | 5.503s | 0.001s | ✅ CloudWatch |
| Revenue last month | 7.354s | 1.550s | 5.804s | 0.000s | ✅ CloudWatch |
| Revenue this week | 5.530s | 1.587s | 3.942s | 0.001s | ✅ CloudWatch |
| Revenue past 4 weeks | 7.852s | 1.575s | 6.275s | 0.002s | ✅ CloudWatch |
| Revenue past 3 months | 6.530s | 1.475s | 5.054s | 0.001s | ✅ CloudWatch |
| Show inquiries, revenue and RPI for past 13 months | 25.502s | 1.471s | 24.030s | 0.001s | ✅ CloudWatch |
| Top 5 clients by Revenue (last 3 months) | 6.867s | 1.527s | 5.340s | 0.000s | ✅ CloudWatch |
| Top 5 publishers by Media Margin$ | 10.326s | 1.549s | 8.776s | 0.001s | ✅ CloudWatch |

**Average FAQ Path Timings**:
- FAQ Lambda Time: 1.536s
- Visualization: 8.091s
- Overhead: 0.001s
- **Total Average**: 9.627s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: 1.050s
- QueryExec Agent: 2.896s
- Visualization: 7.124s
- Overhead: 0.002s
- **Total Average**: 11.072s

## Detailed Test Results

### FAQ Path Results


#### Test 1: faq_001 - Revenue this month
- **Status**: ✅ Success
- **Duration**: 7.80s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 4,069 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.555s (includes DynamoDB lookup + query execution)
- Visualization: 5.503s
- Overhead: 0.001s
- **Total**: 7.059s

#### Test 2: faq_002 - Revenue last month
- **Status**: ✅ Success
- **Duration**: 8.07s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,042 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.550s (includes DynamoDB lookup + query execution)
- Visualization: 5.804s
- Overhead: 0.000s
- **Total**: 7.354s

#### Test 3: faq_003 - Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.46s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Response Size**: 2,808 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.587s (includes DynamoDB lookup + query execution)
- Visualization: 3.942s
- Overhead: 0.001s
- **Total**: 5.530s

#### Test 4: faq_004 - Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 8.64s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Response Size**: 4,147 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.575s (includes DynamoDB lookup + query execution)
- Visualization: 6.275s
- Overhead: 0.002s
- **Total**: 7.852s

#### Test 5: faq_005 - Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 7.27s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Response Size**: 3,613 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.475s (includes DynamoDB lookup + query execution)
- Visualization: 5.054s
- Overhead: 0.001s
- **Total**: 6.530s

#### Test 6: faq_006 - Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 26.39s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Response Size**: 8,195 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.471s (includes DynamoDB lookup + query execution)
- Visualization: 24.030s
- Overhead: 0.001s
- **Total**: 25.502s

#### Test 7: faq_007 - Top 5 clients by Revenue (last 3 months)
- **Status**: ✅ Success
- **Duration**: 7.58s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 4,217 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.527s (includes DynamoDB lookup + query execution)
- Visualization: 5.340s
- Overhead: 0.000s
- **Total**: 6.867s

#### Test 8: faq_008 - Top 5 publishers by Media Margin$
- **Status**: ✅ Success
- **Duration**: 11.23s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Response Size**: 5,986 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: 1.549s (includes DynamoDB lookup + query execution)
- Visualization: 8.776s
- Overhead: 0.001s
- **Total**: 10.326s

### Non-FAQ Path Results


#### Test 1: Revenue this month
- **Status**: ✅ Success
- **Duration**: 7.10s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,558 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.087s
- QueryExec Agent: 2.879s (includes SQL generation + authorization + query execution)
- Visualization: 2.334s
- Overhead: 0.001s
- **Total**: 6.301s

#### Test 2: Revenue last month
- **Status**: ✅ Success
- **Duration**: 8.25s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 2,580 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.006s
- QueryExec Agent: 2.657s (includes SQL generation + authorization + query execution)
- Visualization: 3.715s
- Overhead: 0.001s
- **Total**: 7.379s

#### Test 3: Revenue this week
- **Status**: ✅ Success
- **Duration**: 6.65s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 1
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 1,568 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 0.842s
- QueryExec Agent: 2.729s (includes SQL generation + authorization + query execution)
- Visualization: 2.266s
- Overhead: 0.003s
- **Total**: 5.840s

#### Test 4: Revenue past 4 weeks
- **Status**: ✅ Success
- **Duration**: 11.22s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 4
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,460 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.048s
- QueryExec Agent: 3.117s (includes SQL generation + authorization + query execution)
- Visualization: 6.315s
- Overhead: 0.001s
- **Total**: 10.481s

#### Test 5: Revenue past 3 months
- **Status**: ✅ Success
- **Duration**: 10.69s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 3
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,081 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.032s
- QueryExec Agent: 2.922s (includes SQL generation + authorization + query execution)
- Visualization: 5.964s
- Overhead: 0.002s
- **Total**: 9.920s

#### Test 6: Show inquiries, revenue and RPI for past 13 months
- **Status**: ✅ Success
- **Duration**: 28.96s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 13
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 8,186 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.202s
- QueryExec Agent: 3.193s (includes SQL generation + authorization + query execution)
- Visualization: 23.716s
- Overhead: 0.001s
- **Total**: 28.112s

#### Test 7: Top 5 clients by Revenue last 3 months
- **Status**: ✅ Success
- **Duration**: 10.27s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 4,189 bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: 1.130s
- QueryExec Agent: 2.777s (includes SQL generation + authorization + query execution)
- Visualization: 5.561s
- Overhead: 0.002s
- **Total**: 9.470s

#### Test 8: Top 5 publishers by Media Margin
- **Status**: ✅ Success
- **Duration**: 25.51s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: 5
- **Has Visualization**: Yes
- **Has Query**: Yes
- **Response Size**: 6,832 bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.

## Performance Summary

### Speed Analysis
- **FAQ Path Average**: 10.43s
- **Non-FAQ Path Average**: 13.58s
- **Difference**: 3.15s
- **FAQ is 30.2% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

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
**Report Generated**: 2025-12-11 11:27:11
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
