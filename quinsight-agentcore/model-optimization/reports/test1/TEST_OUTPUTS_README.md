# Test Outputs Verification - All Priority Combinations

**Generated**: 2025-12-11 12:59:09

This document contains the actual outputs/responses returned for all test questions across all 5 priority model combinations. Use this to verify the correctness of responses.

---

## Overview

This README documents the actual API responses for:
- **8 FAQ questions** (faq_001 through faq_008)
- **8 Non-FAQ questions** (natural language queries)
- **5 Priority model combinations** (Priority1 through Priority5)

**Note**: All response data shown below is extracted from test log files. If response data is missing, tests may need to be re-run with the updated test script.

---

## Response Structure

### FAQ Path Response Format
```json
{
  "query": "<SQL query>",
  "data": [<array of result rows>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}
```

### Non-FAQ Path Response Format
```json
{
  "query": "<SQL query>",
  "data": [<array of result rows>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}

---

## Priority 1: All Qwen Models

**Model Configuration:**
- Supervisor: `qwen.qwen3-32b-v1:0`
- Metadata: `qwen.qwen3-32b-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `qwen.qwen3-32b-v1:0`
- Visualization: `qwen.qwen3-32b-v1:0`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 10.35s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.523s
- **FAQ Lambda Time**: 3.284s (34.5%)
- **Visualization Time**: 6.239s (65.5%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 7.72s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.902s
- **FAQ Lambda Time**: 1.522s (22.1%)
- **Visualization Time**: 5.379s (77.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 5.34s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 4.604s
- **FAQ Lambda Time**: 1.469s (31.9%)
- **Visualization Time**: 3.134s (68.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.13s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.370s
- **FAQ Lambda Time**: 1.414s (19.2%)
- **Visualization Time**: 5.956s (80.8%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.45s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.642s
- **FAQ Lambda Time**: 1.559s (23.5%)
- **Visualization Time**: 5.083s (76.5%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 26.19s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.532s
- **FAQ Lambda Time**: 1.555s (6.1%)
- **Visualization Time**: 23.976s (93.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 8.70s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.867s
- **FAQ Lambda Time**: 1.521s (19.3%)
- **Visualization Time**: 6.346s (80.7%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 11.41s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.530s
- **FAQ Lambda Time**: 1.604s (15.2%)
- **Visualization Time**: 8.925s (84.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 9.38s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.699s
- **Metadata Time**: 0.951s (10.9%)
- **Query Execution Time**: 4.483s (51.5%)
- **Visualization Time**: 3.263s (37.5%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 6.93s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.122s
- **Metadata Time**: 0.889s (14.5%)
- **Query Execution Time**: 2.813s (45.9%)
- **Visualization Time**: 2.418s (39.5%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 8.01s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.269s
- **Metadata Time**: 0.934s (12.8%)
- **Query Execution Time**: 3.165s (43.5%)
- **Visualization Time**: 3.169s (43.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 12.06s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 11.339s
- **Metadata Time**: 1.036s (9.1%)
- **Query Execution Time**: 4.667s (41.2%)
- **Visualization Time**: 5.634s (49.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 19.12s
**Rows Returned**: 3
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 19.123s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 67.94s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 67.014s
- **Metadata Time**: 1.196s (1.8%)
- **Query Execution Time**: 40.933s (61.1%)
- **Visualization Time**: 24.884s (37.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 10.86s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.860s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 13.76s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 13.758s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

## Priority 2: Qwen + Mistral

**Model Configuration:**
- Supervisor: `qwen.qwen3-32b-v1:0`
- Metadata: `qwen.qwen3-32b-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `mistral.mixtral-8x7b-instruct-v0:1`
- Visualization: `mistral.mixtral-8x7b-instruct-v0:1`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 9.86s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.091s
- **FAQ Lambda Time**: 3.069s (33.8%)
- **Visualization Time**: 6.022s (66.2%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 8.23s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.452s
- **FAQ Lambda Time**: 1.580s (21.2%)
- **Visualization Time**: 5.872s (78.8%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 5.95s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.233s
- **FAQ Lambda Time**: 1.532s (29.3%)
- **Visualization Time**: 3.701s (70.7%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.70s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.887s
- **FAQ Lambda Time**: 1.563s (19.8%)
- **Visualization Time**: 6.323s (80.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.32s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.598s
- **FAQ Lambda Time**: 1.560s (23.6%)
- **Visualization Time**: 5.037s (76.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 26.26s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.494s
- **FAQ Lambda Time**: 1.505s (5.9%)
- **Visualization Time**: 23.988s (94.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 8.23s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.454s
- **FAQ Lambda Time**: 1.542s (20.7%)
- **Visualization Time**: 5.912s (79.3%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 10.56s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.813s
- **FAQ Lambda Time**: 1.533s (15.6%)
- **Visualization Time**: 8.279s (84.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 11.12s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.417s
- **Metadata Time**: 1.206s (11.6%)
- **Query Execution Time**: 7.016s (67.4%)
- **Visualization Time**: 2.194s (21.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 8.18s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.545s
- **Metadata Time**: 0.992s (13.1%)
- **Query Execution Time**: 2.950s (39.1%)
- **Visualization Time**: 3.601s (47.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 6.72s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.716s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 11.41s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.561s
- **Metadata Time**: 0.948s (9.0%)
- **Query Execution Time**: 3.177s (30.1%)
- **Visualization Time**: 6.434s (60.9%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 10.98s
**Rows Returned**: 3
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.253s
- **Metadata Time**: 1.049s (10.2%)
- **Query Execution Time**: 3.140s (30.6%)
- **Visualization Time**: 6.063s (59.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 5.13s
**Rows Returned**: 0
**Has Query**: True
**Has Visualization**: False
**Error**: Unknown

**Module-Level Timings:**

- **Total Time**: 4.457s
- **Metadata Time**: 1.117s (25.1%)
- **Query Execution Time**: 3.339s (74.9%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 11.33s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.576s
- **Metadata Time**: 1.236s (11.7%)
- **Query Execution Time**: 3.221s (30.5%)
- **Visualization Time**: 6.117s (57.8%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 18.81s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 18.023s
- **Metadata Time**: 1.262s (7.0%)
- **Query Execution Time**: 9.156s (50.8%)
- **Visualization Time**: 7.604s (42.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

## Priority 3: Google Gemma + Qwen

**Model Configuration:**
- Supervisor: `google.gemma-3-4b-it`
- Metadata: `qwen.qwen3-32b-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `qwen.qwen3-32b-v1:0`
- Visualization: `google.gemma-3-4b-it`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 8.16s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.341s
- **FAQ Lambda Time**: 1.690s (23.0%)
- **Visualization Time**: 5.650s (77.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 7.60s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.834s
- **FAQ Lambda Time**: 1.487s (21.8%)
- **Visualization Time**: 5.346s (78.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 6.23s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.456s
- **FAQ Lambda Time**: 1.472s (27.0%)
- **Visualization Time**: 3.983s (73.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.26s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.477s
- **FAQ Lambda Time**: 1.546s (20.7%)
- **Visualization Time**: 5.930s (79.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.66s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.943s
- **FAQ Lambda Time**: 1.590s (22.9%)
- **Visualization Time**: 5.353s (77.1%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 25.08s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 24.311s
- **FAQ Lambda Time**: 1.611s (6.6%)
- **Visualization Time**: 22.699s (93.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 8.77s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.003s
- **FAQ Lambda Time**: 1.559s (19.5%)
- **Visualization Time**: 6.444s (80.5%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 11.05s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.324s
- **FAQ Lambda Time**: 1.554s (15.1%)
- **Visualization Time**: 8.769s (84.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 6.94s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.201s
- **Metadata Time**: 0.958s (15.4%)
- **Query Execution Time**: 3.009s (48.5%)
- **Visualization Time**: 2.234s (36.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 7.62s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.822s
- **Metadata Time**: 0.857s (12.6%)
- **Query Execution Time**: 2.685s (39.4%)
- **Visualization Time**: 3.279s (48.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 10.19s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.372s
- **Metadata Time**: 0.964s (10.3%)
- **Query Execution Time**: 4.112s (43.9%)
- **Visualization Time**: 4.294s (45.8%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 10.47s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.678s
- **Metadata Time**: 0.820s (8.5%)
- **Query Execution Time**: 2.924s (30.2%)
- **Visualization Time**: 5.932s (61.3%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 6.68s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.002s
- **Metadata Time**: 0.919s (15.3%)
- **Query Execution Time**: 2.936s (48.9%)
- **Visualization Time**: 2.146s (35.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 30.38s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 29.580s
- **Metadata Time**: 1.255s (4.2%)
- **Query Execution Time**: 3.385s (11.4%)
- **Visualization Time**: 24.939s (84.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 9.92s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.082s
- **Metadata Time**: 1.045s (11.5%)
- **Query Execution Time**: 2.941s (32.4%)
- **Visualization Time**: 5.095s (56.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 25.11s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.110s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

## Priority 4: Claude Haiku + Mistral

**Model Configuration:**
- Supervisor: `anthropic.claude-3-haiku-20240307-v1:0`
- Metadata: `anthropic.claude-3-haiku-20240307-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `qwen.qwen3-32b-v1:0`
- Visualization: `mistral.mixtral-8x7b-instruct-v0:1`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 7.80s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.059s
- **FAQ Lambda Time**: 1.555s (22.0%)
- **Visualization Time**: 5.503s (78.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 8.07s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.354s
- **FAQ Lambda Time**: 1.550s (21.1%)
- **Visualization Time**: 5.804s (78.9%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 6.46s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.530s
- **FAQ Lambda Time**: 1.587s (28.7%)
- **Visualization Time**: 3.942s (71.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.64s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.852s
- **FAQ Lambda Time**: 1.575s (20.1%)
- **Visualization Time**: 6.275s (79.9%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.27s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.530s
- **FAQ Lambda Time**: 1.475s (22.6%)
- **Visualization Time**: 5.054s (77.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 26.39s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.502s
- **FAQ Lambda Time**: 1.471s (5.8%)
- **Visualization Time**: 24.030s (94.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 7.58s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.867s
- **FAQ Lambda Time**: 1.527s (22.2%)
- **Visualization Time**: 5.340s (77.8%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 11.23s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.326s
- **FAQ Lambda Time**: 1.549s (15.0%)
- **Visualization Time**: 8.776s (85.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 7.10s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.301s
- **Metadata Time**: 1.087s (17.3%)
- **Query Execution Time**: 2.879s (45.7%)
- **Visualization Time**: 2.334s (37.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 8.25s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.379s
- **Metadata Time**: 1.006s (13.6%)
- **Query Execution Time**: 2.657s (36.0%)
- **Visualization Time**: 3.715s (50.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 6.65s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.840s
- **Metadata Time**: 0.842s (14.4%)
- **Query Execution Time**: 2.729s (46.7%)
- **Visualization Time**: 2.266s (38.8%)
- **Overhead**: 0.003s (0.1%)

**Response Data**: *Not available in log file*

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 11.22s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.481s
- **Metadata Time**: 1.048s (10.0%)
- **Query Execution Time**: 3.117s (29.7%)
- **Visualization Time**: 6.315s (60.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 10.69s
**Rows Returned**: 3
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.920s
- **Metadata Time**: 1.032s (10.4%)
- **Query Execution Time**: 2.922s (29.5%)
- **Visualization Time**: 5.964s (60.1%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 28.96s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 28.112s
- **Metadata Time**: 1.202s (4.3%)
- **Query Execution Time**: 3.193s (11.4%)
- **Visualization Time**: 23.716s (84.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 10.27s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.470s
- **Metadata Time**: 1.130s (11.9%)
- **Query Execution Time**: 2.777s (29.3%)
- **Visualization Time**: 5.561s (58.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 25.51s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.511s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

## Priority 5: Claude Haiku + Mistral (Full)

**Model Configuration:**
- Supervisor: `anthropic.claude-3-haiku-20240307-v1:0`
- Metadata: `anthropic.claude-3-haiku-20240307-v1:0`
- SQL Generation: `mistral.mixtral-8x7b-instruct-v0:1`
- SQL Authorization: `mistral.mixtral-8x7b-instruct-v0:1`
- Visualization: `mistral.mixtral-8x7b-instruct-v0:1`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 9.51s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.748s
- **FAQ Lambda Time**: 3.294s (37.7%)
- **Visualization Time**: 5.453s (62.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 7.50s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.766s
- **FAQ Lambda Time**: 1.505s (22.2%)
- **Visualization Time**: 5.260s (77.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 5.56s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 4.820s
- **FAQ Lambda Time**: 1.474s (30.6%)
- **Visualization Time**: 3.345s (69.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.16s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.374s
- **FAQ Lambda Time**: 1.494s (20.3%)
- **Visualization Time**: 5.879s (79.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.32s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.520s
- **FAQ Lambda Time**: 1.480s (22.7%)
- **Visualization Time**: 5.039s (77.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 25.95s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.191s
- **FAQ Lambda Time**: 1.527s (6.1%)
- **Visualization Time**: 23.664s (93.9%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 7.90s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.125s
- **FAQ Lambda Time**: 1.578s (22.1%)
- **Visualization Time**: 5.547s (77.9%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 10.87s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.118s
- **FAQ Lambda Time**: 1.569s (15.5%)
- **Visualization Time**: 8.549s (84.5%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 8.54s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.731s
- **Metadata Time**: 0.902s (11.7%)
- **Query Execution Time**: 4.433s (57.3%)
- **Visualization Time**: 2.394s (31.0%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 6.75s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.007s
- **Metadata Time**: 1.008s (16.8%)
- **Query Execution Time**: 2.739s (45.6%)
- **Visualization Time**: 2.259s (37.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 6.47s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.636s
- **Metadata Time**: 0.976s (17.3%)
- **Query Execution Time**: 2.784s (49.4%)
- **Visualization Time**: 1.874s (33.3%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 10.51s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.744s
- **Metadata Time**: 0.937s (9.6%)
- **Query Execution Time**: 3.151s (32.3%)
- **Visualization Time**: 5.655s (58.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data**: *Not available in log file*

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.74s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.058s
- **Metadata Time**: 1.003s (14.2%)
- **Query Execution Time**: 2.745s (38.9%)
- **Visualization Time**: 3.308s (46.9%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 27.33s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 26.594s
- **Metadata Time**: 1.025s (3.9%)
- **Query Execution Time**: 3.291s (12.4%)
- **Visualization Time**: 22.276s (83.8%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 10.82s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.024s
- **Metadata Time**: 1.036s (10.3%)
- **Query Execution Time**: 3.027s (30.2%)
- **Visualization Time**: 5.959s (59.4%)
- **Overhead**: 0.002s (0.0%)

**Response Data**: *Not available in log file*

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 21.24s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 21.239s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data**: *Not available in log file*

---
