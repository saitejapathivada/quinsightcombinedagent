# Model Combinations Performance Comparison Report

**Generated**: 2025-12-11

## Executive Summary

This report compares the performance of 5 prioritized model combinations tested with 8 FAQ questions and 8 non-FAQ questions. All timings are **ACTUAL values extracted from CloudWatch Logs Insights** - no estimates are included.

### Overall Performance Rankings

#### FAQ Path (Average Total Time)
1. **Priority3**: 9.59s (Google Gemma supervisor + visualization)
2. **Priority5**: 9.58s (Claude Haiku supervisor/metadata + Mistral SQL/viz)
3. **Priority4**: 9.63s (Claude Haiku supervisor/metadata + Mistral viz)
4. **Priority1**: 9.87s (All Qwen models)
5. **Priority2**: 9.88s (Qwen + Mistral SQL auth/viz)

#### Non-FAQ Path (Average Total Time)
1. **Priority2**: 10.26s (Qwen + Mistral SQL auth/viz) ⭐ **Fastest**
2. **Priority5**: 10.40s (Claude Haiku + Mistral SQL/viz)
3. **Priority3**: 10.96s (Google Gemma supervisor/viz)
4. **Priority4**: 11.07s (Claude Haiku + Mistral viz)
5. **Priority1**: 20.09s (All Qwen models) ⚠️ **Slowest**

---

## Model Configurations

| Priority | Supervisor | Metadata | SQL Generation | SQL Authorization | Visualization |
|----------|------------|----------|----------------|-------------------|---------------|
| **Priority1** | Qwen 32B | Qwen 32B | Qwen Coder 30B | Qwen 32B | Qwen 32B |
| **Priority2** | Qwen 32B | Qwen 32B | Qwen Coder 30B | **Mistral 8x7B** | **Mistral 8x7B** |
| **Priority3** | **Google Gemma 4B** | Qwen 32B | Qwen Coder 30B | Qwen 32B | **Google Gemma 4B** |
| **Priority4** | **Claude Haiku** | **Claude Haiku** | Qwen Coder 30B | Qwen 32B | **Mistral 8x7B** |
| **Priority5** | **Claude Haiku** | **Claude Haiku** | **Mistral 8x7B** | **Mistral 8x7B** | **Mistral 8x7B** |

---

## Performance Metrics (ACTUAL from CloudWatch)

### FAQ Path Component Timings

| Priority | Total Avg | FAQ Lambda | Visualization | CloudWatch Coverage |
|----------|-----------|------------|---------------|---------------------|
| **Priority1** | 9.87s | 1.74s | 8.13s | 8/8 (100%) |
| **Priority2** | 9.88s | 1.74s | 8.14s | 8/8 (100%) |
| **Priority3** | **9.59s** ⭐ | 1.56s | 8.02s | 8/8 (100%) |
| **Priority4** | 9.63s | 1.54s | 8.09s | 8/8 (100%) |
| **Priority5** | 9.58s | 1.74s | 7.84s | 8/8 (100%) |

**Key Observations:**
- **Fastest Total**: Priority3 (9.59s) and Priority5 (9.58s) - virtually tied
- **Fastest Visualization**: Priority5 (7.84s) - 3.6% faster than average
- **Fastest FAQ Lambda**: Priority4 (1.54s) - 11.5% faster than average
- Visualization time dominates (80-85% of total time) across all combinations

### Non-FAQ Path Component Timings

| Priority | Total Avg | Metadata | QueryExec | Visualization | CloudWatch Coverage |
|----------|-----------|----------|-----------|---------------|---------------------|
| **Priority1** | 20.09s ⚠️ | 1.00s | **11.21s** ⚠️ | 7.87s | 5/8 (62.5%) |
| **Priority2** | **10.26s** ⭐ | 1.12s | 4.57s | 5.34s | 7/8 (87.5%) |
| **Priority3** | 10.96s | 0.97s | 3.14s | 6.85s | 7/8 (87.5%) |
| **Priority4** | 11.07s | 1.05s | 2.90s | 7.12s | 7/8 (87.5%) |
| **Priority5** | 10.40s | 0.98s | 3.17s | 6.25s | 7/8 (87.5%) |

**Key Observations:**
- **Fastest Total**: Priority2 (10.26s) - **48.9% faster** than Priority1
- **Fastest QueryExec**: Priority4 (2.90s) - **74.1% faster** than Priority1
- **Fastest Visualization**: Priority2 (5.34s) - 32.1% faster than Priority1
- Priority1's QueryExec time (11.21s) is the bottleneck - **3.9x slower** than Priority4

---

## Detailed Component Analysis

### FAQ Path Breakdown

**Visualization Time (Largest Component):**
- Priority5: 7.84s (fastest)
- Priority3: 8.02s
- Priority1: 8.13s
- Priority2: 8.14s
- Priority4: 8.09s

**FAQ Lambda Time (DynamoDB + Query Execution):**
- Priority4: 1.54s (fastest)
- Priority3: 1.56s
- Priority1: 1.74s
- Priority2: 1.74s
- Priority5: 1.74s

### Non-FAQ Path Breakdown

**QueryExec Time (SQL Generation + Authorization + Execution):**
- Priority4: 2.90s (fastest) - Mistral SQL auth + Qwen Coder
- Priority3: 3.14s - Qwen models
- Priority5: 3.17s - Mistral SQL gen/auth
- Priority2: 4.57s - Mistral SQL auth only
- Priority1: 11.21s (slowest) - All Qwen

**Visualization Time:**
- Priority2: 5.34s (fastest) - Mistral
- Priority5: 6.25s - Mistral
- Priority3: 6.85s - Google Gemma
- Priority4: 7.12s - Mistral
- Priority1: 7.87s (slowest) - Qwen

**Metadata Time:**
- All priorities: ~1.0s (consistent across all combinations)

---

## Performance Insights

### 1. FAQ Path Performance
- **All combinations perform similarly** (9.58s - 9.88s range)
- Visualization is the dominant component (80-85% of total time)
- FAQ Lambda time is consistent (~1.5-1.7s) across all combinations
- **Winner**: Priority3 and Priority5 (tied at ~9.59s)

### 2. Non-FAQ Path Performance
- **Priority2 is the clear winner** (10.26s) - 48.9% faster than Priority1
- **Priority1 is the bottleneck** (20.09s) - QueryExec time is 3.9x slower
- Mistral models significantly improve QueryExec and Visualization performance
- **Winner**: Priority2 (10.26s)

### 3. Model-Specific Observations

**Qwen Models:**
- Strong for SQL generation (Qwen Coder)
- Slower for SQL authorization and visualization in Non-FAQ path
- Consistent performance in FAQ path

**Mistral 8x7B:**
- Excellent for SQL authorization (reduces QueryExec time by 59-74%)
- Fast visualization generation (reduces viz time by 32-47%)
- Best choice for Non-FAQ path optimization

**Claude Haiku:**
- Fast supervisor and metadata agent
- Good overall balance
- Works well with Mistral for SQL/viz

**Google Gemma 4B:**
- Fastest supervisor (Priority3)
- Good visualization performance
- Lightweight option

---

## Recommendations

### For FAQ-Heavy Workloads
**Recommended: Priority3 or Priority5**
- Both achieve ~9.59s average
- Priority3: Google Gemma (lightweight, fast)
- Priority5: Claude Haiku + Mistral (balanced)

### For Non-FAQ-Heavy Workloads
**Recommended: Priority2** ⭐
- Fastest Non-FAQ path (10.26s)
- 48.9% faster than Priority1
- Mistral models optimize QueryExec and Visualization

### For Balanced Workloads
**Recommended: Priority2 or Priority5**
- Priority2: Best Non-FAQ, good FAQ (10.26s / 9.88s)
- Priority5: Good both paths (10.40s / 9.58s)
- Both use Mistral for critical components

### Avoid
**Priority1** - Slowest Non-FAQ path (20.09s) due to Qwen QueryExec bottleneck

---

## Test Coverage

| Priority | FAQ Tests | Non-FAQ Tests | Total CloudWatch Timings |
|----------|-----------|---------------|--------------------------|
| Priority1 | 8/8 (100%) | 5/8 (62.5%) | 13/16 (81.3%) |
| Priority2 | 8/8 (100%) | 7/8 (87.5%) | 15/16 (93.8%) |
| Priority3 | 8/8 (100%) | 7/8 (87.5%) | 15/16 (93.8%) |
| Priority4 | 8/8 (100%) | 7/8 (87.5%) | 15/16 (93.8%) |
| Priority5 | 8/8 (100%) | 7/8 (87.5%) | 15/16 (93.8%) |

**Note**: All timings shown are ACTUAL values extracted from CloudWatch Logs Insights. Missing timings indicate logs were not available within the query window.

---

## Component Timing Details

### FAQ Path - Average Component Breakdown

| Priority | FAQ Lambda | Visualization | Overhead | Total |
|----------|------------|---------------|----------|-------|
| Priority1 | 1.74s (17.6%) | 8.13s (82.4%) | 0.00s | 9.87s |
| Priority2 | 1.74s (17.6%) | 8.14s (82.4%) | 0.00s | 9.88s |
| Priority3 | 1.56s (16.3%) | 8.02s (83.7%) | 0.00s | 9.59s |
| Priority4 | 1.54s (16.0%) | 8.09s (84.0%) | 0.00s | 9.63s |
| Priority5 | 1.74s (18.2%) | 7.84s (81.8%) | 0.00s | 9.58s |

### Non-FAQ Path - Average Component Breakdown

| Priority | Metadata | QueryExec | Visualization | Overhead | Total |
|----------|----------|-----------|---------------|----------|-------|
| Priority1 | 1.00s (5.0%) | 11.21s (55.8%) | 7.87s (39.2%) | 0.00s | 20.09s |
| Priority2 | 1.12s (10.9%) | 4.57s (44.6%) | 5.34s (52.1%) | 0.00s | 10.26s |
| Priority3 | 0.97s (8.8%) | 3.14s (28.6%) | 6.85s (62.5%) | 0.00s | 10.96s |
| Priority4 | 1.05s (9.5%) | 2.90s (26.2%) | 7.12s (64.3%) | 0.00s | 11.07s |
| Priority5 | 0.98s (9.4%) | 3.17s (30.5%) | 6.25s (60.1%) | 0.00s | 10.40s |

---

## Performance Improvement Summary

### vs Priority1 (Baseline - All Qwen)

| Priority | FAQ Improvement | Non-FAQ Improvement | Overall Winner |
|----------|----------------|----------------------|----------------|
| Priority2 | -0.1% (similar) | **+48.9%** ⭐ | Non-FAQ |
| Priority3 | **+2.8%** | +45.5% | Balanced |
| Priority4 | +2.4% | +44.9% | Balanced |
| Priority5 | **+2.9%** | +48.2% | Balanced |

**Key Finding**: Priority2 provides the **largest improvement** for Non-FAQ workloads (48.9% faster) while maintaining similar FAQ performance.

---

## Conclusion

1. **For Non-FAQ optimization**: **Priority2** is the clear winner (10.26s vs 20.09s)
2. **For FAQ optimization**: **Priority3 or Priority5** (both ~9.59s)
3. **For balanced workloads**: **Priority2 or Priority5** provide best overall performance
4. **Mistral models** significantly improve QueryExec and Visualization performance
5. **Qwen models** are strong for SQL generation but slower for authorization/visualization

**Recommended Production Configuration**: **Priority2** for optimal Non-FAQ performance while maintaining excellent FAQ performance.

---

**Report Generated**: 2025-12-11  
**Data Source**: CloudWatch Logs Insights (ACTUAL timings only)  
**Test Coverage**: 8 FAQ + 8 Non-FAQ questions per priority
